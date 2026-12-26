/* Programa de centros: interfaz sin librerías. Todo el texto se pone con textContent (nunca se mete HTML con datos). */
"use strict";

const PX_5MIN = 14; // igual que --fila en app.css
const PASO = 15; // minutos por franja de la agenda

const NOMBRE_FORMA = { efectivo: "Efectivo", tarjeta: "Tarjeta", bizum: "Bizum", transferencia: "Transferencia", cheque: "Cheque nominativo", financiera: "La financiera" };
const NOMBRE_PESTANA_SECTOR = { nutricion: "Nutrición", peluqueria: "Color y documentos", estetica: "Tratamientos y fotos", dental: "Odontograma y tratamientos", fisio: "Historia clínica", psicologia: "Historia y notas", veterinaria: "Animales", fit: "Clases", taller: "Vehículos", reformas: "Obras", alojamientos: "Reservas", concesionario: "Coches" };  // A11 (F6)
const COLORES = ["#0A6B76", "#5B3FA0", "#D9480F", "#B5179E", "#2B8A3E", "#1971C2", "#E67700"];
const estado = { token: null, yo: null, cat: null, vista: "hoy", dia: hoyISO(), caja: [], relojes: [], relojesId: [] };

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
  for (const hijo of hijos.flat(Infinity)) {
    if (hijo === null || hijo === undefined || hijo === false) continue;
    el.append(hijo instanceof Node ? hijo : document.createTextNode(String(hijo)));
  }
  return el;
}
function hoyISO() { const d = new Date(); d.setMinutes(d.getMinutes() - d.getTimezoneOffset()); return d.toISOString().slice(0, 10); }
function sumarDias(iso, n) { const d = new Date(iso + "T12:00"); d.setDate(d.getDate() + n); return d.toISOString().slice(0, 10); }
// Dinero siempre como 1.234,50 € (toLocaleString de es-ES no pone el punto en cifras de cuatro dígitos).
function euros(c) {
  const a = Math.abs(Math.round(Number(c) || 0));
  const entero = String(Math.floor(a / 100)).replace(/\B(?=(\d{3})+(?!\d))/g, ".");
  return `${c < 0 ? "-" : ""}${entero},${String(a % 100).padStart(2, "0")}\u00a0€`;  // espacio duro: el € no se queda solo en otra línea (G1)
}
// Lee «12,50», «1.234,50», «12.5» o «12 €» como céntimos; NaN si no es un número. «8.450» son ocho mil cuatrocientos
// cincuenta, no 8,45: con tres cifras tras el punto, el punto es de millares (K1, 22/12: antes se leía como 8,45 €).
function aCent(texto) {
  let t = String(texto).replace(/[\s€]/g, "");
  if (t.includes(",") || /^-?[1-9]\d{0,2}(\.\d{3})+$/.test(t)) t = t.replace(/\./g, "").replace(",", ".");
  const n = Number(t);
  return t !== "" && Number.isFinite(n) ? Math.round(n * 100) : NaN;
}
// Un número entero escrito a mano: «20.000» son veinte mil. NaN si lleva decimales o letras, nunca un 1 por defecto.
function aEntero(texto) { const t = String(texto).replace(/\s/g, ""), n = /^[1-9]\d{0,2}(\.\d{3})+$/.test(t) ? t.replace(/\./g, "") : t; return /^\d+$/.test(n) ? Number(n) : NaN; }
// Fecha en formato español: 03/12/2026 o 03/12/2026 10:30.
function fecha(iso) {
  if (!iso) return "";
  const f = `${iso.slice(8, 10)}/${iso.slice(5, 7)}/${iso.slice(0, 4)}`;
  return iso.length > 10 ? `${f} ${iso.slice(11, 16)}` : f;
}
function minutos(hhmm) { const [a, b] = hhmm.split(":").map(Number); return a * 60 + b; }
function hhmm(min) { return `${String(Math.floor(min / 60)).padStart(2, "0")}:${String(min % 60).padStart(2, "0")}`; }
function fechaLarga(iso) { return new Date(iso + "T12:00").toLocaleDateString("es-ES", { weekday: "long", day: "numeric", month: "long", year: "numeric" }); }
function porId(lista, id) { return lista.find((x) => x.id === id); }
function principal() { return document.getElementById("principal"); }
function limpia(nodos) { return nodos.flat(Infinity).filter((n) => n !== null && n !== undefined && n !== false); }
function pinta(...nodos) { principal().replaceChildren(...limpia(nodos)); requestAnimationFrame(marcaPestanas); }

// Barras de pestañas que no caben (Gestión en un portátil, cualquier barra en la tablet): se difuminan por el lado
// donde hay más pestañas, para que no parezca que se acaban donde corta la pantalla, y la rueda del ratón las desliza.
function marcaPestanas() {
  for (const c of principal().querySelectorAll(".chips")) {  // en el móvil, la fila se desliza: que se vea el elegido
    const x = c.scrollWidth > c.clientWidth + 1 && c.querySelector(".activa");
    if (x) c.scrollLeft += x.getBoundingClientRect().left - c.getBoundingClientRect().left - (c.clientWidth - x.offsetWidth) / 2;
  }
  for (const b of principal().querySelectorAll(".pestanas")) {
    const pon = () => {
      const max = b.scrollWidth - b.clientWidth;
      b.classList.toggle("mas-derecha", max > 1 && b.scrollLeft < max - 1);
      b.classList.toggle("mas-izquierda", max > 1 && b.scrollLeft > 1);
    };
    if (!b.dataset.vigilada) {
      b.dataset.vigilada = "1";
      b.addEventListener("scroll", pon, { passive: true });
      b.addEventListener("wheel", (ev) => {
        const max = b.scrollWidth - b.clientWidth;
        if (max <= 1 || Math.abs(ev.deltaY) <= Math.abs(ev.deltaX)) return;
        const antes = b.scrollLeft;
        b.scrollLeft = Math.min(max, Math.max(0, antes + ev.deltaY));
        if (b.scrollLeft !== antes) ev.preventDefault();
      }, { passive: false });
    }
    pon();
  }
}
window.addEventListener("resize", () => requestAnimationFrame(marcaPestanas));

// Un diálogo abierto tapa y deja inerte todo lo de fuera: el aviso (también «Falta la firma» o cualquier error) quedaba
// debajo y no se veía. Mientras hay uno abierto, el aviso va dentro; al cerrarlo, vuelve a la página.
function colocaAviso() {
  const el = document.getElementById("aviso"), d = document.getElementById("dialogo");
  const sitio = d.open ? d : document.body;
  if (el.parentNode !== sitio) sitio.append(el);
}
document.getElementById("dialogo").addEventListener("close", colocaAviso);

// Aviso abajo de la pantalla. Con `accion` ({ texto, fn }) lleva un botón, normalmente «Deshacer», y dura más.
// `error`: true (rojo, falló algo), "atencion" (ámbar: se hizo, pero mira esto) o false.
function avisa(texto, error = false, accion = null) {
  const el = document.getElementById("aviso");
  colocaAviso();
  el.replaceChildren(h("span", {}, texto));
  if (accion) {
    el.append(h("button", { type: "button", class: "accion-aviso", onclick: async () => {
      el.hidden = true;
      try { await accion.fn(); } catch (e) { avisa(e.message, true); }
    } }, accion.texto));
  }
  el.className = error === "atencion" ? "atencion" : error ? "error" : "";
  el.hidden = false;
  clearTimeout(avisa.t);
  avisa.t = setTimeout(() => { el.hidden = true; }, accion || error === "atencion" ? 8000 : error ? Math.max(6000, String(texto).length * 70) : 4000);
}

// Otra persona ha cambiado lo que se iba a guardar: la ventana se queda, para copiar lo escrito, y al cerrarla se vuelve
// a pedir la pantalla de debajo. Si no, se abriría otra vez lo viejo.
function recargaAlCerrar() {
  const d = document.getElementById("dialogo"), id = estado.vista === "clientes" ? estado.fichaAbierta : null;
  if (!d.open || recargaAlCerrar.puesta) return;
  recargaAlCerrar.puesta = true;
  d.addEventListener("close", () => { recargaAlCerrar.puesta = false; if (id) abreFicha(id); else refrescaVista(); }, { once: true });
}
async function api(metodo, ruta, cuerpo) {
  const cab = { "Content-Type": "application/json" };
  if (estado.token) cab.Authorization = "Bearer " + estado.token;
  const texto = cuerpo === undefined ? undefined : JSON.stringify(cuerpo);
  // Un cambio lleva un número al azar. Si no llega la respuesta, repetir lo mismo lleva el mismo número: si el programa
  // ya lo había hecho, contesta lo de entonces y no lo hace otra vez (repeticiones.py).
  const cambio = metodo !== "GET" && estado.token ? [metodo, ruta, texto, estado.token].join("\n") : null;
  const numero = cambio && numeroDePeticion(cambio);
  if (cambio) cab["X-Peticion"] = numero;
  let r, datos = null;
  try {
    r = await fetch(ruta, { method: metodo, headers: cab, body: texto });
    try { datos = await r.json(); } catch (e) { if (!(e instanceof SyntaxError)) throw e; }  // cortada a mitad: como si no llegara
  } catch {
    if (cambio) sinRespuesta.set(cambio, { numero, desde: Date.now() });
    throw new Error("No hay conexión con el programa. Comprueba que sigue abierto en el ordenador del centro y que estás en su wifi."
      + (cambio ? " Cuando vuelva, repite lo mismo: no se guardará dos veces." : ""));
  }
  if (cambio) sinRespuesta.delete(cambio);
  if (r.status === 401 && estado.token) { apartaLoEscrito(); salirSesion(false); throw new Error("La sesión ha caducado. Vuelve a entrar con tu PIN."); }
  if (!r.ok) {
    let msg = (datos && datos.detalle) || (r.status >= 500 ? `Algo ha fallado en el programa (error ${r.status}). Antes de repetirlo, mira si se ha guardado.` : `Error ${r.status}`);
    if (datos && datos.cambiado) recargaAlCerrar();
    if (Array.isArray(msg)) msg = "Revisa los datos: " + msg.map((e) => e.loc.slice(1).join(".") + " " + e.msg).join("; ");
    throw Object.assign(new Error(msg), { cambiado: !!(datos && datos.cambiado) });
  }
  return datos;
}
const sinRespuesta = new Map();  // cambios que se han quedado sin respuesta: qué se pidió → { numero, desde }
function numeroDePeticion(cambio) {
  for (const [k, v] of sinRespuesta) if (Date.now() - v.desde > 10 * 60000) sinRespuesta.delete(k);
  if (sinRespuesta.has(cambio)) return sinRespuesta.get(cambio).numero;
  // `randomUUID` solo existe con HTTPS; en la wifi sin él (pruebas) se hace a mano.
  return Array.from(crypto.getRandomValues(new Uint8Array(16)), (b) => b.toString(16).padStart(2, "0")).join("");
}
// Envuelve una acción: muestra el error en español y, mientras espera al programa, deja el botón pulsado
// «ocupado» (desactivado y con un círculo que gira), así no se cobra ni se guarda dos veces por un doble toque.
function intenta(fn) {
  return async (ev) => {
    let boton = null;
    if (ev && ev.type === "submit") boton = ev.submitter || ev.currentTarget.querySelector("button[type=submit], button:not([type])");
    else if (ev && ev.currentTarget instanceof HTMLButtonElement) boton = ev.currentTarget;
    if (boton && boton.classList.contains("ocupado")) return;
    const marca = boton ? setTimeout(() => { boton.classList.add("ocupado"); boton.setAttribute("aria-busy", "true"); }, 120) : null;
    if (boton) boton.disabled = true;
    try { await fn(ev); } catch (e) { avisa(e.message, true); } finally {
      if (boton) { clearTimeout(marca); boton.disabled = false; boton.classList.remove("ocupado"); boton.removeAttribute("aria-busy"); }
    }
  };
}

// Pantalla de espera (si tarda más de un instante) y de error con «Volver a intentar», en lugar de quedarse en blanco.
function pantallaCargando() {
  return h("div", { class: "pantalla-cargando", role: "status", "aria-live": "polite" },
    h("div", { class: "esqueleto ancho" }), h("div", { class: "esqueleto" }), h("div", { class: "esqueleto" }), h("div", { class: "esqueleto corto" }),
    h("span", { class: "solo-lector" }, "Cargando…"));
}
function pantallaError(e, reintentar) {
  return h("div", { class: "tarjeta pantalla-error", role: "alert" },
    h("span", { class: "icono-error", "aria-hidden": "true" }, "!"),
    h("h2", {}, "No se ha podido abrir esta pantalla"),
    h("p", { class: "tenue" }, e.message),
    h("button", { type: "button", onclick: reintentar }, "Volver a intentar"));
}

function abreDialogo(...nodos) {
  const d = document.getElementById("dialogo");
  const cuerpo = document.getElementById("dialogo-cuerpo"), abierto = d.open;
  cuerpo.replaceChildren(...limpia(nodos));
  if (!abierto) d.showModal();
  // El navegador lleva la vista al primer botón: en el móvil, un documento o un consentimiento se abría por el final.
  if (!abierto || cuerpo.querySelector(":scope > .documento-factura")) d.scrollTop = 0;
  colocaAviso();
}
function cierraDialogo() { document.getElementById("dialogo").close(); }
function valor(form, nombre) { const el = form.elements[nombre]; return el ? el.value.trim() : ""; }

// ---------- arranque ----------
async function inicio() {
  try { estado.token = sessionStorage.getItem("centros_token"); } catch { estado.token = null; }
  const est = await api("GET", "/api/estado");
  if (!est.iniciado) return pintaArranque(est);
  document.title = est.centro.nombre;
  let pantalla = false;
  try { pantalla = sessionStorage.getItem("centros_pantalla") === "1"; } catch { pantalla = false; }
  if (estado.token && pantalla) return pintaPantalla();  // la pantalla grande del taller (T6)
  if (estado.token) {
    try { await cargaCatalogo(); return muestra(estado.vista); } catch { estado.token = null; }
  }
  pintaEntrar(est);
}

function filaPersona(i, roles = NOMBRE_ROL) {
  const fila = h("div", { class: "fila persona-alta" },
    h("label", {}, "Nombre", h("input", { name: `nombre${i}`, required: i === 0, maxlength: 120, autocomplete: "off", placeholder: i === 0 ? "Quien dirige" : "" })),
    h("label", {}, "Rol", h("select", { name: `rol${i}` },
      h("option", { value: "admin", selected: i === 0 }, roles.admin), h("option", { value: "profesional", selected: i > 0 }, roles.profesional),
      h("option", { value: "recepcion" }, roles.recepcion))),
    h("label", {}, "PIN (4 a 8 cifras)", h("input", { name: `pin${i}`, inputmode: "numeric", pattern: "[0-9]{4,8}", maxlength: 8, autocomplete: "off" })),
    h("label", { class: "casilla agenda-alta" }, h("input", { type: "checkbox", name: `agenda${i}`, checked: i > 0 }), "Tiene agenda"),
    i > 0 ? h("button", { type: "button", class: "icono", "aria-label": "Quitar esta persona", title: "Quitar", onclick: () => fila.remove() }, "×") : h("span", { class: "hueco-icono" }));
  return fila;
}

// Primer arranque: centro, equipo, horario y salas en una sola pantalla (todo se puede cambiar luego en Gestión).
function pintaArranque(est) {
  let n = 2;
  const sectores = Object.fromEntries(est.sectores.map((x) => [x.sector, x]));
  const rolesDe = () => sectores[sector.value].roles || NOMBRE_ROL;
  const horario = editorHorario([0, 1, 2, 3, 4].flatMap((d) => [{ dia_semana: d, abre: "09:30", cierra: "14:00" }, { dia_semana: d, abre: "16:00", cierra: "20:00" }]).concat([{ dia_semana: 5, abre: "09:30", cierra: "14:00" }]));
  const listaSalas = h("ul", { class: "lista-salas" });
  const tituloSalas = h("h2", {});
  // Centros y oficios por separado (D-051: el taller es un perfil más del mismo programa).
  const familias = [["centros", "Centros"], ["oficios", "Oficios"], ["empresas", "Empresas y autónomos"]];
  const sector = h("select", { name: "sector" }, familias.map(([f, nombre]) => {
    const suyos = est.sectores.filter((x) => (x.familia || "centros") === f);
    return suyos.length ? h("optgroup", { label: nombre }, suyos.map((x) => h("option", { value: x.sector }, x.nombre))) : null;
  }));
  const equipo = h("div", {}, filaPersona(0, rolesDe()), filaPersona(1, rolesDe()));
  const notaEquipo = h("p", { class: "tenue pequeno" });
  const tituloArranque = h("h1", {}, "Pon en marcha tu centro");
  const pasoUno = h("h2", {}, "1. Tu centro");
  const etiquetaNombre = h("label", {}, "Nombre del centro", h("input", { name: "nombre", required: true, maxlength: 120 }));
  let salasTocadas = false;
  const pasos = h("p", { class: "tenue" });
  // Hostelería y Facturas no dan citas: sin horario, salas ni ejemplos que rellenar (van los de siempre, y no se usan).
  const deCitas = [], soloCitas = (nodo) => { deCitas.push(nodo); return nodo; };
  const filaSala = (nombre) => {
    const li = h("li", {}, h("input", { value: nombre, maxlength: 60, "aria-label": "Nombre", oninput: () => { salasTocadas = true; } }),
      h("button", { type: "button", class: "icono", "aria-label": "Quitar", title: "Quitar", onclick: () => { salasTocadas = true; li.remove(); } }, "×"));
    return li;
  };
  const ponSalas = () => {
    const x = sectores[sector.value];
    tituloSalas.textContent = `4. ${mayus(x.salas)}`;
    if (!salasTocadas) listaSalas.replaceChildren(...Array.from({ length: x.salas_por_defecto }, (_, i) => filaSala(`${mayus(x.sala)} ${i + 1}`)));
    const roles = rolesDe();
    const negocio = x.familia !== "centros" ? "negocio" : "centro";  // un taller no es un «centro»
    for (const nodo of deCitas) nodo.hidden = x.sin_citas;
    for (const a of equipo.querySelectorAll(".agenda-alta")) a.hidden = x.sin_citas;
    pasos.textContent = `${x.sin_citas ? "Dos" : "Cuatro"} pasos y listo. Todo se puede cambiar después en Gestión.`;
    tituloArranque.textContent = `Pon en marcha tu ${negocio}`;
    pasoUno.textContent = `1. Tu ${negocio}`;
    etiquetaNombre.firstChild.textContent = `Nombre del ${negocio}`;
    for (const op of equipo.querySelectorAll("select option")) op.textContent = roles[op.value];
    notaEquipo.textContent = `Cada persona entra con su nombre y su PIN. Hace falta al menos una con el rol «${roles.admin}».${sector.value === "facturas" ? ` Quien entre como «${roles.profesional}» no ve ninguna factura.` : ""}`;
  };
  sector.addEventListener("change", ponSalas);
  const form = h("form", { class: "tarjeta arranque" },
    tituloArranque,
    pasos,
    pasoUno,
    h("div", { class: "fila" }, h("label", {}, "Sector", sector), etiquetaNombre),
    soloCitas(h("label", { class: "casilla" }, h("input", { type: "checkbox", name: "ejemplos", checked: true }), "Cargar servicios y productos de ejemplo (precios inventados que luego cambias)")),
    h("h2", {}, "2. Equipo"), notaEquipo, equipo,
    h("button", { type: "button", class: "secundario pequeno", onclick: () => { equipo.append(filaPersona(n++, rolesDe())); ponSalas(); } }, "+ Añadir persona"),
    soloCitas(h("h2", {}, "3. Horario")), soloCitas(h("p", { class: "tenue pequeno" }, "Solo se dan citas dentro del horario. Los festivos se marcan después.")), soloCitas(horario.nodo),
    soloCitas(tituloSalas), soloCitas(h("p", { class: "tenue pequeno" }, "Dos citas no comparten el mismo sitio a la misma hora.")), soloCitas(listaSalas),
    soloCitas(h("button", { type: "button", class: "secundario pequeno", onclick: () => { salasTocadas = true; listaSalas.append(filaSala(`${mayus(sectores[sector.value].sala)} ${listaSalas.children.length + 1}`)); } }, "+ Añadir")),
    h("div", { class: "acciones" }, h("button", { type: "submit", class: "grande" }, "Crear el centro")));
  ponSalas();
  form.addEventListener("submit", intenta(async (ev) => {
    ev.preventDefault();
    const personas = [];
    for (let i = 0; i < n; i++) {
      if (!form.elements[`nombre${i}`]) continue;
      const nombre = valor(form, `nombre${i}`);
      if (!nombre) continue;
      const pin = valor(form, `pin${i}`);
      if (!/^[0-9]{4,8}$/.test(pin)) throw new Error(`Falta el PIN de ${nombre} (de 4 a 8 cifras).`);
      personas.push({ nombre, rol: valor(form, `rol${i}`), pin, tiene_agenda: form.elements[`agenda${i}`].checked });
    }
    if (!personas.some((p) => p.rol === "admin")) throw new Error(`Hace falta al menos una persona con el rol «${rolesDe().admin}».`);
    const tramos = horario.leer();
    if (!tramos.length) throw new Error("Marca al menos un día abierto.");
    const salas = [...listaSalas.querySelectorAll("input")].map((x) => x.value.trim()).filter(Boolean);
    if (!salas.length) throw new Error(`Pon al menos un nombre en «${sectores[sector.value].salas}».`);
    await api("POST", "/api/arranque", { sector: sector.value, nombre: valor(form, "nombre"), equipo: personas, con_ejemplos: form.elements.ejemplos.checked, horario: tramos, salas });
    avisa("Centro creado. Ya puedes entrar con tu PIN.");
    inicio();
  }));
  pinta(h("div", { class: "arranque-envoltorio" }, form));
}

function pintaEntrar(est) {
  document.getElementById("cabecera").hidden = true;
  let elegida = null;
  let pin = "";
  // Cuatro círculos que se rellenan al teclear y una pista debajo: la pantalla no tiene huecos vacíos (idea 3 del 04/12).
  const puntos = h("div", { class: "puntos", "aria-hidden": "true" });
  const pista = h("p", { class: "pista-pin", "aria-live": "polite" }, "Toca tu nombre y teclea tu PIN.");
  const pintaPuntos = () => {
    puntos.replaceChildren(...Array.from({ length: Math.max(4, pin.length) }, (_, i) => h("span", { class: i < pin.length ? "punto lleno" : "punto" })));
    if (elegida) pista.textContent = pin.length ? `${pin.length} ${pin.length === 1 ? "cifra" : "cifras"} · pulsa OK` : `Hola, ${est.equipo.find((p) => p.id === elegida).nombre.split(" ")[0]}. Teclea tu PIN.`;
  };
  const botones = est.equipo.map((p) => h("button", { type: "button", onclick: (ev) => {
    elegida = p.id; pin = ""; pintaPuntos();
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
    devuelveLoEscrito();
  });
  const tecla = (t) => h("button", { type: "button", onclick: () => {
    if (t === "←") pin = pin.slice(0, -1);
    else if (t === "OK") { entrar(); pin = ""; }
    else if (pin.length < 8) pin += t;
    pintaPuntos();
  } }, t);
  const teclado = h("div", { class: "teclado" }, ["1", "2", "3", "4", "5", "6", "7", "8", "9", "←", "0", "OK"].map(tecla));
  document.onkeydown = (ev) => {
    if (estado.token) return;
    if (/^[0-9]$/.test(ev.key) && pin.length < 8) pin += ev.key;
    else if (ev.key === "Backspace") pin = pin.slice(0, -1);
    else if (ev.key === "Enter") { entrar(); pin = ""; }
    pintaPuntos();
  };
  pintaPuntos();
  pinta(h("div", { class: "centrado tarjeta" }, h("h1", {}, est.centro.nombre), h("p", { class: "vacio" }, "¿Quién eres?"),
    h("div", { class: "equipo" }, botones), puntos, pista, teclado));
}

async function cargaCatalogo() {
  estado.cat = await api("GET", "/api/catalogo");
  // Quien va a casa del cliente no tiene a nadie «en el centro»: la palabra es la de cada oficio.
  ESTADO_CITA.en_centro[0] = tieneModulo("ordenes") ? "En el taller" : tieneModulo("coches") ? "Ha llegado" : ["obras", "presupuestos", "unidades"].some(tieneModulo) ? "En curso" : "En el centro";
  estado.yo = estado.cat.yo;
  document.getElementById("nombre-centro").textContent = estado.cat.centro.nombre;
  document.getElementById("quien").textContent = `${estado.yo.nombre} · ${nombreRol(estado.yo.rol)}`;
  document.getElementById("cabecera").hidden = false;
  // Gestión: dirección y recepción la ven; la profesional, si tiene comisiones o biblioteca de ejercicios (y el
  // botón se llama como lo único que ve: «Mis comisiones» o «Ejercicios»; con las dos cosas, «Gestión»).
  const botonGestion = document.querySelector('#pestanas button[data-vista="gestion"]');
  const suyo = esGestion() ? null : [tieneModulo("comisiones") ? "Mis comisiones" : null, tieneModulo("ejercicios") && esClinico() ? "Ejercicios" : null].filter(Boolean);
  botonGestion.hidden = !!suyo && !suyo.length;
  botonGestion.textContent = suyo && suyo.length === 1 ? suyo[0] : "Gestión";
  // Informes, gastos e impuestos: solo dirección (la API también lo exige).
  document.querySelector('#pestanas button[data-vista="informes"]').hidden = !esDireccion() || tieneModulo("presupuestos") || sinCitas();
  document.querySelector('#pestanas button[data-vista="presupuestos"]').hidden = !(tieneModulo("presupuestos") || soloFacturas()) || !esGestion();  // B1 (D-057)
  document.querySelector('#pestanas button[data-vista="presupuestos"]').textContent = soloFacturas() ? "Facturas" : "Presupuestos";
  document.querySelector('#pestanas button[data-vista="clases"]').hidden = !tieneModulo("clases");  // fit (F1)
  document.querySelector('#pestanas button[data-vista="taller"]').hidden = !tieneModulo("ordenes");  // taller (T6)
  document.querySelector('#pestanas button[data-vista="obras"]').hidden = !tieneModulo("obras");  // reformas (R1)
  document.querySelector('#pestanas button[data-vista="coches"]').hidden = !tieneModulo("coches");  // concesionario (K1), en coches.js
  // Alojamientos (A1): Reservas para recepción y el dueño; Limpieza no ve huéspedes, titulares ni importes.
  document.querySelector('#pestanas button[data-vista="reservas"]').hidden = !tieneModulo("reservas") || !esGestion();
  // A5: Limpiezas para todos; Limpieza ve «Mis limpiezas» (la unidad, no los viajeros).
  const botonLimpiezas = document.querySelector('#pestanas button[data-vista="limpiezas"]');
  botonLimpiezas.hidden = !tieneModulo("reservas");
  botonLimpiezas.textContent = esLimpieza() ? "Mis limpiezas" : "Limpiezas";
  // Taller (T16, F2): el mecánico, sin Clientes, Caja ni buscador de clientes (la API tampoco se los da). Reformas
  // (R1): el jefe de obra, igual (no ve facturas ni cobros); sus obras, con cliente y dirección, en «Obras».
  for (const v of ["clientes", "caja"]) document.querySelector(`#pestanas button[data-vista="${v}"]`).hidden = v === "caja" ? sinCaja() || tieneModulo("presupuestos") : sinClientesNiCaja();
  // Hostelería: carta y cocina, en hosteleria.js; almacén, en almacen.js; turnos, en turnos.js; reservas, en sala.js. Ni citas ni clientes ni caja: eso sigue en el TPV del local.
  for (const v of ["sala", "carta", "cocina", "almacen", "turnos"]) document.querySelector(`#pestanas button[data-vista="${v}"]`).hidden = !tieneModulo("carta");
  for (const v of ["agenda", "clientes", "caja"]) if (sinCitas()) document.querySelector(`#pestanas button[data-vista="${v}"]`).hidden = true;
  if (!sinCitas()) document.querySelector('#pestanas button[data-vista="agenda"]').hidden = false;
  document.querySelector('#pestanas button[data-vista="recepcionista"]').hidden = !tieneModulo("recepcionista") || !esGestion();  // complemento (C1)
  preparaBuscador();
  const buscador = document.querySelector(".buscador");
  if (buscador) buscador.hidden = sinClientesNiCaja() || sinCitas();
  // R11 (F14 de la auditoría R10): los atajos de la barra, por rol. Sin clientes ni caja, solo «Hoy» y «Agenda».
  const atajos = document.querySelector(".atajos");
  if (atajos) {
    atajos.replaceChildren(...(sinCitas() ? [h("kbd", {}, "H"), " hoy"] : sinClientesNiCaja()
      ? [h("kbd", {}, "H"), " hoy · ", h("kbd", {}, "A"), " agenda"]
      : [h("kbd", {}, "/"), " buscar · ", h("kbd", {}, "N"), " cita", ...(tieneModulo("presupuestos") ? [" · ", h("kbd", {}, "P"), " presupuesto"] : sinCaja() ? [] : [" · ", h("kbd", {}, "C"), " caja"])]));
  }
  vigilaInactividad();
}

// Cierre por inactividad: en una tablet de recepción nadie debe ver fichas de otro rato. El servidor caduca la
// sesión a los mismos minutos; aquí además se vuelve a la pantalla del PIN sin esperar a que alguien toque nada.
function vigilaInactividad() {
  const limite = ((estado.cat && estado.cat.inactividad_s) || 1800) * 1000;
  const reinicia = () => {
    clearTimeout(vigilaInactividad.t);
    if (!estado.token) return;
    // Quien escribe una nota larga no pide nada al programa: cada pocos minutos se le pide algo que todos pueden leer,
    // para que la sesión no caduque y se pierda lo escrito al guardar.
    if (!estado.pantalla && Date.now() - (vigilaInactividad.avisado || 0) > limite / 6) {
      vigilaInactividad.avisado = Date.now();
      api("GET", "/api/catalogo").catch(() => {});
    }
    vigilaInactividad.t = setTimeout(() => {
      if (!estado.token || estado.pantalla) return;  // la pantalla grande del taller no tiene nada que cerrar
      apartaLoEscrito();
      salirSesion(true);
      avisa("Sesión cerrada por inactividad. Vuelve a entrar con tu PIN.");
    }, limite);
  };
  if (!vigilaInactividad.puesto) {
    for (const ev of ["pointerdown", "keydown", "wheel", "touchstart"]) document.addEventListener(ev, reinicia, { passive: true, capture: true });
    vigilaInactividad.puesto = true;
  }
  reinicia();
}

// Lo que alguien tenía a medio escribir cuando se cierra su sesión sin pedirlo (se ha ido media hora, o el programa se ha
// reiniciado). Se guarda solo en la memoria de esta pestaña y solo se le enseña a la misma persona cuando vuelve a entrar.
let loEscrito = null;
document.addEventListener("input", (ev) => { if (ev.target instanceof HTMLTextAreaElement) ev.target.dataset.escrito = "1"; }, true);
function apartaLoEscrito() {
  const textos = [...document.querySelectorAll("textarea[data-escrito]")].filter((t) => t.value.trim() && !t.closest("dialog:not([open])")).map((t) => {
    const etiqueta = t.closest("label");
    return { titulo: (t.getAttribute("aria-label") || (etiqueta && etiqueta.firstChild && etiqueta.firstChild.textContent) || "Texto").trim(), texto: t.value };
  });
  if (textos.length && estado.yo) loEscrito = { persona: estado.yo.id, textos };
}
function devuelveLoEscrito() {
  const suyo = loEscrito; loEscrito = null;
  if (!suyo || suyo.persona !== estado.yo.id) return;
  abreDialogo(h("h2", {}, "Lo que estabas escribiendo"),
    h("p", { class: "tenue" }, "La sesión se cerró antes de guardarlo. Cópialo y pégalo donde estabas: al cerrar esta ventana se borra."),
    ...suyo.textos.map((t) => h("div", {}, h("label", {}, t.titulo, h("textarea", { rows: 6, readonly: true }, t.texto)),
      h("div", { class: "acciones" }, h("button", { type: "button", class: "secundario", onclick: intenta(async () => { await navigator.clipboard.writeText(t.texto); avisa("Texto copiado."); }) }, "Copiar")))),
    h("div", { class: "acciones" }, h("button", { type: "button", onclick: cierraDialogo }, "Cerrar")));
}

function salirSesion(llamar = true) {
  if (document.getElementById("dialogo").open) cierraDialogo();  // si no, la ficha se queda delante de la pantalla del PIN
  if (llamar && estado.token) api("DELETE", "/api/sesion").catch(() => {});
  estado.token = null; estado.cat = null; estado.caja = []; estado.pantalla = false;
  for (const t of estado.relojesId) clearInterval(t);
  estado.relojesId = [];
  document.body.classList.remove("modo-pantalla");
  try { sessionStorage.removeItem("centros_token"); sessionStorage.removeItem("centros_pantalla"); } catch { /* nada */ }
  inicio();
}

function muestra(vista) {
  for (const t of estado.relojesId) clearInterval(t);
  estado.relojesId = [];
  if (["clientes", "caja"].includes(vista) && esMecanicoTaller()) vista = "taller";  // T16 (F2)
  if (["clientes", "caja"].includes(vista) && esJefeObra() && tieneModulo("obras")) vista = "obras";  // reformas (R1)
  if (["clientes", "caja", "reservas"].includes(vista) && esLimpieza()) vista = "limpiezas";  // alojamientos (A1, A5)
  if (vista === "limpiezas" && !tieneModulo("reservas")) vista = "hoy";
  if (tieneModulo("presupuestos")) {  // B1 (D-057): sin caja ni informes; el colaborador, su agenda
    if (["caja", "informes"].includes(vista)) vista = "presupuestos";
    if (["presupuestos", "clientes"].includes(vista) && !esGestion()) vista = "agenda";
  }
  if (vista === "caja" && esComercial()) vista = "hoy";  // concesionario (K7, F1)
  if (tieneModulo("carta") && !["hoy", "sala", "carta", "cocina", "almacen", "turnos", "gestion"].includes(vista)) vista = "hoy";  // hostelería
  if (soloFacturas() && !["hoy", "gestion", ...(esGestion() ? ["presupuestos"] : [])].includes(vista)) vista = "hoy";  // facturas de proveedores suelto (E3)
  if (["sala", "carta", "cocina", "almacen", "turnos"].includes(vista) && !tieneModulo("carta")) vista = "hoy";
  if (vista === "recepcionista" && (!tieneModulo("recepcionista") || !esGestion())) vista = "hoy";  // complemento (C1)
  estado.vista = vista;
  for (const b of document.querySelectorAll("#pestanas button")) b.classList.toggle("activa", b.dataset.vista === vista);
  const f = { hoy: pintaHoy, clases: pintaClases, taller: pintaTaller, obras: pintaObras, coches: pintaCoches, reservas: pintaReservas, limpiezas: pintaLimpiezas, presupuestos: pintaPresupuestos, agenda: pintaAgenda, clientes: pintaClientes, caja: pintaCaja, informes: pintaInformes, carta: pintaCarta, cocina: pintaCocina, almacen: pintaAlmacen, turnos: pintaTurnos, sala: pintaSala, recepcionista: pintaRecepcionista, gestion: pintaGestion }[vista];
  const espera = setTimeout(() => { if (estado.vista === vista) pinta(pantallaCargando()); }, 250);
  Promise.resolve().then(f).catch((e) => {
    if (estado.token && estado.vista === vista) pinta(pantallaError(e, () => muestra(vista)));
    else if (estado.token) avisa(e.message, true);
  }).finally(() => clearTimeout(espera));
}

// ---------- agenda ----------
// Estado que se ve en pantalla (la API lo da en `estado_visible`): texto, clase de la pastilla e icono.
const ESTADO_CITA = {
  pendiente: ["Sin confirmar", "", "○"],
  confirmada: ["Confirmada", "conf", "✓"],
  en_centro: ["En el centro", "en", "●"],
  hecha: ["Atendida", "ok", "✓"],
  no_vino: ["No vino", "mal", "✕"],
  anulada: ["Anulada", "gris", "–"],
};
const ORDEN_ESTADOS = ["pendiente", "confirmada", "en_centro", "hecha", "no_vino", "anulada"];
estado.vistaAgenda = (() => { try { return localStorage.getItem("centros_vista_agenda") === "semana" ? "semana" : "dia"; } catch { return "dia"; } })();
estado.filtro = { persona_id: null, estado: null };
// Columnas del día: por profesional o por sala (cabina, gabinete) en los sectores que dan cita por las dos.
estado.columnasAgenda = (() => { try { return localStorage.getItem("centros_columnas_agenda") === "sala" ? "sala" : "persona"; } catch { return "persona"; } })();

function pastillaEstado(c) {
  const [txt, cls, icono] = ESTADO_CITA[c.estado_visible] || [c.estado, "", ""];
  return h("span", { class: `pastilla ${cls}` }, h("span", { "aria-hidden": "true" }, icono + " "), txt);
}
function sumarMin(iso, m) {
  const d = new Date(iso.slice(0, 16));
  d.setMinutes(d.getMinutes() + m);
  const p = (n) => String(n).padStart(2, "0");
  return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())}T${p(d.getHours())}:${p(d.getMinutes())}`;
}
function ahoraISO() { return sumarMin(`${hoyISO()}T00:00`, new Date().getHours() * 60 + new Date().getMinutes()); }
function lunesDe(iso) { const d = new Date(iso + "T12:00"); return sumarDias(iso, -((d.getDay() + 6) % 7)); }
function tituloSemana(desde, hasta) {
  const a = new Date(desde + "T12:00"), b = new Date(hasta + "T12:00");
  const mes = (d) => d.toLocaleDateString("es-ES", { month: "short" }).replace(".", "");
  if (a.getMonth() === b.getMonth()) return `${a.getDate()} – ${b.getDate()} ${mes(b)} ${b.getFullYear()}`;
  return `${a.getDate()} ${mes(a)} – ${b.getDate()} ${mes(b)} ${b.getFullYear()}`;
}

// Reparte en carriles las citas que se pisan (solo pasa al ver anuladas o varias personas en un mismo día).
function carriles(citas) {
  const orden = [...citas].sort((a, b) => (a.inicio === b.inicio ? (a.fin < b.fin ? 1 : -1) : a.inicio < b.inicio ? -1 : 1));
  let grupo = [], fines = [], finGrupo = "";
  const cierra = () => { for (const c of grupo) c._n = fines.length; grupo = []; fines = []; finGrupo = ""; };
  for (const c of orden) {
    if (grupo.length && c.inicio >= finGrupo) cierra();
    let i = fines.findIndex((f) => f <= c.inicio);
    if (i < 0) { i = fines.length; fines.push(c.fin); } else fines[i] = c.fin;
    c._carril = i; grupo.push(c);
    if (c.fin > finGrupo) finGrupo = c.fin;
  }
  cierra();
  return orden;
}

// En la semana de todo el equipo cada profesional tiene siempre su carril (mismo sitio y color cada día).
function porProfesional(citas) {
  const ids = estado.cat.personas.filter((p) => p.tiene_agenda).map((p) => p.id);
  for (const c of citas) { c._carril = Math.max(0, ids.indexOf(c.persona_id)); c._n = ids.length; }
  return citas;
}
function nombreCorto(n) { return n.split(/\s+/)[0]; }
function mayus(t) { return t ? t[0].toUpperCase() + t.slice(1) : t; }

async function moverCita(c, cambios, texto) {
  const r = await api("PATCH", `/api/citas/${c.id}`, { inicio: cambios.inicio || c.inicio.slice(0, 16), persona_id: cambios.persona_id, sala_id: cambios.sala_id });
  avisa([texto || `Cita movida al ${fecha(cambios.inicio || c.inicio)}.`, r && r.aviso].filter(Boolean).join(" "), r && r.aviso ? "atencion" : false);
}

// Veterinaria: la cita es de un animal; se nombra el animal y, entre paréntesis, su dueño.
function quienCita(c) { return c.animal ? `${c.animal} (${c.cliente})` : c.cliente; }

function tarjetaCita(c, modo, ini) {
  const pend = c.estado === "pendiente";
  const mini = modo === "mini", compacta = modo !== "dia";
  const aviso = c.avisos || (c.alertas || []).length ? "⚠ " : c.falta_consentimiento && c.estado === "pendiente" ? "✍ " : "";
  const caja = h("div", {
    class: `cita ${c.estado} ev-${c.estado_visible}${compacta ? " compacta" : ""}${mini ? " mini" : ""}`, style: colorPersona(c.persona_id),
    draggable: pend ? "true" : "false", tabindex: "0", role: "button", dataset: { cita: String(c.id) },
    title: `${c.inicio.slice(11, 16)}–${c.fin.slice(11, 16)} · ${quienCita(c)} · ${c.servicio} · ${c.persona}`,
    "aria-label": `${c.inicio.slice(11, 16)} a ${c.fin.slice(11, 16)}, ${quienCita(c)}, ${c.servicio}, ${c.persona}, ${(ESTADO_CITA[c.estado_visible] || [""])[0]}${pend ? ". Flechas para mover" : ""}`,
  },
  mini ? h("strong", {}, aviso + (c.animal || nombreCorto(c.cliente))) : h("strong", {}, aviso + `${c.inicio.slice(11, 16)} ${c.animal ? `${c.animal} · ${nombreCorto(c.cliente)}` : c.cliente}`),
  mini ? null : h("span", { class: "servicio-cita" }, c.servicio,
    !compacta && estado.agendaPor === "persona" && c.sala ? ` · ${c.sala}` : "",
    !compacta && c.online ? " · videollamada" : "",
    estado.agendaPor === "sala" && !compacta ? ` · ${c.persona}` : ""),
  !compacta && c.avisos ? h("div", { class: "aviso-cita" }, c.avisos) : null,
  !compacta ? (c.alertas || []).map((a) => h("div", { class: "aviso-cita salud" }, a)) : null,
  !compacta && c.falta_consentimiento && c.estado === "pendiente" ? h("div", { class: "aviso-cita firma" }, `✍ Falta firmar: ${c.falta_consentimiento}`) : null,
  h("span", { class: `marca-cita m-${c.estado_visible}` }, h("span", { "aria-hidden": "true" }, (ESTADO_CITA[c.estado_visible] || ["", "", ""])[2] + " "),
    c.cobrada ? "Cobrada" : (ESTADO_CITA[c.estado_visible] || [c.estado])[0]));
  const top = ((minutos(c.inicio.slice(11, 16)) - ini) / 5) * PX_5MIN;
  const alto = ((minutos(c.fin.slice(11, 16)) - minutos(c.inicio.slice(11, 16))) / 5) * PX_5MIN - 2;
  caja.style.top = `${top + 1}px`;
  caja.style.height = `${Math.max(alto, 22)}px`;
  const n = c._n || 1;
  if (n > 1) { caja.style.left = `calc(${(c._carril / n) * 100}% + 3px)`; caja.style.width = `calc(${100 / n}% - 6px)`; caja.style.right = "auto"; }
  caja.addEventListener("click", (ev) => { ev.stopPropagation(); dialogoDetalleCita(c); });
  caja.addEventListener("dragstart", (ev) => { ev.dataTransfer.setData("text/plain", String(c.id)); caja.classList.add("arrastrando"); });
  caja.addEventListener("dragend", () => caja.classList.remove("arrastrando"));
  caja.addEventListener("keydown", intenta(async (ev) => {
    if (ev.key === "Enter" || ev.key === " ") { ev.preventDefault(); dialogoDetalleCita(c); return; }
    const pasos = { ArrowUp: -PASO, ArrowDown: PASO, ArrowLeft: estado.vistaAgenda === "semana" ? -1440 : 0, ArrowRight: estado.vistaAgenda === "semana" ? 1440 : 0 };
    if (!pend || !pasos[ev.key]) return;
    ev.preventDefault();
    const destino = sumarMin(c.inicio, pasos[ev.key]);
    await moverCita(c, { inicio: destino }, `Cita movida a las ${destino.slice(11, 16)}${destino.slice(0, 10) !== c.inicio.slice(0, 10) ? " del " + fecha(destino.slice(0, 10)) : ""}.`);
    await pintaAgenda();
    const otra = document.querySelector(`[data-cita="${c.id}"]`);
    if (otra) otra.focus();
  }));
  return caja;
}

// Fit (F3): las clases del monitor, como bloques en su agenda (no se dan citas encima). Tocarla abre la clase.
function bloqueClaseAgenda(k, ini, compacta) {
  const caja = h("div", { class: `clase-agenda${compacta ? " compacta" : ""}`, tabindex: "0", role: "button",
    title: `${k.inicio.slice(11, 16)}–${k.fin.slice(11, 16)} · Clase de ${k.tipo} · ${k.sala} · ${k.reservadas} de ${k.plazas} plazas`,
    "aria-label": `Clase de ${k.tipo} de ${k.inicio.slice(11, 16)} a ${k.fin.slice(11, 16)} en ${k.sala}, ${k.reservadas} de ${k.plazas} plazas` },
  h("strong", {}, `${compacta ? "" : k.inicio.slice(11, 16) + " "}${k.tipo}`),
  compacta ? null : h("span", { class: "servicio-cita" }, `Clase · ${k.sala} · ${k.reservadas}/${k.plazas}`));
  caja.style.top = `${((minutos(k.inicio.slice(11, 16)) - ini) / 5) * PX_5MIN + 1}px`;
  caja.style.height = `${Math.max(((minutos(k.fin.slice(11, 16)) - minutos(k.inicio.slice(11, 16))) / 5) * PX_5MIN - 2, 22)}px`;
  const abre = (ev) => { ev.stopPropagation(); dialogoClase(k.id).catch((e) => avisa(e.message, true)); };
  caja.addEventListener("click", abre);
  caja.addEventListener("keydown", (ev) => { if (ev.key === "Enter" || ev.key === " ") { ev.preventDefault(); abre(ev); } });
  return caja;
}

function columnaAgenda(dia, tramos, ini, fin, citas, datosNueva, clasesCol = []) {
  const cuerpo = h("div", { class: "cuerpo-col" });
  const abierto = (m) => tramos.some((t) => minutos(t.abre) <= m && m < minutos(t.cierra));
  for (let m = ini; m < fin; m += PASO) {
    const libre = abierto(m);
    const inicio = `${dia}T${hhmm(m)}`;
    const franja = h("div", { class: `franja${m % 60 === 45 ? " hora" : ""} ${libre ? "libre" : "cerrado"}`, dataset: { inicio }, title: libre ? `Nueva cita a las ${hhmm(m)}` : null });
    if (libre) {
      franja.addEventListener("click", () => dialogoCita({ inicio, ...datosNueva }));
      franja.addEventListener("dragover", (ev) => { ev.preventDefault(); franja.classList.add("sobre"); });
      franja.addEventListener("dragleave", () => franja.classList.remove("sobre"));
      franja.addEventListener("drop", intenta(async (ev) => {
        ev.preventDefault(); franja.classList.remove("sobre");
        const id = Number(ev.dataTransfer.getData("text/plain"));
        if (!id) return;
        await moverCita({ id, inicio }, { inicio, ...datosNueva });
        pintaAgenda();
      }));
    }
    cuerpo.append(franja);
  }
  const semanaEquipo = estado.vistaAgenda === "semana" && !estado.filtro.persona_id;
  for (const k of clasesCol) cuerpo.append(bloqueClaseAgenda(k, ini, estado.vistaAgenda === "semana"));
  for (const c of semanaEquipo ? porProfesional(citas) : carriles(citas)) cuerpo.append(tarjetaCita(c, estado.vistaAgenda === "semana" ? (semanaEquipo ? "mini" : "semana") : "dia", ini));
  if (dia === hoyISO()) {
    const linea = h("div", { class: "ahora", "aria-hidden": "true" });
    const coloca = () => {
      const m = new Date().getHours() * 60 + new Date().getMinutes();
      linea.hidden = m < ini || m > fin;
      linea.style.top = `${((m - ini) / 5) * PX_5MIN}px`;
    };
    coloca();
    estado.relojes.push(coloca);
    cuerpo.append(linea);
  }
  return cuerpo;
}

function barraFiltros(ag) {
  const profesionales = estado.cat.personas.filter((p) => p.tiene_agenda);
  const recarga = () => pintaAgenda().catch((e) => avisa(e.message, true));
  const total = ORDEN_ESTADOS.filter((e) => e !== "anulada").reduce((s, e) => s + ag.recuento[e], 0);
  const chip = (clave, texto, n) => h("button", { type: "button", class: `chip${estado.filtro.estado === clave ? " activa" : ""}`, "aria-pressed": estado.filtro.estado === clave ? "true" : "false",
    onclick: () => { estado.filtro.estado = clave; recarga(); } },
  clave ? h("span", { class: `punto-estado e-${clave}`, "aria-hidden": "true" }) : null, texto, h("span", { class: "cuenta" }, String(n)));
  return h("div", { class: "filtros-agenda" },
    h("label", { class: "filtro-persona" }, h("span", { class: "solo-lector" }, nombreRol("profesional")),
      h("select", { "aria-label": nombreRol("profesional"), onchange: (ev) => { estado.filtro.persona_id = ev.target.value ? Number(ev.target.value) : null; recarga(); } },
        opciones(profesionales, estado.filtro.persona_id, "Todo el equipo"))),
    h("div", { class: "chips", role: "group", "aria-label": "Filtrar por estado" },
      chip(null, "Todas", total),
      ORDEN_ESTADOS.map((e) => (ag.recuento[e] || estado.filtro.estado === e ? chip(e, ESTADO_CITA[e][0], ag.recuento[e]) : null))),
    estado.vistaAgenda === "semana" && !estado.filtro.persona_id ? h("div", { class: "leyenda-equipo", "aria-label": "Colores del equipo" },
      profesionales.map((p) => h("span", {}, h("span", { class: "punto-persona", style: colorPersona(p.id), "aria-hidden": "true" }), p.nombre.split(" ")[0]))) : null,
    estado.vistaAgenda === "dia" && ag.puede_por_sala && estado.cat.salas.length ? h("div", { class: "segmentado columnas-agenda", role: "group", "aria-label": "Columnas de la agenda" },
      ["persona", "sala"].map((v) => h("button", { type: "button", class: ag.columnas_por === v ? "activa" : "", "aria-pressed": ag.columnas_por === v ? "true" : "false", onclick: () => {
        estado.columnasAgenda = v; try { localStorage.setItem("centros_columnas_agenda", v); } catch { /* sin almacenamiento */ } muestra("agenda");
      } }, v === "persona" ? "Equipo" : mayus(estado.cat.perfil.sala.plural) + (estado.cat.salas.some((x) => x.quirofano) ? " y quirófano" : "")))) : null);
}

async function pintaAgenda() {
  for (const t of estado.relojesId || []) clearInterval(t);
  estado.relojes = [];
  const semana = estado.vistaAgenda === "semana";
  const q = new URLSearchParams({ dia: estado.dia, vista: estado.vistaAgenda });
  if (estado.filtro.persona_id) q.set("persona_id", estado.filtro.persona_id);
  if (estado.filtro.estado) q.set("estado", estado.filtro.estado);
  const porSala = !semana && estado.columnasAgenda === "sala" && estado.cat.perfil.agenda_por !== "profesional";
  if (porSala) q.set("por", "sala");
  const [ag, esp] = await Promise.all([api("GET", "/api/agenda?" + q), api("GET", "/api/espera")]);
  const enEspera = esp.espera.filter((e) => !e.caducada).length;
  estado.agendaPor = ag.columnas_por;
  const fechaCampo = campoFecha(null, estado.dia, { etiqueta: "Ir al día", clase: "compacta", alCambiar: (v) => { estado.dia = v || hoyISO(); pintaAgenda().catch((e) => avisa(e.message, true)); } });
  const salto = semana ? 7 : 1;
  const ir = (n) => () => { estado.dia = n === 0 ? hoyISO() : sumarDias(estado.dia, n * salto); muestra("agenda"); };
  const cambiaVista = (v) => () => { estado.vistaAgenda = v; try { localStorage.setItem("centros_vista_agenda", v); } catch { /* sin almacenamiento */ } muestra("agenda"); };
  const persona = estado.filtro.persona_id;
  const barra = h("div", { class: "barra-agenda" },
    h("div", { class: "grupo-botones" },
      h("button", { type: "button", class: "secundario", onclick: ir(-1), "aria-label": semana ? "Semana anterior" : "Día anterior" }, "‹"),
      h("button", { type: "button", class: "secundario", onclick: ir(0) }, "Hoy"),
      h("button", { type: "button", class: "secundario", onclick: ir(1), "aria-label": semana ? "Semana siguiente" : "Día siguiente" }, "›")),
    fechaCampo,
    h("h2", {}, semana ? tituloSemana(ag.desde, ag.hasta) : fechaLarga(ag.dia)),
    h("div", { class: "segmentado", role: "group", "aria-label": "Vista" },
      h("button", { type: "button", class: semana ? "" : "activa", "aria-pressed": semana ? "false" : "true", onclick: cambiaVista("dia") }, "Día"),
      h("button", { type: "button", class: semana ? "activa" : "", "aria-pressed": semana ? "true" : "false", onclick: cambiaVista("semana") }, "Semana")),
    soloMira() ? null : h("button", { type: "button", class: "secundario", onclick: () => dialogoHueco({ persona_id: persona }) }, "Buscar hueco"),
    soloMira() ? null : h("button", { type: "button", class: "principal", onclick: () => dialogoCita({ inicio: `${ag.dia}T${(ag.dias[0].tramos[0] || { abre: "10:00" }).abre}`, persona_id: persona }) }, "Nueva cita"));
  const filtros = barraFiltros(ag);
  // La lista de espera, a la derecha de los filtros (C2, N6), con cuántos esperan.
  // R11 (F3): la lista de espera es de la oficina, no del jefe de obra.
  if (!esJefeObra() && !esLimpieza()) filtros.append(h("button", { type: "button", class: "secundario boton-espera", onclick: intenta(() => dialogoEspera()) }, "Lista de espera", enEspera ? h("span", { class: "contador", "aria-label": `${enEspera} en espera` }, String(enEspera)) : null));
  const abiertos = ag.dias.filter((d) => d.tramos.length);
  const festivo = !semana && ag.dias[0].festivo;
  if (!abiertos.length) return pinta(barra, filtros, h("div", { class: "tarjeta vacio-grande" }, h("strong", {}, semana ? "El centro está cerrado toda la semana" : festivo ? `Cerrado: ${festivo}` : "El centro está cerrado este día"), h("span", {}, festivo ? "Es un día cerrado del centro. Se cambia en Gestión › Horario y festivos." : "Elige otro día o cambia el horario en Gestión."), h("button", { type: "button", class: "secundario", onclick: ir(1) }, semana ? "Semana siguiente" : "Día siguiente")));
  if (!ag.columnas.length) return pinta(barra, filtros, h("div", { class: "tarjeta vacio-grande" }, h("strong", {}, "No hay nadie con agenda"), h("span", {}, "Da de alta al equipo en Gestión para empezar a dar citas.")));

  const ini = Math.min(...abiertos.flatMap((d) => d.tramos.map((t) => minutos(t.abre))));
  const fin = Math.max(...abiertos.flatMap((d) => d.tramos.map((t) => minutos(t.cierra))));
  const horas = h("div", { class: "col-horas" }, h("div", { class: "cab-col" }, ""));
  for (let m = ini; m < fin; m += PASO) horas.append(h("div", { class: "etiqueta-hora" }, m % 60 === 0 ? hhmm(m) : ""));
  const rejilla = h("div", { class: `rejilla${semana ? " semana" : ""}` }, horas);
  let columnas = 0;
  if (semana) {
    for (const d of ag.dias) {
      const citas = ag.citas.filter((c) => c.inicio.slice(0, 10) === d.dia);
      const fechaD = new Date(d.dia + "T12:00");
      const cerradoPor = d.festivo || d.ausencia;
      const tramosCol = persona && d.tramos_persona ? d.tramos_persona : d.tramos;
      const cab = h("button", { type: "button", class: `cab-col cab-dia${d.dia === hoyISO() ? " es-hoy" : ""}${d.tramos.length ? "" : " cerrado"}`, title: cerradoPor ? `${cerradoPor} · ver este día` : "Ver este día", onclick: () => { estado.dia = d.dia; cambiaVista("dia")(); } },
        h("span", { class: "dia-semana" }, fechaD.toLocaleDateString("es-ES", { weekday: "short" }).replace(".", "")),
        h("span", { class: "dia-num" }, String(fechaD.getDate())),
        cerradoPor && d.tramos.length ? h("span", { class: "motivo-cierre", title: cerradoPor }, cerradoPor) : null,
        d.tramos.length && !cerradoPor ? h("span", { class: "cuenta-dia", title: citas.length === 1 ? "1 cita" : `${citas.length} citas` }, String(citas.length)) : null);
      rejilla.append(h("div", { class: `col${d.tramos.length ? "" : " cerrada"}`, title: d.festivo && !d.tramos.length ? d.festivo : null }, cab, columnaAgenda(d.dia, tramosCol, ini, fin, citas, persona ? { persona_id: persona } : {}, persona ? (ag.clases || []).filter((k) => k.inicio.slice(0, 10) === d.dia) : [])));
      columnas++;
    }
  } else {
    const clave = ag.columnas_por === "sala" ? "sala_id" : "persona_id";
    for (const col of ag.columnas) {
      const citas = ag.citas.filter((x) => x[clave] === col.id);
      const datos = { [clave]: col.id };
      if (persona && clave === "sala_id") datos.persona_id = persona;
      const cab = h("div", { class: "cab-col", title: col.ausencia ? `${col.nombre} · ${col.ausencia}` : col.nombre }, ag.columnas_por === "persona" ? h("span", { class: "punto-persona", style: colorPersona(col.id), "aria-hidden": "true" }) : null, col.nombre,
        col.quirofano && !/quir[oó]fano/i.test(col.nombre) ? h("span", { class: "pastilla aviso" }, "Quirófano") : null,
        col.ausencia ? h("span", { class: "motivo-cierre" }, col.ausencia) : h("span", { class: "cuenta-dia" }, citas.length === 1 ? "1 cita" : `${citas.length} citas`,
          (() => { const n = (ag.clases || []).filter((k) => k[clave] === col.id).length; return n ? ` · ${n === 1 ? "1 clase" : `${n} clases`}` : ""; })()));
      rejilla.append(h("div", { class: `col${col.ausencia ? " ausente" : ""}` }, cab, columnaAgenda(ag.dia, col.tramos || ag.dias[0].tramos, ini, fin, citas, datos, (ag.clases || []).filter((k) => k[clave] === col.id))));
      columnas++;
    }
  }
  rejilla.style.gridTemplateColumns = semana ? `56px ${ag.dias.map((d) => (d.tramos.length ? "minmax(92px, 1fr)" : "52px")).join(" ")}` : `56px repeat(${columnas}, minmax(160px, 1fr))`;
  const pistas = h("p", { class: "pista-agenda tenue" }, "Toca un hueco para dar cita. Arrastra una cita para moverla o selecciónala y usa las flechas",
    semana ? " (↑↓ 15 minutos, ←→ un día). Toca el nombre de un día para verlo en detalle o elige un profesional para ver solo su semana." : " (↑↓ 15 minutos).");
  pinta(barra, filtros, ag.caja_cerrada && !semana ? h("p", { class: "alerta" }, "La caja de este día está cerrada.") : null,
    ag.citas.length || !estado.filtro.estado ? null : h("p", { class: "tarjeta tenue" }, `No hay citas «${ESTADO_CITA[estado.filtro.estado][0].toLowerCase()}» en ${semana ? "esta semana" : "este día"}.`),
    rejilla, pistas);
  if (estado.relojes.length) estado.relojesId = [setInterval(() => { for (const f of estado.relojes) f(); }, 30000)];
}

function dialogoHueco(pre) {
  const cat = estado.cat;
  const profesionales = cat.personas.filter((p) => p.tiene_agenda);
  const desdeDia = estado.dia > hoyISO() ? estado.dia : hoyISO();
  const lista = h("div", { class: "lista-huecos", "aria-live": "polite" });
  const form = h("form", {},
    h("h2", {}, "Buscar hueco"),
    h("p", { class: "tenue" }, "Elige el servicio y te enseño las primeras horas libres. Toca una para dar la cita."),
    h("label", {}, "Servicio", h("select", { name: "servicio_id", required: true }, opciones(cat.servicios.filter((s) => !s.solo_caja).map((s) => ({ id: s.id, nombre: `${s.nombre} · ${s.duracion_min} min · ${euros(s.precio_cent)}` })), pre.servicio_id || null, "Elige un servicio"))),
    h("div", { class: "fila" },
      h("label", {}, nombreRol("profesional"), h("select", { name: "persona_id" }, opciones(profesionales, pre.persona_id || null, "Cualquiera"))),
      h("div", { class: "campo" }, h("span", { class: "etiqueta-campo" }, "A partir del"), campoFecha("desde", desdeDia, { etiqueta: "A partir del" }))),
    h("div", { class: "acciones" }, h("button", { type: "button", class: "secundario", onclick: cierraDialogo }, "Cerrar"),
      h("button", { type: "button", class: "secundario", title: "Si ninguna hora le viene bien, te avisamos cuando se libere una", onclick: () => dialogoApuntarEspera({ servicio_id: Number(valor(form, "servicio_id")) || null, persona_id: Number(valor(form, "persona_id")) || null, desde: valor(form, "desde"), cliente: pre.cliente }) }, "Apuntar en la lista de espera"),
      h("button", { type: "submit" }, "Buscar")),
    lista);
  form.addEventListener("submit", intenta(async (ev) => {
    ev.preventDefault();
    const dia = valor(form, "desde") || hoyISO();
    const q = new URLSearchParams({ servicio_id: valor(form, "servicio_id"), desde: dia === hoyISO() ? ahoraISO() : `${dia}T00:00`, cuantos: "10" });
    if (valor(form, "persona_id")) q.set("persona_id", valor(form, "persona_id"));
    lista.replaceChildren(h("p", { class: "tenue" }, "Buscando…"));
    const r = await api("GET", "/api/huecos?" + q);
    if (!r.huecos.length) { lista.replaceChildren(h("p", { class: "vacio" }, "No hay huecos en los próximos 30 días con esos datos. Prueba con otro profesional.")); return; }
    const porDia = {};
    for (const x of r.huecos) (porDia[x.inicio.slice(0, 10)] ||= []).push(x);
    lista.replaceChildren(...Object.entries(porDia).map(([d, hs]) => h("div", { class: "dia-huecos" },
      h("h3", {}, fechaLarga(d)),
      h("div", { class: "chips" }, hs.map((x) => h("button", { type: "button", class: "chip hueco", onclick: () => dialogoCita({ inicio: x.inicio, persona_id: x.persona_id, sala_id: x.sala_id, servicio_id: Number(valor(form, "servicio_id")), cliente: pre.cliente }) },
        h("strong", {}, x.inicio.slice(11, 16)), ` · ${x.persona}${x.sala ? " · " + x.sala : ""}`))))));
  }));
  abreDialogo(form);
  form.elements.servicio_id.focus();
}

// Quirófano (veterinaria, VE3): las cirugías van a un quirófano y el quirófano solo se reserva para ellas.
function salasDelServicio(servicioId) {
  const cat = estado.cat;
  if (!cat.salas.some((x) => x.quirofano)) return cat.salas;
  const s = cat.servicios.find((x) => x.id === Number(servicioId));
  return s ? cat.salas.filter((x) => !!x.quirofano === !!s.quirofano) : cat.salas;
}
function nombreSala(x) { return x.quirofano ? `${x.nombre} (quirófano)` : x.nombre; }
function ponSalas(select, servicioId, elegida) {
  const lista = salasDelServicio(servicioId);
  const valorAntes = elegida != null ? Number(elegida) : Number(select.value) || null;
  select.replaceChildren(...opciones(lista.map((x) => ({ id: x.id, nombre: x.quirofano && lista.every((y) => y.quirofano) ? x.nombre : nombreSala(x) })),
    lista.some((x) => x.id === valorAntes) ? valorAntes : null, "Sin " + estado.cat.perfil.sala.singular.toLowerCase()));
}

function dialogoCita(pre) {
  if (soloMira()) return avisa("Las citas las dan el titular y administración.", true);  // B5: el colaborador de un autónomo
  const cat = estado.cat;
  const profesionales = cat.personas.filter((p) => p.tiene_agenda);
  const cuando = campoFechaHora("inicio", pre.inicio, { etiqueta: "Día y hora" });
  // Veterinaria: la cita es de uno de los animales del cliente (se cargan al elegirlo).
  const conAnimal = tieneModulo("animales");
  const selAnimal = h("select", { name: "animal_id", required: true }, h("option", { value: "" }, "Elige primero el cliente"));
  const cargaAnimales = intenta(async (clienteId) => {
    const r = await api("GET", `/api/clientes/${clienteId}/animales`);
    const vivos = r.animales.filter((a) => !a.baja);
    selAnimal.replaceChildren(h("option", { value: "" }, vivos.length ? "Elige el animal" : "Sin animales: dalo de alta en su ficha"),
      ...vivos.map((a) => h("option", { value: String(a.id), selected: a.id === pre.animal_id }, `${a.nombre} · ${a.especie_texto}${a.raza ? ` · ${a.raza}` : ""}`)));
    if (vivos.length === 1) selAnimal.value = String(vivos[0].id);
  });
  if (conAnimal && pre.cliente) cargaAnimales(pre.cliente.id);
  const form = h("form", {},
    h("h2", {}, "Nueva cita"),
    selectorCliente(pre.cliente || null, conAnimal ? cargaAnimales : null),
    conAnimal ? h("label", {}, "Animal", selAnimal) : null,
    h("label", {}, "Servicio", h("select", { name: "servicio_id", required: true }, opciones(cat.servicios.filter((s) => !s.solo_caja).map((s) => ({ id: s.id, nombre: `${s.nombre} · ${s.duracion_min} min · ${euros(s.precio_cent)}` })), pre.servicio_id || null, "Elige un servicio"))),
    h("div", { class: "fila" },
      h("label", {}, nombreRol("profesional"), h("select", { name: "persona_id", required: true }, opciones(profesionales, pre.persona_id || null, "Elige"))),
      cat.salas.length ? h("label", {}, mayus(cat.perfil.sala.singular), h("select", { name: "sala_id" }, opciones(salasDelServicio(pre.servicio_id), pre.sala_id || null, "Sin " + cat.perfil.sala.singular.toLowerCase()))) : null),
    h("div", { class: "fila" },
      h("div", { class: "campo" }, h("span", { class: "etiqueta-campo" }, "Día y hora"), cuando),
      h("button", { type: "button", class: "secundario", onclick: intenta(async () => {
        const servicio = valor(form, "servicio_id");
        if (!servicio) throw new Error("Elige primero el servicio.");
        const q = new URLSearchParams({ servicio_id: servicio, desde: valor(form, "inicio") });
        if (valor(form, "persona_id")) q.set("persona_id", valor(form, "persona_id"));
        if (valor(form, "sala_id")) q.set("sala_id", valor(form, "sala_id"));
        const r = await api("GET", "/api/hueco?" + q);
        if (!r.hueco) throw new Error("No hay hueco en los próximos 30 días.");
        cuando.poner(r.hueco.inicio);
        form.elements.persona_id.value = String(r.hueco.persona_id);
        if (form.elements.sala_id) form.elements.sala_id.value = r.hueco.sala_id ? String(r.hueco.sala_id) : "";
        avisa(`Primer hueco: ${fechaLarga(r.hueco.inicio.slice(0, 10))}, a las ${r.hueco.inicio.slice(11, 16)}.`);
      }) }, "Primer hueco")),
    h("label", {}, "Notas", h("input", { name: "notas", maxlength: 500, placeholder: "Opcional" })),
    h("div", { class: "acciones" }, h("button", { type: "button", class: "secundario", onclick: cierraDialogo }, "Cancelar"), h("button", { type: "submit" }, "Guardar cita")));
  if (form.elements.sala_id) {
    ponSalas(form.elements.sala_id, pre.servicio_id, pre.sala_id || null);
    form.elements.servicio_id.addEventListener("change", () => ponSalas(form.elements.sala_id, valor(form, "servicio_id")));
  }
  form.addEventListener("submit", intenta(async (ev) => {
    ev.preventDefault();
    if (!valor(form, "cliente_id")) throw new Error("Elige el cliente.");
    if (!valor(form, "servicio_id")) throw new Error("Elige el servicio.");
    if (!valor(form, "persona_id")) throw new Error("Elige quién atiende la cita.");
    if (conAnimal && !valor(form, "animal_id")) throw new Error("Elige el animal de la cita.");
    const inicio = valor(form, "inicio").slice(0, 16);
    const r = await api("POST", "/api/citas", {
      cliente_id: Number(valor(form, "cliente_id")), servicio_id: Number(valor(form, "servicio_id")),
      persona_id: Number(valor(form, "persona_id")), sala_id: valor(form, "sala_id") ? Number(valor(form, "sala_id")) : null,
      inicio, notas: valor(form, "notas") || null, animal_id: conAnimal ? Number(valor(form, "animal_id")) : null,
    });
    cierraDialogo(); avisa([`Cita guardada: ${fechaLarga(inicio.slice(0, 10))}, a las ${inicio.slice(11, 16)}.`, r.aviso].filter(Boolean).join(" "), r.aviso ? "atencion" : false); estado.dia = inicio.slice(0, 10); muestra("agenda");
  }));
  abreDialogo(form);
}

function dialogoDetalleCita(c) {
  if (soloMira()) return detalleCitaColaborador(c);
  const cat = estado.cat;
  const pendiente = c.estado === "pendiente";
  const tras = (texto) => { cierraDialogo(); avisa(texto); refrescaVista(); };
  const mueve = (minutosMas, texto) => h("button", { type: "button", class: "secundario", onclick: intenta(async () => {
    const destino = sumarMin(c.inicio, minutosMas);
    await moverCita(c, { inicio: destino }, `Cita movida: ${fechaLarga(destino.slice(0, 10))}, a las ${destino.slice(11, 16)}.`);
    cierraDialogo(); refrescaVista();
  }) }, texto);
  const form = h("form", { class: "mover-cita" },
    h("h3", {}, "Mover la cita"),
    h("div", { class: "botones-mover" }, mueve(-PASO, "15 min antes"), mueve(PASO, "15 min después"), mueve(1440, "Al día siguiente"), mueve(7 * 1440, "Una semana después")),
    h("div", { class: "fila" },
      h("div", { class: "campo" }, h("span", { class: "etiqueta-campo" }, "Otro día y hora"), campoFechaHora("inicio", c.inicio.slice(0, 16), { etiqueta: "Otro día y hora" })),
      h("label", {}, nombreRol("profesional"), h("select", { name: "persona_id" }, opciones(cat.personas.filter((p) => p.tiene_agenda), c.persona_id))),
      cat.salas.length ? h("label", {}, mayus(cat.perfil.sala.singular), h("select", { name: "sala_id" }, opciones(salasDelServicio(c.servicio_id), c.sala_id, "Sin " + cat.perfil.sala.singular.toLowerCase()))) : null,
      h("button", { type: "submit", class: "secundario" }, "Mover")));
  form.addEventListener("submit", intenta(async (ev) => {
    ev.preventDefault();
    await moverCita(c, { inicio: valor(form, "inicio").slice(0, 16), persona_id: Number(valor(form, "persona_id")), sala_id: valor(form, "sala_id") ? Number(valor(form, "sala_id")) : null });
    cierraDialogo(); refrescaVista();
  }));
  const dato = (etiqueta, texto) => h("div", {}, h("dt", {}, etiqueta), h("dd", {}, texto));
  abreDialogo(
    h("div", { class: "cabecera-dialogo" }, h("h2", {}, quienCita(c)), pastillaEstado(c)),
    c.avisos ? h("p", { class: "alerta" }, "⚠ " + c.avisos) : null,
    (c.alertas || []).map((a) => h("p", { class: "alerta salud" }, "⚠ " + a)),
    c.falta_consentimiento && c.estado === "pendiente" ? h("div", { class: "falta-firma" }, h("span", { class: "icono-firma", "aria-hidden": "true" }, "✍"),
      h("div", {}, h("strong", {}, `Falta firmar «${c.falta_consentimiento}»`), h("span", { class: "tenue pequeno" }, `${c.servicio} lo pide antes de empezar.`)),
      h("button", { type: "button", class: "pequeno", onclick: intenta(() => firmarConsentimiento({ id: c.cliente_id, nombre: c.cliente }, c.falta_consentimiento, refrescaVista, c)) }, "Firmar ahora")) : null,
    !["anulada", "no_vino"].includes(c.estado) ? bloqueVideollamada(c, () => { cierraDialogo(); refrescaVista(); }) : null,
    h("dl", { class: "datos-cita" },
      dato("Cuándo", `${fechaLarga(c.inicio.slice(0, 10))}, de ${c.inicio.slice(11, 16)} a ${c.fin.slice(11, 16)}`),
      dato("Servicio", tieneModulo("presupuestos") ? c.servicio : `${c.servicio} · ${euros(c.precio_cent)}`),
      dato("Atiende", c.persona + (c.sala ? ` · ${c.sala}` : c.online ? " · por videollamada" : "")),
      c.telefono ? dato("Teléfono", tel(c.telefono)) : null,
      c.confirmada_en ? dato("Confirmada", fecha(c.confirmada_en)) : null,
      c.llego_en ? dato("Llegó", `a las ${c.llego_en.slice(11, 16)}`) : null,
      c.cobrada ? dato("Cobro", "Cobrada") : null,
      c.notas ? dato("Notas", c.notas) : null),
    h("div", { class: "acciones acciones-cita" },
      pendiente && !c.llego_en && !c.confirmada_en ? h("button", { type: "button", class: "secundario", onclick: intenta(async () => { await api("POST", `/api/citas/${c.id}/confirmar`); tras(`Cita de ${c.cliente} confirmada.`); }) }, "✓ Confirmada") : null,
      // Alojamientos (A11, F7): «Han llegado» es de la reserva (empieza el plazo del art. 6.3 b del RD 933/2021); la cita no lo lleva.
      !tieneModulo("presupuestos") && pendiente && !c.llego_en && !tieneModulo("reservas") ? h("button", { type: "button", class: "secundario", onclick: intenta(async () => { await api("POST", `/api/citas/${c.id}/llegada`); tras(`${c.cliente} ya está ${tieneModulo("coches") ? "aquí" : "en el centro"}.`); }) }, "Ha llegado") : null,
      pendiente && !c.llego_en ? h("button", { type: "button", class: "secundario", onclick: intenta(async () => { if (!(await confirma(`¿${c.cliente} no ha venido?`, ["La cita queda como «no vino» y cuenta en su ficha.", "El hueco no se libera: la hora ya ha pasado o está pasando."], "No vino", true))) return; await api("POST", `/api/citas/${c.id}/no_vino`); tras("Marcada como «no vino»."); }) }, "No vino") : null,
      c.estado === "no_vino" && !tieneModulo("reservas") ? h("button", { type: "button", class: "secundario", onclick: intenta(async () => { await api("POST", `/api/citas/${c.id}/al_final_vino`); tras(`${c.cliente} ha venido: la cita vuelve a estar en marcha.`); }) }, "Al final ha venido") : null,
      sinClientesNiCaja() ? null : h("button", { type: "button", class: "secundario", onclick: () => { cierraDialogo(); abreFicha(c.cliente_id); } }, "Ver ficha"),
      tieneModulo("notas_sesion") && esClinico() && !["anulada", "no_vino"].includes(c.estado) && c.inicio.slice(0, 10) <= hoyISO()
        ? h("button", { type: "button", class: "secundario", onclick: intenta(() => dialogoNota(c)) }, "Nota de la sesión") : null,
      tieneModulo("notas_confidenciales") && estado.yo.notas_confidenciales && c.persona_id === estado.yo.id && !["anulada", "no_vino"].includes(c.estado) && c.inicio.slice(0, 10) <= hoyISO()
        ? h("button", { type: "button", class: "secundario", onclick: intenta(() => dialogoConfidencial(c)) }, "🔒 Nota de la sesión") : null,
      c.telefono && pendiente ? h("a", { class: "boton secundario", href: enlaceWhatsApp(c.telefono, `Hola, ${c.cliente.split(" ")[0]}. Te recordamos tu cita del ${fechaLarga(c.inicio.slice(0, 10))} a las ${c.inicio.slice(11, 16)} en ${cat.centro.nombre}.${c.online && c.enlace_video ? ` Es por videollamada: entra desde aquí unos minutos antes, ${c.enlace_video}.` : ""} ¿Nos confirmas que ${c.online ? "te conectas" : "vienes"}?`), target: "_blank", rel: "noopener" }, "WhatsApp") : null,
      // Taller (T16, F4): la cita no se cobra como un ticket; lleva a la ficha del cliente para «Recibir el coche».
      tieneModulo("ordenes") ? (esGestion() && !["anulada", "no_vino"].includes(c.estado) ? h("button", { type: "button", onclick: () => { cierraDialogo(); abreFicha(c.cliente_id); } }, "Recibir el coche") : null)
        : !tieneModulo("coches") && !tieneModulo("presupuestos") && !c.cobrada && !tieneModulo("reservas") && !["anulada", "no_vino"].includes(c.estado) ? h("button", { type: "button", onclick: () => { cierraDialogo(); cobrarCita(c); } }, "Cobrar") : null),  // alojamientos (A11, F4): la estancia se factura en su reserva
    pendiente ? form : null,
    h("div", { class: "acciones" },
      pendiente ? h("button", { type: "button", class: "peligro", onclick: intenta(async () => {
        if (!(await confirma(`¿Anular la cita de ${c.cliente}?`, [`${fechaLarga(c.inicio.slice(0, 10))} a las ${c.inicio.slice(11, 16)} · ${c.servicio}.`, "El hueco queda libre para otra cita.", "La cita anulada se queda en su ficha."], "Anular la cita", true))) return;
        const r = await api("POST", `/api/citas/${c.id}/anular`); tras(r.aviso ? `Cita anulada. ${r.aviso}` : "Cita anulada.");
        if (r.espera && r.espera.length) dialogoHuecoLibre(r.hueco, r.espera);
      }) }, "Anular cita") : null,
      h("button", { type: "button", class: "secundario", onclick: cierraDialogo }, "Cerrar")));
}


// --- Lista de espera (C2, N6) ---
function textoEspera(e) {
  return [e.persona ? `con ${e.persona}` : "con cualquiera", e.hasta ? `del ${fecha(e.desde).slice(0, 5)} al ${fecha(e.hasta)}` : `desde el ${fecha(e.desde)}`, e.franja_texto].join(" · ");
}
// En veterinaria, el animal delante del dueño: «Toby · Claudia Pérez».
function quienEspera(e) { return e.animal ? `${e.animal} · ${e.cliente}` : e.cliente; }
function mensajeHueco(e, inicio) {
  return `Hola, ${e.cliente.split(" ")[0]}. Se ha quedado libre un hueco el ${fechaLarga(inicio.slice(0, 10))} a las ${inicio.slice(11, 16)} para ${e.servicio.toLowerCase()}${e.animal ? ` de ${e.animal}` : ""} en ${estado.cat.centro.nombre}. ¿Te viene bien? Contéstanos y te lo reservamos.`;
}
// WhatsApp con un toque: abre el mensaje listo y apunta que se avisó (nada se envía solo).
function botonAvisar(e, inicio, alAvisar) {
  if (!e.telefono) return h("span", { class: "tenue pequeno" }, "Sin teléfono en la ficha");
  return h("a", { class: "boton secundario", href: enlaceWhatsApp(e.telefono, mensajeHueco(e, inicio)), target: "_blank", rel: "noopener",
    onclick: () => { api("POST", `/api/espera/${e.id}/avisado`).then(() => { avisa(`Avisado ${e.cliente.split(" ")[0]} por WhatsApp.`); if (alAvisar) alAvisar(); }).catch((x) => avisa(x.message, true)); } },
  e.avisos ? "Volver a avisar" : "Avisar por WhatsApp");
}

// Tras anular: el hueco que queda libre y, por orden de llegada a la lista, a quién le cabe.
// La cita que sale de la lista de espera, con el aviso si el cliente (o el animal) ya tiene otra a esa hora.
function avisaCitaEspera(e, inicio, r) {
  avisa([`Cita para ${quienEspera(e)}: ${fechaLarga(inicio.slice(0, 10))}, a las ${inicio.slice(11, 16)}.`, r && r.aviso].filter(Boolean).join(" "),
    r && r.aviso ? "atencion" : false);
}

function dialogoHuecoLibre(hueco, candidatos) {
  const persona = (estado.cat.personas.find((p) => p.id === hueco.persona_id) || {}).nombre || "";
  const fila = (e) => h("li", {},
    h("div", { class: "quien-espera" }, h("strong", {}, quienEspera(e)), h("span", { class: "tenue pequeno" }, `${e.servicio} · ${e.duracion_min} min · espera desde el ${fecha(e.creado_en.slice(0, 10))}`),
      e.nota ? h("span", { class: "pequeno" }, e.nota) : null, e.avisado_en ? h("span", { class: "pequeno tenue" }, `Avisado el ${fecha(e.avisado_en.slice(0, 10))} a las ${e.avisado_en.slice(11, 16)}`) : null),
    h("div", { class: "acciones-espera" }, botonAvisar(e, e.inicio),
      h("button", { type: "button", class: "pequeno", onclick: intenta(async () => {
        const r = await api("POST", `/api/espera/${e.id}/citar`, { inicio: e.inicio, persona_id: e.persona_id_hueco, sala_id: e.sala_id_hueco });
        cierraDialogo(); avisaCitaEspera(e, e.inicio, r); refrescaVista();
      }) }, "Dar la cita")));
  abreDialogo(h("h2", {}, "Hueco libre"),
    h("div", { class: "hueco-libre" }, h("span", { class: "hora-libre" }, hueco.inicio.slice(11, 16)),
      h("div", {}, h("strong", {}, mayus(fechaLarga(hueco.inicio.slice(0, 10)))), h("span", { class: "tenue pequeno" }, `De ${hueco.inicio.slice(11, 16)} a ${hueco.fin.slice(11, 16)} · con ${persona}`))),
    h("p", { class: "tenue" }, candidatos.length === 1 ? "Una persona de la lista de espera cabe en este hueco:" : `${candidatos.length} personas de la lista de espera caben en este hueco, por orden de llegada:`),
    h("ul", { class: "lista-espera" }, candidatos.map(fila)),
    h("p", { class: "tenue pequeno" }, "«Avisar» abre WhatsApp con el mensaje listo; tú decides si lo envías. Cuando conteste que sí, «Dar la cita»."),
    h("div", { class: "acciones" }, h("button", { type: "button", class: "secundario", onclick: cierraDialogo }, "Ahora no")));
}

async function dialogoEspera() {
  const r = await api("GET", "/api/espera");
  const repinta = () => dialogoEspera().catch((x) => avisa(x.message, true));
  const huecosDe = (e, caja) => intenta(async () => {
    const desde = e.desde > hoyISO() ? `${e.desde}T00:00` : ahoraISO();
    const q = new URLSearchParams({ servicio_id: String(e.servicio_id), desde, cuantos: "6" });
    if (e.persona_id) q.set("persona_id", String(e.persona_id));
    caja.replaceChildren(h("p", { class: "tenue pequeno" }, "Buscando…"));
    const lista = (await api("GET", "/api/huecos?" + q)).huecos.filter((x) => (!e.hasta || x.inicio.slice(0, 10) <= e.hasta)
      && (e.franja === "cualquiera" || (e.franja === "manana") === (x.inicio.slice(11, 16) < "14:00")));
    if (!lista.length) { caja.replaceChildren(h("p", { class: "tenue pequeno" }, "Ahora no hay hueco con lo que pidió. Te lo propongo cuando se anule una cita.")); return; }
    caja.replaceChildren(h("div", { class: "chips" }, lista.map((x) => h("button", { type: "button", class: "chip hueco", onclick: intenta(async () => {
      if (!(await confirma(`¿Cita para ${quienEspera(e)}?`, [`${fechaLarga(x.inicio.slice(0, 10))}, a las ${x.inicio.slice(11, 16)} · ${e.servicio} con ${x.persona}.`, "Sale de la lista de espera."], "Dar la cita"))) return;
      const r = await api("POST", `/api/espera/${e.id}/citar`, { inicio: x.inicio, persona_id: x.persona_id, sala_id: x.sala_id });
      avisaCitaEspera(e, x.inicio, r); cierraDialogo(); refrescaVista();
    }) }, h("strong", {}, `${fecha(x.inicio.slice(0, 10)).slice(0, 5)} ${x.inicio.slice(11, 16)}`), ` · ${x.persona}`))));
  });
  const fila = (e) => {
    const caja = h("div", { class: "huecos-espera" });
    return h("li", { class: e.caducada ? "caducada" : null },
      h("div", { class: "quien-espera" }, h("strong", {}, quienEspera(e)), h("span", { class: "pequeno" }, `${e.servicio} · ${textoEspera(e)}`),
        e.nota ? h("span", { class: "pequeno tenue" }, e.nota) : null,
        e.caducada ? h("span", { class: "pastilla mal" }, "Ya pasó su fecha") : e.avisado_en ? h("span", { class: "pequeno tenue" }, `Avisado ${plural(e.avisos, "vez", "veces")}, la última el ${fecha(e.avisado_en.slice(0, 10))}`) : null),
      h("div", { class: "acciones-espera" },
        h("button", { type: "button", class: "secundario pequeno", onclick: huecosDe(e, caja) }, "Buscar hueco"),
        h("button", { type: "button", class: "peligro pequeno", onclick: intenta(async () => {
          if (!(await confirma(`¿Quitar a ${e.cliente} de la lista?`, [`${e.servicio} · ${textoEspera(e)}.`, "Ya no se le propondrá cuando se libere un hueco."], "Quitar de la lista", true))) return;
          await api("POST", `/api/espera/${e.id}/quitar`); avisa(`${e.cliente} ya no está en la lista de espera.`); repinta(); refrescaVista();
        }) }, "Quitar")),
      h("div", { style: "grid-column: 1 / -1" }, caja));
  };
  abreDialogo(h("div", { class: "cabecera-dialogo" }, h("h2", {}, "Lista de espera"), h("button", { type: "button", onclick: () => dialogoApuntarEspera({}) }, "Apuntar a alguien")),
    h("p", { class: "tenue" }, "Quien quiere venir antes de lo que hay. Al anular una cita te digo a quién le cabe el hueco, por orden de llegada."),
    r.espera.length ? h("ul", { class: "lista-espera" }, r.espera.map(fila))
      : h("div", { class: "vacio-grande" }, h("strong", {}, "Nadie en la lista de espera"), h("span", {}, "Cuando un cliente quiera una hora que no hay, apúntalo y te aviso al liberarse un hueco."),
        h("button", { type: "button", class: "secundario", onclick: () => dialogoApuntarEspera({}) }, "Apuntar al primero")),
    h("div", { class: "acciones" }, h("button", { type: "button", class: "secundario", onclick: cierraDialogo }, "Cerrar")));
}

function dialogoApuntarEspera(pre) {
  const cat = estado.cat;
  // Veterinaria: el apunte es de uno de los animales del cliente, como la cita que saldrá de él (repaso 07/12).
  const conAnimal = tieneModulo("animales");
  const selAnimal = h("select", { name: "animal_id", required: true }, h("option", { value: "" }, "Elige primero el cliente"));
  const cargaAnimales = intenta(async (clienteId) => {
    const r = await api("GET", `/api/clientes/${clienteId}/animales`);
    const vivos = r.animales.filter((a) => !a.baja);
    selAnimal.replaceChildren(h("option", { value: "" }, vivos.length ? "Elige el animal" : "Sin animales: dalo de alta en su ficha"),
      ...vivos.map((a) => h("option", { value: String(a.id), selected: a.id === pre.animal_id }, `${a.nombre} · ${a.especie_texto}${a.raza ? ` · ${a.raza}` : ""}`)));
    if (vivos.length === 1) selAnimal.value = String(vivos[0].id);
  });
  if (conAnimal && pre.cliente) cargaAnimales(pre.cliente.id);
  const form = h("form", {},
    h("h2", {}, "Apuntar en la lista de espera"),
    selectorCliente(pre.cliente || null, conAnimal ? cargaAnimales : null),
    conAnimal ? h("label", {}, "Animal", selAnimal) : null,
    h("label", {}, "Servicio", h("select", { name: "servicio_id", required: true }, opciones(cat.servicios.filter((x) => !x.solo_caja).map((x) => ({ id: x.id, nombre: `${x.nombre} · ${x.duracion_min} min` })), pre.servicio_id || null, "Elige un servicio"))),
    h("div", { class: "fila" },
      h("label", {}, "Con quién", h("select", { name: "persona_id" }, opciones(cat.personas.filter((p) => p.tiene_agenda), pre.persona_id || null, "Le vale cualquiera"))),
      h("label", {}, "Cuándo le viene bien", h("select", { name: "franja" }, [["cualquiera", "A cualquier hora"], ["manana", "Por la mañana"], ["tarde", "Por la tarde"]].map(([v, t]) => h("option", { value: v }, t))))),
    h("div", { class: "fila" },
      h("div", { class: "campo" }, h("span", { class: "etiqueta-campo" }, "Desde"), campoFecha("desde", pre.desde && pre.desde > hoyISO() ? pre.desde : hoyISO(), { etiqueta: "Desde" })),
      h("div", { class: "campo" }, h("span", { class: "etiqueta-campo" }, "Hasta (opcional)"), campoFecha("hasta", "", { etiqueta: "Hasta", vacia: true }))),
    h("label", {}, "Nota", h("input", { name: "nota", maxlength: 300, placeholder: "Opcional: «mejor a primera hora», «avisar por la tarde»…" })),
    h("div", { class: "acciones" }, h("button", { type: "button", class: "secundario", onclick: cierraDialogo }, "Cancelar"), h("button", { type: "submit" }, "Apuntar")));
  form.addEventListener("submit", intenta(async (ev) => {
    ev.preventDefault();
    if (!valor(form, "cliente_id")) throw new Error("Elige el cliente.");
    if (conAnimal && !valor(form, "animal_id")) throw new Error("Elige el animal.");
    if (!valor(form, "servicio_id")) throw new Error("Elige el servicio.");
    await api("POST", "/api/espera", { cliente_id: Number(valor(form, "cliente_id")), servicio_id: Number(valor(form, "servicio_id")),
      animal_id: conAnimal ? Number(valor(form, "animal_id")) : null,
      persona_id: valor(form, "persona_id") ? Number(valor(form, "persona_id")) : null, franja: valor(form, "franja"),
      desde: valor(form, "desde"), hasta: valor(form, "hasta") || null, nota: valor(form, "nota") || null });
    cierraDialogo(); avisa("Apuntado en la lista de espera. Te lo propongo cuando se libere un hueco."); refrescaVista();
  }));
  abreDialogo(form);
}

function selectorCliente(inicial, alElegir) {
  const oculto = h("input", { type: "hidden", name: "cliente_id", value: inicial ? String(inicial.id) : "" });
  const elegido = h("p", {}, inicial ? `Cliente: ${inicial.nombre}` : "Sin cliente elegido");
  const lista = h("div", { class: "resultados" });
  const buscar = intenta(async () => {
    const r = await api("GET", "/api/clientes?q=" + encodeURIComponent(campo.value));
    lista.replaceChildren(...r.clientes.map((c) => h("button", { type: "button", onclick: () => {
      oculto.value = String(c.id); elegido.textContent = `Cliente: ${c.nombre} ${c.apellidos || ""}`; lista.replaceChildren();
      if (alElegir) alElegir(c.id);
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
    if (alElegir) alElegir(r.id);
  }) }, "Cliente nuevo");
  return h("div", {}, h("div", { class: "fila" }, h("label", {}, "Cliente", campo), nuevo), lista, elegido, oculto);
}

function opciones(lista, elegido, vacio) {
  return [vacio ? h("option", { value: "" }, vacio) : null, ...lista.map((x) => h("option", { value: String(x.id), selected: x.id === elegido }, x.nombre))];
}

// ---------- clientes ----------
async function pintaClientes() {
  const lista = h("div", { class: "lista-clientes" });
  const cuenta = h("span", { class: "tenue" });
  const iniciales = (c) => `${(c.nombre || "?")[0]}${(c.apellidos || "")[0] || ""}`.toUpperCase();
  const cuando = (iso, pasado) => {
    if (!iso) return null;
    const dias = Math.round((new Date(iso.slice(0, 10)) - new Date(hoyISO())) / 86400000);
    if (dias === 0) return `hoy a las ${iso.slice(11, 16)}`;
    if (dias === 1) return `mañana a las ${iso.slice(11, 16)}`;
    if (pasado && dias > -7) return dias === -1 ? "ayer" : `hace ${-dias} días`;
    return fecha(iso.slice(0, 10));
  };
  const buscar = intenta(async () => {
    const texto = campo.value.trim();
    const r = await api("GET", "/api/clientes?q=" + encodeURIComponent(texto));
    cuenta.textContent = texto ? plural(r.clientes.length, "resultado", "resultados") + (r.clientes.length >= 30 ? " (los 30 primeros)" : "") : "Las últimas fichas dadas de alta";
    lista.replaceChildren(...(r.clientes.length ? r.clientes.map((c) => h("button", { type: "button", class: "fila-cliente", onclick: () => abreFicha(c.id) },
      h("span", { class: "avatar", "aria-hidden": "true" }, iniciales(c)),
      h("span", { class: "quien" }, h("strong", {}, `${c.nombre} ${c.apellidos || ""}`.trim()), h("span", { class: "tenue" }, c.telefono ? tel(c.telefono) : "Sin teléfono")),
      h("span", { class: "visita" }, h("span", { class: "tenue pequeno" }, "Última visita"), h("span", {}, cuando(c.ultima_visita, true) || "—")),
      h("span", { class: "visita" }, h("span", { class: "tenue pequeno" }, tieneModulo("obras") ? "Próxima visita" : "Próxima cita"), c.proxima_cita ? h("span", { class: "proxima" }, cuando(c.proxima_cita, false)) : h("span", {}, "—"))))
      : [h("div", { class: "vacio-grande" }, h("strong", {}, `Nadie con «${texto}»`), h("span", {}, "Prueba con el teléfono o solo el apellido, o da de alta la ficha."),
        h("button", { type: "button", onclick: () => pintaFicha(null) }, "Cliente nuevo"))]));
  });
  const campo = h("input", { type: "search", placeholder: "Nombre, apellido o teléfono (sin preocuparte de tildes)", "aria-label": "Buscar cliente", oninput: buscar });
  pinta(h("div", { class: "cabecera-vista" }, h("div", {}, h("h1", {}, "Clientes"), cuenta),
      h("div", { class: "acciones-cabecera" }, h("button", { type: "button", onclick: () => pintaFicha(null) }, "Cliente nuevo"))),
    h("div", { class: "tarjeta" }, campo, lista));
  buscar();
}

async function abreFicha(id) {
  estado.fichaAbierta = id;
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
      h("div", { class: "campo", hidden: tieneModulo("ordenes") }, h("span", { class: "etiqueta-campo" }, "Fecha de nacimiento"), campoFecha("fecha_nacimiento", c.fecha_nacimiento || "", { etiqueta: "Fecha de nacimiento", vacia: true, desde: "1915", hasta: hoyISO(), clase: "mes-entero" }))),
    h("label", { class: "casilla" }, h("input", { type: "checkbox", name: "acepta_comunicaciones", checked: !!c.acepta_comunicaciones }), "Acepta recibir comunicaciones"),
    h("label", {}, tieneModulo("ordenes") ? "Avisos (se ven en la agenda: llamar antes de reparar, paga la empresa…)" : "Avisos (se ven en la agenda: alergias, cuidado con…)", h("input", { name: "avisos", value: c.avisos || "", maxlength: 500 })),
    campos.length ? h("h2", {}, "Ficha de " + estado.cat.perfil.nombre.toLowerCase()) : null,
    campos.map((cf) => campoFicha(cf, c.ficha[cf.clave])),
    h("label", {}, "Notas", h("textarea", { name: "notas", maxlength: 2000 }, c.notas || "")),
    h("details", { class: "bloque-plegable", open: !!c.fiscal_nif || null }, h("summary", {}, "Datos para factura (nombre o empresa, NIF y dirección)"),
      h("div", { class: "fila" },
        h("label", {}, "Nombre o razón social", h("input", { name: "fiscal_nombre", value: c.fiscal_nombre || "", maxlength: 120 })),
        h("label", {}, "NIF", h("input", { name: "fiscal_nif", value: c.fiscal_nif || "", maxlength: 20 }))),
      h("label", {}, "Dirección fiscal", h("input", { name: "fiscal_direccion", value: c.fiscal_direccion || "", maxlength: 200 }))),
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
    for (const k of ["apellidos", "telefono", "email", "fecha_nacimiento", "avisos", "notas", "fiscal_nombre", "fiscal_nif", "fiscal_direccion"]) datos[k] = valor(form, k) || null;
    if (d) { await api("PATCH", `/api/clientes/${c.id}`, { ...datos, huella_vista: d.huella }); avisa("Ficha guardada."); abreFicha(c.id); }
    else { const r = await api("POST", "/api/clientes", datos); avisa("Cliente creado."); abreFicha(r.id); }
  }));
  const historial = d ? lineaDeTiempo(d, c) : null;
  if (!d) return pinta(h("div", { class: "cabecera-vista" }, h("h1", {}, "Cliente nuevo")), form);
  const nombre = `${c.nombre} ${c.apellidos || ""}`.trim();
  const modulos = modulosFicha(c, d);
  const pestanas = [["datos", "Datos", form], ["historial", tieneModulo("presupuestos") ? "Citas" : "Citas y cobros", historial]];
  // Con historia clínica, recepción solo ve los consentimientos: la pestaña se llama así (la historia no la ve).
  const nombreSector = tieneModulo("historia_clinica") && !esClinico() ? "Consentimientos" : tieneModulo("cuotas") && esGestion() ? "Clases y cuota" : NOMBRE_PESTANA_SECTOR[estado.cat.centro.sector];
  if (modulos) pestanas.splice(1, 0, ["sector", nombreSector || "Ficha del sector", modulos]);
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
      h("p", { class: "tenue" }, [c.telefono ? tel(c.telefono) : null, c.email, c.fecha_nacimiento ? "nació el " + fecha(c.fecha_nacimiento) : null].filter(Boolean).join(" · ") || "Sin teléfono ni correo"),
      h("div", { class: "insignias" },
        // Alojamientos (A11, F6): las estancias van en su pestaña (con su factura); las visitas y lo cobrado en caja no dicen nada.
        tieneModulo("coches") || tieneModulo("reservas") ? null : h("span", { class: "etiqueta gris" }, `${d.citas.filter((x) => x.estado === "hecha").length} visitas`),
        tieneModulo("coches") || tieneModulo("presupuestos") || tieneModulo("reservas") ? null : h("span", { class: "etiqueta gris" }, `${euros(gastado)} en total`),
        proxima ? h("span", { class: "etiqueta" }, `Próxima cita: ${fechaCorta(proxima.inicio)}`) : null,
        d.documentos.length ? h("span", { class: "etiqueta gris" }, d.documentos.length === 1 ? "1 documento" : `${d.documentos.length} documentos`) : null,
        d.bonos.filter((b) => b.sesiones_usadas < b.sesiones_total).map((b) => h("span", { class: "etiqueta verde" }, `Bono ${b.servicio}: quedan ${b.sesiones_total - b.sesiones_usadas}`))),
      c.avisos ? h("p", { class: "alerta" }, c.avisos) : null,
      alertasFicha(c).map((a) => h("p", { class: "alerta salud" }, "⚠ " + a)),
      [...new Set(firmasPendientes(d).map((x) => x[0]))].map((p) => h("p", { class: "alerta suave" }, `✍ Falta firmar «${p}» antes de su próxima cita.`))),
    h("div", { class: "acciones-cabecera" },
      c.telefono ? h("a", { class: "boton secundario", href: enlaceWhatsApp(c.telefono, `Hola, ${c.nombre}.`), target: "_blank", rel: "noopener" }, "WhatsApp") : null,
      tieneModulo("presupuestos") ? h("button", { type: "button", class: "secundario", onclick: () => dialogoNuevoPres({ id: c.id, nombre }) }, "Nuevo presupuesto") : null,
      tieneModulo("coches") || tieneModulo("reservas") || tieneModulo("ordenes") || tieneModulo("obras") || tieneModulo("presupuestos") ? null : h("button", { type: "button", class: "secundario", onclick: () => { estado.caja = []; estado.clienteCaja = { id: c.id, nombre }; estado.datosFiscalesCaja = null; estado.pestanaCaja = "cobrar"; muestra("caja"); } }, "Cobrar"),  // taller (T16, F5): se cobra en la orden
      h("button", { type: "button", class: "secundario", onclick: () => dialogoHueco({ cliente: { id: c.id, nombre } }) }, "Buscar hueco"),
      h("button", { type: "button", onclick: () => dialogoCita({ inicio: `${hoyISO()}T10:00`, cliente: { id: c.id, nombre } }) }, "Nueva cita")));
  pinta(cabecera, barra, contenido);
  elige(pestanas.some((x) => x[0] === estado.pestanaFicha) ? estado.pestanaFicha : tieneModulo("reservas") || tieneModulo("animales") || tieneModulo("vehiculos") || tieneModulo("obras") || tieneModulo("presupuestos") || tieneModulo("coches") ? "sector" : "datos");
}

// Pestaña «Citas y cobros»: línea de tiempo (próximas arriba, luego lo pasado por meses) y, al lado, resumen,
// bonos y documentos (facturas, consentimientos y presupuestos).
function lineaDeTiempo(d, c) {
  const ya = ahoraISO();
  const nombre = `${c.nombre} ${c.apellidos || ""}`.trim();
  const ticketPorNumero = Object.fromEntries(d.tickets.map((t) => [t.numero, t]));
  const abreTicket = (t) => h("button", { type: "button", class: "enlace", onclick: intenta(async () => muestraTicket(await api("GET", `/api/tickets/${t.id}`), () => abreFicha(c.id))) }, `Ticket ${t.numero}`);
  const proximas = d.citas.filter((x) => ["pendiente", "confirmada"].includes(x.estado_visible) && x.inicio >= ya).reverse();
  const pasadas = d.citas.filter((x) => !proximas.includes(x) && x.estado !== "anulada");
  const conCita = new Set(d.citas.map((x) => x.ticket_numero).filter(Boolean));
  const eventos = [
    ...pasadas.map((x) => ({ fecha: x.inicio, cita: x })),
    ...d.tickets.filter((t) => !conCita.has(t.numero)).map((t) => ({ fecha: t.fecha, venta: t })),
  ].sort((a, b) => (a.fecha < b.fecha ? 1 : -1));
  const cuando = (iso) => `${new Date(iso.slice(0, 10) + "T12:00").toLocaleDateString("es-ES", { weekday: "short" }).replace(".", "")} ${fecha(iso)}`;
  const itemCita = (x) => {
    const t = x.ticket_numero ? ticketPorNumero[x.ticket_numero] : null;
    return h("li", { class: `evento e-${x.estado_visible}`, style: colorPersona(x.persona_id) },
      h("span", { class: "marca-evento", "aria-hidden": "true" }),
      h("div", { class: "cuerpo-evento" },
        h("div", { class: "linea-1" }, h("strong", {}, x.servicio), pastillaEstado(x)),
        h("div", { class: "tenue" }, `${cuando(x.inicio)} · ${x.persona}${x.sala ? " · " + x.sala : ""}`),
        x.notas ? h("div", { class: "nota-evento" }, x.notas) : null),
      h("div", { class: "importe-evento" }, t ? h("strong", {}, euros(t.total_cent)) : x.estado === "no_vino" ? null : h("span", { class: "tenue" }, euros(x.precio_cent)), t ? abreTicket(t) : null));
  };
  const itemVenta = (t) => h("li", { class: "evento e-venta" },
    h("span", { class: "marca-evento", "aria-hidden": "true" }),
    h("div", { class: "cuerpo-evento" },
      h("div", { class: "linea-1" }, h("strong", {}, t.concepto || "Venta"), h("span", { class: "pastilla ok" }, "Venta")),
      h("div", { class: "tenue" }, `${cuando(t.fecha)} · ${(t.formas || "").split(",").map((f) => NOMBRE_FORMA[f] || f).join(" y ")}`)),
    h("div", { class: "importe-evento" }, h("strong", {}, euros(t.total_cent)), abreTicket(t)));
  const meses = [];
  for (const e of eventos) {
    const mes = new Date(e.fecha.slice(0, 10) + "T12:00").toLocaleDateString("es-ES", { month: "long", year: "numeric" });
    if (!meses.length || meses[meses.length - 1][0] !== mes) meses.push([mes, []]);
    meses[meses.length - 1][1].push(e.cita ? itemCita(e.cita) : itemVenta(e.venta));
  }
  const linea = h("section", { class: "tarjeta" },
    h("div", { class: "titulo-bloque" }, h("h2", {}, "Historial"), h("button", { type: "button", class: "enlace", onclick: () => dialogoCita({ inicio: `${hoyISO()}T10:00`, cliente: { id: c.id, nombre } }) }, "Dar otra cita")),
    proximas.length ? [h("h3", { class: "mes" }, "Próximas citas"), h("ol", { class: "linea-tiempo" }, proximas.map(itemCita))] : null,
    meses.map(([mes, items]) => [h("h3", { class: "mes" }, mes), h("ol", { class: "linea-tiempo" }, items)]),
    !proximas.length && !meses.length ? h("div", { class: "vacio-grande" }, h("strong", {}, "Todavía no ha venido"), h("span", {}, "Cuando tenga citas o compras, aparecerán aquí por orden."), h("button", { type: "button", onclick: () => dialogoCita({ inicio: `${hoyISO()}T10:00`, cliente: { id: c.id, nombre } }) }, "Dar la primera cita")) : null);

  const hechas = d.citas.filter((x) => x.estado === "hecha");
  const gastado = d.tickets.reduce((s2, t) => s2 + t.total_cent, 0);
  const noVino = d.citas.filter((x) => x.estado === "no_vino").length;
  const dato = (etiqueta, texto) => h("div", {}, h("dt", {}, etiqueta), h("dd", {}, texto));
  const resumen = h("section", { class: "tarjeta" }, h("h2", {}, "Resumen"),
    h("dl", { class: "datos-cita" },
      dato("Visitas", String(hechas.length)),
      tieneModulo("presupuestos") ? null : dato("Gastado", euros(gastado)),
      tieneModulo("presupuestos") ? null : dato("Gasto medio", d.tickets.length ? euros(Math.round(gastado / d.tickets.length)) : "—"),
      dato("Última visita", hechas.length ? fecha(hechas[0].inicio.slice(0, 10)) : "—"),
      dato("No vino", noVino ? (noVino === 1 ? "1 vez" : `${noVino} veces`) : "Nunca")));
  const activos = d.bonos.filter((b) => b.sesiones_usadas < b.sesiones_total);
  const bonos = d.bonos.length ? h("section", { class: "tarjeta" }, h("h2", {}, "Bonos"),
    d.bonos.map((b) => h("div", { class: `bono${b.sesiones_usadas >= b.sesiones_total ? " gastado" : ""}` },
      h("div", { class: "linea-1" }, h("strong", {}, b.servicio), h("span", { class: "tenue" }, `${b.sesiones_total - b.sesiones_usadas} de ${b.sesiones_total}`)),
      h("div", { class: "barra-bono", role: "progressbar", "aria-valuemin": "0", "aria-valuemax": String(b.sesiones_total), "aria-valuenow": String(b.sesiones_usadas), "aria-label": `Sesiones usadas del bono ${b.servicio}` },
        h("span", { style: `width:${(b.sesiones_usadas / b.sesiones_total) * 100}%` })),
      b.caduca ? h("div", { class: "tenue pequeno" }, `Caduca el ${fecha(b.caduca)}`) : null)),
    activos.length ? null : h("p", { class: "tenue" }, "No le quedan sesiones.")) : null;
  const ICONO_DOC = { factura: "€", consentimiento: "✍", presupuesto: "▤" };
  const abreDoc = (x) => intenta(async () => {
    if (x.tipo === "factura") return muestraFactura(await api("GET", `/api/facturas/${x.id}`));
    if (x.tipo === "consentimiento") return verConsentimiento(await api("GET", `/api/consentimientos/${x.id}`), () => abreFicha(c.id));
    if (x.tipo === "presupuesto" && tieneModulo("plan_tratamiento")) return verPresupuesto(await api("GET", `/api/planes/${x.id}/documento`), () => abreFicha(c.id));
    estado.pestanaFicha = "sector"; abreFicha(c.id);
  });
  const documentos = tieneModulo("presupuestos") && !d.documentos.length ? null : h("section", { class: "tarjeta" }, h("h2", {}, "Documentos"),
    d.documentos.length ? h("ul", { class: "documentos" }, d.documentos.map((x) => h("li", {},
      h("button", { type: "button", class: "documento-fila", onclick: abreDoc(x) },
        h("span", { class: `icono-doc d-${x.tipo}`, "aria-hidden": "true" }, ICONO_DOC[x.tipo] || "·"),
        h("span", { class: "texto-doc" }, h("strong", {}, x.titulo), h("span", { class: "tenue" }, [x.detalle, x.fecha ? fecha(x.fecha.slice(0, 10)) : null].filter(Boolean).join(" · "))),
        x.importe_cent !== null && x.importe_cent !== undefined ? h("span", { class: "num" }, euros(x.importe_cent)) : null))))
      : h("p", { class: "tenue" }, "Aquí aparecerán sus facturas, consentimientos firmados y presupuestos."));
  // Historial del programa anterior (importado, D5): solo consulta; no cuenta en «Gastado» ni en la caja.
  const vi = d.ventas_importadas || [];
  const anterior = vi.length ? h("section", { class: "tarjeta" }, h("h2", {}, "Programa anterior"),
    h("dl", { class: "datos-cita" },
      dato("Compras", String(vi.length)), dato("Total", euros(vi.reduce((s2, x) => s2 + x.importe_cent, 0))),
      dato("Última", fecha(vi[0].fecha)), dato("Primera", fecha(vi[vi.length - 1].fecha))),
    h("details", { class: "versiones" }, h("summary", {}, "Ver lo que compró"),
      h("ul", { class: "lista-anterior" }, vi.map((x) => h("li", {}, h("span", {}, h("strong", {}, x.concepto), h("span", { class: "tenue pequeno" }, [fecha(x.fecha), x.profesional, x.documento].filter(Boolean).join(" · "))), h("span", { class: "num" }, euros(x.importe_cent)))))),
    h("p", { class: "tenue pequeno" }, "Importado del programa que usabais antes. No cuenta en la caja ni en los informes.")) : null;
  return h("div", { class: "ficha-historial" }, linea, h("aside", {}, resumen, bonos, anterior, documentos));
}

const TIPO_FACTURA = { simplificada: "Factura simplificada", completa: "Factura", rectificativa: "Factura rectificativa" };
const TIPO_FACTURA_CORTO = { simplificada: "Simplificada", completa: "Completa", rectificativa: "Rectificativa" };

// Factura como documento para el cliente: página imprimible («Imprimir o guardar como PDF»).
function muestraFactura(f, alCambiar) {
  const t = f.taller;  // T11: factura de una orden del taller (RD 1457/1986, arts. 9.1, 9.5, 15.1 y 16.6)
  const lineas = h("table", { class: "lineas-factura" },
    h("thead", {}, h("tr", {}, h("th", {}, "Concepto"), h("th", { class: "num" }, "Cant."), h("th", { class: "num" }, "Precio"), h("th", { class: "num" }, "Importe"))),
    h("tbody", {}, f.lineas.map((l) => h("tr", {},
      h("td", {}, l.descripcion, l.exento_iva ? h("span", { class: "tenue" }, " · exento") : null),
      h("td", { class: "num" }, String(l.cantidad)), h("td", { class: "num" }, euros(l.precio_unit_cent)), h("td", { class: "num" }, euros(l.total_cent))))));
  const totales = h("dl", { class: "totales-factura" },
    f.base_cent && !f.rebu ? [h("dt", {}, "Base imponible"), h("dd", {}, euros(f.base_cent))] : null,  // K3: en REBU no se desglosa
    f.cuota_cent ? (f.tipos_iva || [{ tipo_bp: f.tipo_iva_bp, cuota_cent: f.cuota_cent }]).map((x) => [h("dt", {}, `IVA ${(x.tipo_bp / 100).toLocaleString("es-ES")} %`), h("dd", {}, euros(x.cuota_cent))]) : null,
    f.exento_cent ? [h("dt", {}, "Exento de IVA"), h("dd", {}, euros(f.exento_cent))] : null,
    h("dt", { class: "total" }, "Total"), h("dd", { class: "total" }, euros(f.total_cent)));
  const acciones = [h("button", { type: "button", class: "secundario", onclick: () => window.print() }, "Imprimir o guardar como PDF")];
  const o = f.obra;  // R3: factura de una certificación de obra (precios sin IVA; se anula desde la obra)
  if (o) {
    acciones.unshift(h("button", { type: "button", class: "secundario", onclick: intenta(async () => verCertificacion(await api("GET", `/api/certificaciones-obra/${o.certificacion_id}`), alCambiar)) }, "Ver la certificación"));
  } else if (esGestion() && f.tipo !== "rectificativa" && !f.rectificada_por) {
    acciones.unshift(h("button", { type: "button", class: "secundario", onclick: () => dialogoRectificar(f, alCambiar) }, "Rectificar"));
  }
  acciones.push(h("button", { type: "button", onclick: cierraDialogo }, "Cerrar"));
  abreDialogo(h("article", { class: "documento-factura" },
    h("div", { class: "cabecera-doc" },
      h("div", { class: "emisor" }, h("strong", {}, f.emisor_nombre), h("span", {}, "NIF " + f.emisor_nif), f.emisor_direccion ? h("span", {}, f.emisor_direccion) : null),
      h("div", { class: "titulo-factura" }, h("span", { class: "tenue" }, TIPO_FACTURA[f.tipo] || "Factura"), h("strong", {}, f.codigo), h("span", {}, "Fecha " + fecha(f.fecha.slice(0, 10))))),
    f.destinatario_nombre ? h("section", { class: "destinatario" }, h("span", { class: "tenue" }, "Cliente"), h("strong", {}, f.destinatario_nombre),
      f.destinatario_nif ? h("span", {}, "NIF " + f.destinatario_nif) : null, f.destinatario_direccion ? h("span", {}, f.destinatario_direccion) : null) : null,
    f.motivo ? h("p", { class: "motivo-factura" }, f.motivo) : null,
    o ? h("p", { class: "orden-factura" }, `Obra ${o.obra} · ${o.obra_nombre} · certificación n.º ${o.certificacion}, del ${fecha(o.periodo_desde)} al ${fecha(o.periodo_hasta)}`) : null,
    t ? h("p", { class: "orden-factura" }, `Orden de reparación ${t.orden} · ${t.vehiculo} · matrícula ${t.matricula || "sin matrícula"}${t.km_entrada !== null ? ` · ${km(t.km_entrada)} a la entrada` : ""}`) : null,
    lineas, totales,
    t && !t.es_rectificativa ? facturaTaller(t) : null,
    f.texto_exencion ? h("p", { class: "nota-factura" }, f.texto_exencion) : null,
    f.inversion_sp ? h("p", { class: "nota-factura" }, h("strong", {}, "Operación con inversión del sujeto pasivo."), " Sin cuota de IVA: la declara el destinatario (Ley 37/1992, art. 84.Uno.2.º f; RD 1619/2012, art. 6.1.m).") : null,
    f.rectificada_por ? h("p", { class: "alerta no-imprimir" }, `Rectificada por la factura ${f.rectificada_por}.`) : null,
    o ? h("p", { class: "nota-factura" }, "Importes de las partidas sin IVA. El detalle con el precio por unidad está en la certificación.")
      : f.rebu ? h("p", { class: "nota-factura" }, h("strong", {}, `${mayus(f.coche.mencion)}.`), " El IVA está dentro del precio y no se desglosa ni se deduce (Ley 37/1992, art. 138; RD 1619/2012, art. 6.1.o).")
      : f.coche ? null
      : f.base_cent || f.cuota_cent ? h("p", { class: "nota-factura" }, "Precios con IVA incluido.") : null),
  h("div", { class: "acciones no-imprimir" }, acciones));
}

// Lo que el RD 1457/1986 pide además en la factura del taller: subtotales (15.1), piezas sustituidas (9.5), piezas que no
// son nuevas (9.1), averías ocultas no aceptadas (16.6) y la firma y el sello del taller (15.1).
function facturaTaller(t) {
  return h("section", { class: "taller-factura" },
    t.siniestro && t.siniestro.length ? h("p", { class: "nota-factura" }, h("strong", {}, "Detalle de la reparación (RD 1457/1986, art. 15.1):")) : null,
    h("ul", { class: "subtotales-factura" }, t.subtotales.map((g) => h("li", {}, h("strong", {}, g.titulo), g.horas_decimas ? ` (${String(g.horas_decimas / 10).replace(".", ",")} h)` : "", `: ${euros(g.total_cent)}`))),
    (t.siniestro || []).map((x) => h("p", { class: "nota-factura" }, x)),
    t.conformidad ? h("p", { class: "nota-factura" }, t.conformidad) : null,
    h("p", { class: "nota-factura" }, t.piezas_sustituidas),
    t.procedencias.map((x) => h("p", { class: "nota-factura" }, `Pieza que no es nueva: ${x}`)),
    t.ocultas_no_aceptadas.map((x) => h("p", { class: "nota-factura nota-fuerte" }, x)),
    h("div", { class: "firmas-factura" },
      h("div", { class: "bloque-firma" }, h("img", { class: "firma", src: t.firma_taller, alt: "Firma del taller" }), h("div", { class: "pie-firma" }, h("span", {}, `Firma del taller: ${t.firmada_por}`))),
      h("div", { class: "bloque-firma sello" }, h("div", { class: "hueco-sello" }), h("div", { class: "pie-firma" }, h("span", {}, "Sello del taller")))),
    h("p", { class: `huella no-imprimir ${t.integra ? "integra" : "rota"}` }, t.integra ? "✓ Comprobado: el texto y la firma de la factura son los mismos que al emitirla." : "⚠ Las huellas no cuadran: el documento o la firma han cambiado después de emitirla."));
}

function dialogoRectificar(f, alCambiar) {
  const form = h("form", {},
    h("h2", {}, `Rectificar la factura ${f.codigo}`),
    h("p", { class: "tenue" }, `Se emite una rectificativa de ${euros(-f.total_cent)} con las mismas líneas en negativo. La factura original no se borra. Después puedes hacer otra factura del mismo ticket.`),
    h("label", {}, "Motivo", h("textarea", { name: "motivo", required: true, minlength: 5, maxlength: 300, rows: 2, placeholder: "Por ejemplo: la clienta pide la factura a nombre de su empresa" })),
    h("div", { class: "acciones" },
      h("button", { type: "button", class: "secundario", onclick: () => muestraFactura(f, alCambiar) }, "Volver"),
      h("button", { type: "submit" }, "Emitir rectificativa")));
  form.addEventListener("submit", intenta(async (ev) => {
    ev.preventDefault();
    const r = await api("POST", `/api/facturas/${f.id}/rectificar`, { motivo: valor(form, "motivo") });
    avisa(`Rectificativa ${r.codigo} emitida.`);
    muestraFactura(r, alCambiar);
    if (alCambiar) alCambiar();
  }));
  abreDialogo(form);
}

// ---------- caja ----------
function lineaDeCatalogo(tipo, id) {
  const cat = estado.cat;
  if (tipo === "producto") { const p = porId(cat.productos, id); return { tipo, ref_id: id, cantidad: 1, descripcion: p.nombre, precio_cent: p.precio_cent }; }
  const s = porId(cat.servicios, id);
  return { tipo: "servicio", ref_id: id, cantidad: 1, descripcion: s.nombre, precio_cent: s.precio_cent };
}

async function pintaCaja() {
  const pestanas = [["cobrar", "Cobrar"], ["tickets", "Tickets y cierre"]];
  if (esGestion()) pestanas.push(["facturas", "Facturas"]);
  if (esGestion() && tieneModulo("cuotas")) pestanas.push(["cuotas", "Cuotas"]);  // fit (F2)
  if (!pestanas.some((p) => p[0] === estado.pestanaCaja)) estado.pestanaCaja = "cobrar";
  const resumen = await api("GET", "/api/caja?dia=" + hoyISO());
  const barra = h("div", { class: "pestanas", role: "tablist" }, pestanas.map(([clave, titulo]) =>
    h("button", { type: "button", role: "tab", class: estado.pestanaCaja === clave ? "activa" : null, "aria-selected": String(estado.pestanaCaja === clave), onclick: () => { estado.pestanaCaja = clave; pintaCaja(); } }, titulo)));
  const cabecera = h("div", { class: "cabecera-vista" }, h("div", {}, h("h1", {}, "Caja"), h("p", { class: "tenue" }, fechaLarga(hoyISO()))),
    h("div", { class: "cifras-cabecera" },
      h("div", {}, h("span", { class: "tenue" }, "Cobrado hoy"), h("strong", {}, euros(resumen.cobrado_cent ?? resumen.total_cent))),  // T16 (F1): tickets, recibos y facturas del taller
      h("div", {}, h("span", { class: "tenue" }, "Tickets"), h("strong", {}, String(resumen.tickets))),
      h("div", {}, h("span", { class: "tenue" }, "Caja"), h("strong", { class: resumen.cerrada ? "texto-ok" : null }, resumen.cerrada ? "Cerrada" : "Abierta"))));
  const cuerpo = estado.pestanaCaja === "tickets" ? await vistaTicketsCierre()
    : estado.pestanaCaja === "facturas" ? await vistaFacturas()
    : estado.pestanaCaja === "cuotas" ? await vistaCuotas() : await vistaCobrar(resumen);
  pinta(cabecera, barra, cuerpo);
}

async function vistaCobrar(resumen) {
  const cat = estado.cat;
  const datosCliente = estado.clienteCaja && estado.clienteCaja.id ? await api("GET", `/api/clientes/${estado.clienteCaja.id}`) : null;
  const bonosCliente = datosCliente ? datosCliente.bonos.filter((b) => b.sesiones_usadas < b.sesiones_total && (!b.caduca || b.caduca >= hoyISO())) : [];
  const fiscal = datosCliente ? datosCliente.cliente : null;
  const total = () => estado.caja.reduce((s, l) => s + (l.bono_id ? 0 : l.precio_cent * l.cantidad), 0);
  const totalEl = h("div", { class: "total-ticket" });
  const lineasEl = h("div", { class: "lineas-ticket" });
  const pagosEl = h("div", { class: "pagos" });
  const bonosEl = h("div", { class: "bonos-caja" });
  const documentoEl = h("div", { class: "documento-caja" });
  let pagos = [{ forma: "tarjeta", importe_cent: 0 }];
  let pagosTocados = false;
  if (!esGestion() || !["ticket", "simplificada", "completa"].includes(estado.docCaja)) estado.docCaja = "ticket";

  const pintaPagos = () => {
    const t = total();
    if (t >= LIMITE_EFECTIVO) for (const p of pagos) if (p.forma === "efectivo") p.forma = "tarjeta";
    if (!pagosTocados) pagos = [{ forma: pagos[0].forma, importe_cent: t }];
    const suma = pagos.reduce((s, p) => s + (p.importe_cent || 0), 0);
    pagosEl.replaceChildren(...limpia([
      ...(t > 0 ? pagos.map((p, i) => h("div", { class: "fila-pago" },
        pagos.length > 1
          ? h("select", { class: "forma", "aria-label": "Forma de pago", onchange: (ev) => { p.forma = ev.target.value; } }, cat.formas_pago.map((f) => h("option", { value: f, selected: p.forma === f, disabled: f === "efectivo" && t >= LIMITE_EFECTIVO }, NOMBRE_FORMA[f] || f)))
          : h("div", { class: "chips", role: "group", "aria-label": "Forma de pago" }, cat.formas_pago.map((f) => h("button", { type: "button", class: `chip${p.forma === f ? " activa" : ""}`, "aria-pressed": String(p.forma === f), disabled: f === "efectivo" && t >= LIMITE_EFECTIVO, onclick: () => { p.forma = f; pintaPagos(); } }, NOMBRE_FORMA[f] || f))),
        pagos.length > 1 ? h("input", { class: "importe", inputmode: "decimal", value: ((p.importe_cent || 0) / 100).toFixed(2).replace(".", ","), "aria-label": "Importe", onchange: (ev) => { const c = aCent(ev.target.value); p.importe_cent = c >= 0 ? c : 0; pagosTocados = true; pintaPagos(); } }) : null,
        pagos.length > 1 ? h("button", { type: "button", class: "icono", "aria-label": "Quitar esta forma de pago", onclick: () => { pagos.splice(i, 1); if (pagos.length === 1) pagosTocados = false; pintaPagos(); } }, "×") : null)) : []),
      t >= LIMITE_EFECTIVO ? h("p", { class: "tenue pequeno" }, "De 1.000 € o más no se cobra nada en efectivo (Ley 7/2012, art. 7.Uno).") : null,
      t > 0 ? h("div", { class: "pie-pagos" },
        pagos.length < 3 ? h("button", { type: "button", class: "enlace", onclick: () => { pagosTocados = true; if (pagos.length === 1) pagos[0].importe_cent = Math.ceil(t / 2); const resto = Math.max(t - pagos.reduce((x, p) => x + (p.importe_cent || 0), 0), 0); pagos.push({ forma: cat.formas_pago.find((f) => !pagos.some((p) => p.forma === f) && (f !== "efectivo" || t < LIMITE_EFECTIVO)) || "tarjeta", importe_cent: resto }); pintaPagos(); } }, "+ Repartir entre varias formas de pago") : null,
        pagos.length > 1 ? h("span", { class: suma === t ? "cuadra" : "no-cuadra" }, suma === t ? "Cuadra" : suma < t ? `Faltan ${euros(t - suma)}` : `Sobran ${euros(suma - t)}`) : null)
        : estado.caja.length ? h("p", { class: "tenue pequeno" }, estado.caja.some((l) => l.bono_id) ? "Todo va con bono: no hay que cobrar dinero." : "Importe de 0,00 €: no hay que cobrar dinero.") : null]));
    cobrar.textContent = estado.docCaja === "ticket" ? (t > 0 ? `Cobrar ${euros(t)}` : "Cobrar") : (t > 0 ? `Cobrar ${euros(t)} y facturar` : "Cobrar y facturar");
  };

  // Sesiones que este ticket ya gasta de cada bono, para no pasar de las que quedan.
  const usadasEnTicket = (b) => estado.caja.filter((l) => l.bono_id === b.id).length;
  const pintaBonos = () => {
    bonosEl.replaceChildren(...(bonosCliente.length ? [h("h3", {}, "Bonos de " + estado.clienteCaja.nombre.split(" ")[0]),
      ...bonosCliente.map((b) => {
        const quedan = b.sesiones_total - b.sesiones_usadas - usadasEnTicket(b);
        return h("div", { class: "bono" },
          h("div", { class: "linea-1" }, h("strong", {}, b.servicio), h("span", { class: "tenue" }, `Quedan ${quedan} de ${b.sesiones_total}`)),
          h("div", { class: "barra-bono", role: "progressbar", "aria-label": `Sesiones usadas del bono ${b.servicio}`, "aria-valuemin": "0", "aria-valuemax": String(b.sesiones_total), "aria-valuenow": String(b.sesiones_total - quedan) },
            h("span", { style: `width:${((b.sesiones_total - quedan) / b.sesiones_total) * 100}%` })),
          h("button", { type: "button", class: "secundario pequeno", disabled: quedan <= 0, onclick: () => gastarSesion(b) }, quedan > 0 ? "Gastar una sesión" : "Sin sesiones en este ticket"));
      })] : []));
  };
  const gastarSesion = (b) => {
    const libre = estado.caja.find((l) => l.tipo === "servicio" && bonoSirve(b, l.ref_id) && !l.bono_id);
    if (libre) libre.bono_id = b.id;
    else estado.caja.push({ tipo: "servicio", ref_id: b.servicio_id, cantidad: 1, bono_id: b.id, descripcion: `${b.servicio} · sesión de bono`, precio_cent: 0 });
    avisa(`Sesión del bono «${b.servicio}» añadida al ticket.`);
    refresca();
  };

  const pintaDocumento = () => {
    if (!esGestion()) return documentoEl.replaceChildren();
    const opcionesDoc = [["ticket", "Ticket"], ["simplificada", "Factura"], ["completa", "Factura con datos"]];
    const seg = h("div", { class: "segmentado", role: "group", "aria-label": "Documento que se entrega" }, opcionesDoc.map(([k, t]) =>
      h("button", { type: "button", class: estado.docCaja === k ? "activa" : null, "aria-pressed": String(estado.docCaja === k), onclick: () => { estado.docCaja = k; pintaDocumento(); pintaPagos(); } }, t)));
    const ayuda = { ticket: "Justificante interno de caja.", simplificada: "Factura simplificada, sin datos del cliente.", completa: "Factura con nombre, NIF y dirección del cliente." }[estado.docCaja];
    let campos = null;
    if (estado.docCaja === "completa") {
      const d = estado.datosFiscalesCaja || { nombre: fiscal ? fiscal.fiscal_nombre || `${fiscal.nombre} ${fiscal.apellidos || ""}`.trim() : "", nif: fiscal ? fiscal.fiscal_nif || "" : "", direccion: fiscal ? fiscal.fiscal_direccion || "" : "", guardar: !!fiscal && !fiscal.fiscal_nif };
      estado.datosFiscalesCaja = d;
      const campo = (clave, etiqueta, extra) => h("label", {}, etiqueta, h("input", { value: d[clave], maxlength: clave === "nif" ? 20 : clave === "nombre" ? 120 : 200, oninput: (ev) => { d[clave] = ev.target.value; }, ...extra }));
      campos = h("div", { class: "datos-fiscales" },
        campo("nombre", "Nombre o razón social", { autocomplete: "off" }),
        campo("nif", "NIF", { autocomplete: "off", style: "text-transform:uppercase" }),
        campo("direccion", "Dirección", { autocomplete: "off" }),
        fiscal ? h("label", { class: "casilla" }, h("input", { type: "checkbox", checked: d.guardar, onchange: (ev) => { d.guardar = ev.target.checked; } }), "Guardar estos datos en su ficha") : null,
        fiscal && fiscal.fiscal_nif ? h("p", { class: "tenue pequeno" }, "Datos de su ficha.") : null);
    }
    // `replaceChildren(null)` escribe «null» en pantalla: lo que puede faltar pasa por `limpia`.
    documentoEl.replaceChildren(...limpia([h("div", { class: "fila-documento" }, h("span", { class: "tenue" }, "Entregar"), seg), h("p", { class: "tenue pequeno" }, ayuda), campos]));
  };

  const refresca = () => {
    lineasEl.replaceChildren(...(estado.caja.length ? estado.caja.map((l, i) => h("div", { class: "linea-ticket" },
      h("div", { class: "concepto" }, h("strong", {}, l.descripcion),
        l.bono_id ? h("span", { class: "etiqueta verde" }, "Con bono") : null,
        l.bono_id && !l.descripcion.endsWith("sesión de bono") ? h("button", { type: "button", class: "enlace", onclick: () => { l.bono_id = null; refresca(); } }, "Pagar sin bono") : null,
        l.tipo === "servicio" && !l.bono_id && bonosCliente.some((b) => bonoSirve(b, l.ref_id) && b.sesiones_total - b.sesiones_usadas - usadasEnTicket(b) > 0)
          ? h("button", { type: "button", class: "enlace", onclick: () => { const b = bonosCliente.find((x) => bonoSirve(x, l.ref_id) && x.sesiones_total - x.sesiones_usadas - usadasEnTicket(x) > 0); l.bono_id = b.id; refresca(); } }, "Pagar con su bono") : null),
      l.tipo === "producto" ? h("div", { class: "cantidad" },
        h("button", { type: "button", class: "icono", "aria-label": "Uno menos", onclick: () => { l.cantidad = Math.max(1, l.cantidad - 1); refresca(); } }, "−"),
        h("span", {}, String(l.cantidad)),
        h("button", { type: "button", class: "icono", "aria-label": "Uno más", onclick: () => { l.cantidad += 1; refresca(); } }, "+")) : h("div", {}),
      l.bono_id ? h("div", { class: "precio" }, euros(0)) : h("input", { class: "precio", inputmode: "decimal", value: (l.precio_cent / 100).toFixed(2).replace(".", ","), "aria-label": "Precio", onchange: (ev) => { const c = aCent(ev.target.value); if (c >= 0) l.precio_cent = c; else avisa("Precio no válido: escribe por ejemplo 25,50.", true); refresca(); } }),
      h("button", { type: "button", class: "icono quitar", "aria-label": `Quitar ${l.descripcion || "esta línea"}`, onclick: () => {
        const [quitada] = estado.caja.splice(i, 1); refresca();
        avisa(`Quitado del ticket: ${quitada.descripcion || "una línea"}.`, false, { texto: "Deshacer", fn: () => { estado.caja.splice(Math.min(i, estado.caja.length), 0, quitada); refresca(); } });
      } }, "×")))
      : [h("div", { class: "vacio-ticket" }, h("strong", {}, "Ticket vacío"), h("span", {}, tieneModulo("coches") || tieneModulo("reservas") || tieneModulo("ordenes") || tieneModulo("obras") ? "Toca un producto para añadirlo." : "Toca un servicio o un producto para añadirlo."))]));
    totalEl.replaceChildren(h("span", {}, "Total"), h("strong", {}, euros(total())));
    quienEl.hidden = !(tieneModulo("comisiones") && estado.caja.some(sinQuien));
    pintaBonos();
    pintaPagos();
  };
  const anade = (l) => { estado.caja.push(l); refresca(); };
  // Un servicio suelto o un bono no sabe quién lo hizo (una cita, sí): sin decirlo, nadie cobra su comisión.
  const sinQuien = (l) => l.tipo !== "producto" && !l.cita_id && !l.plan_linea_id;
  const equipo = cat.personas.filter((p) => p.tiene_agenda);
  const quien = h("select", {}, opciones(equipo, equipo.some((p) => p.id === estado.yo.id) ? estado.yo.id : null, "Sin decir (nadie cobra comisión)"));
  const quienEl = h("label", { class: "quien-lo-hizo" }, "Quién lo ha hecho o vendido", quien);

  const fichas = (titulo, lista, crear) => h("section", { class: "bloque-caja" }, h("h3", {}, titulo),
    h("div", { class: "rejilla-fichas" }, lista.map((x) => h("button", { type: "button", class: `ficha-venta${x.agotado ? " agotado" : ""}`, disabled: !!x.agotado, onclick: () => anade(crear(x)) },
      h("span", { class: "nombre" }, x.nombre), h("span", { class: "detalle" }, x.detalle), h("span", { class: "precio" }, euros(x.precio_cent))))));
  const servicios = fichas("Servicios", cat.servicios.map((x) => ({ ...x, detalle: `${x.duracion_min} min` })), (x) => lineaDeCatalogo("servicio", x.id));
  const productos = cat.productos.length ? fichas("Productos", cat.productos.map((x) => ({ ...x, detalle: x.stock > 0 ? `Quedan ${x.stock}` : "Agotado", agotado: x.stock <= 0 })), (x) => lineaDeCatalogo("producto", x.id)) : null;

  const bonoForm = h("form", { class: "fila" },
    h("label", {}, "Servicio", h("select", { name: "servicio", onchange: () => sugierePrecio() }, opciones(cat.servicios, null, "Elige"))),
    h("label", {}, "Sesiones", h("input", { name: "sesiones", type: "number", min: 1, max: 100, value: 5, oninput: () => sugierePrecio() })),
    h("label", {}, "Precio del bono (€)", h("input", { name: "precio", inputmode: "decimal" })),
    h("button", { type: "submit", class: "secundario" }, "Añadir bono"));
  const sugierePrecio = () => {
    const sv = porId(cat.servicios, Number(valor(bonoForm, "servicio")));
    const n = Number(valor(bonoForm, "sesiones")) || 0;
    if (sv && n > 0) bonoForm.elements.precio.placeholder = `Sin descuento: ${euros(sv.precio_cent * n)}`;
  };
  bonoForm.addEventListener("submit", intenta(async (ev) => {
    ev.preventDefault();
    if (!estado.clienteCaja) throw new Error("Un bono se vende a un cliente: búscalo arriba.");
    const sv = porId(cat.servicios, Number(valor(bonoForm, "servicio")));
    const precio = aCent(valor(bonoForm, "precio"));
    if (!sv || !(precio >= 0)) throw new Error("Elige el servicio y pon el precio del bono.");
    const sesiones = Number(valor(bonoForm, "sesiones"));
    if (!(sesiones >= 1 && sesiones <= 100)) throw new Error("Un bono tiene de 1 a 100 sesiones.");
    anade({ tipo: "bono", ref_id: sv.id, cantidad: 1, sesiones, descripcion: `Bono de ${sesiones} sesiones · ${sv.nombre}`, precio_cent: precio });
  }));

  // Cliente del ticket: buscador en línea
  const resultados = h("div", { class: "resultados" });
  const buscaCliente = h("input", { placeholder: "Buscar cliente por nombre o teléfono", "aria-label": "Cliente del ticket", oninput: intenta(async () => {
    const q = buscaCliente.value.trim();
    if (!q) return resultados.replaceChildren();
    const r = await api("GET", "/api/clientes?q=" + encodeURIComponent(q));
    resultados.replaceChildren(...(r.clientes.length ? r.clientes.slice(0, 6).map((c) => h("button", { type: "button", onclick: () => { estado.clienteCaja = { id: c.id, nombre: `${c.nombre} ${c.apellidos || ""}`.trim() }; estado.datosFiscalesCaja = null; pintaCaja(); } }, `${c.nombre} ${c.apellidos || ""}`, c.telefono ? h("span", { class: "tenue" }, " · " + c.telefono) : null))
      : [h("p", { class: "tenue pequeno sin" }, "Ningún cliente con ese nombre o teléfono.")]));
  }) });
  const cabCliente = estado.clienteCaja
    ? h("div", { class: "cliente-ticket" }, h("div", {}, h("span", { class: "tenue" }, "Cliente"), h("strong", {}, estado.clienteCaja.nombre)),
      h("button", { type: "button", class: "enlace", onclick: () => { estado.clienteCaja = null; estado.datosFiscalesCaja = null; estado.caja = estado.caja.filter((l) => !l.cita_id && l.tipo !== "bono" && !l.bono_id); if (estado.docCaja === "completa") estado.docCaja = "ticket"; pintaCaja(); } }, "Cambiar"))
    : h("div", {}, buscaCliente, resultados, h("p", { class: "tenue pequeno" }, "Sin cliente: venta de mostrador."));

  const cobrar = h("button", { type: "button", class: "grande", disabled: resumen.cerrada, onclick: intenta(async () => {
    if (!estado.caja.length) throw new Error("Añade algo al ticket.");
    const t = total();
    const lineas = estado.caja.map((l) => ({ tipo: l.tipo, ref_id: l.ref_id, cantidad: l.cantidad, precio_unit_cent: l.bono_id ? null : l.precio_cent,
      cita_id: l.cita_id || null, bono_id: l.bono_id || null, sesiones: l.sesiones || null, plan_linea_id: l.plan_linea_id || null,
      persona_id: sinQuien(l) && !quienEl.hidden ? Number(quien.value) || null : null }));
    const lista = t > 0 ? pagos.filter((p) => p.importe_cent > 0) : [];
    const suma = lista.reduce((s, p) => s + p.importe_cent, 0);
    if (t > 0 && suma !== t) throw new Error(`Los pagos suman ${euros(suma)} y el total es ${euros(t)}.`);
    const cuerpo = { cliente_id: estado.clienteCaja ? estado.clienteCaja.id : null, lineas, pagos: lista };
    if (estado.docCaja === "simplificada") cuerpo.factura = { tipo: "simplificada" };
    if (estado.docCaja === "completa") {
      const d = estado.datosFiscalesCaja;
      if (!d.nombre.trim() || !d.nif.trim() || !d.direccion.trim()) throw new Error("Para la factura con datos hacen falta nombre, NIF y dirección.");
      cuerpo.factura = { tipo: "completa", destinatario: { nombre: d.nombre.trim(), nif: d.nif.trim(), direccion: d.direccion.trim() }, guardar_en_ficha: !!(d.guardar && estado.clienteCaja) };
    }
    cobrar.disabled = true;
    try {
      const r = await api("POST", "/api/cobros", cuerpo);
      estado.caja = []; estado.clienteCaja = null; estado.datosFiscalesCaja = null; estado.docCaja = "ticket";
      await cargaCatalogo();
      avisa(r.factura ? `Cobrado ${euros(t)} · factura ${r.factura.codigo}.` : `Cobrado ${euros(t)} · ticket ${r.numero}.`);
      await pintaCaja();
      if (r.factura) muestraFactura(r.factura); else muestraTicket(r);
    } finally { cobrar.disabled = resumen.cerrada; }
  }) }, "Cobrar");

  const vista = h("div", {},
    resumen.cerrada ? h("p", { class: "alerta" }, "La caja de hoy está cerrada: ya no se puede cobrar en este día.") : null,
    resumen.stock_bajo.length ? h("p", { class: "alerta aviso-stock" }, "Stock bajo: " + resumen.stock_bajo.map((p) => `${p.nombre} (quedan ${p.stock})`).join(", ")) : null,
    h("div", { class: "caja" },
      // Taller (T16, F5): solo productos; los trabajos se cobran en la factura de la orden (art. 15.1) y no hay bonos.
      // Alojamientos (A11, F4): solo productos (los extras); la estancia se factura desde su reserva.
      tieneModulo("coches") || tieneModulo("reservas") || tieneModulo("ordenes") || tieneModulo("obras") ? h("div", { class: "catalogo-caja" },
        h("p", { class: "tenue pequeno" }, tieneModulo("coches") ? "Aquí se venden productos sueltos. Los coches y las señales se cobran en la ficha de cada coche, en «Coches», y salen en la caja del día." : tieneModulo("reservas") ? "Aquí se venden los extras como productos sueltos (leña, desayuno…). Las estancias se facturan desde su reserva, en «Reservas»." : tieneModulo("obras") ? "Aquí se venden productos sueltos. Las obras se cobran por certificación, con su factura, desde «Obras»." : "Aquí se venden productos de mostrador. Los trabajos del taller se cobran en la factura de su orden (art. 15.1), desde «Hoy» o «Taller»."),  // reformas: R11 (F4)
        productos || h("p", { class: "tenue" }, "No hay productos dados de alta."))
        : h("div", { class: "catalogo-caja" }, servicios, productos,
          h("details", { class: "bloque-caja" }, h("summary", {}, "Vender un bono de sesiones"), bonoForm)),
      h("aside", { class: "tarjeta ticket-vivo" }, h("h2", {}, "Ticket"), cabCliente, bonosEl, lineasEl, quienEl, totalEl, pagosEl, documentoEl, cobrar)));
  pintaDocumento();
  refresca();
  return vista;
}

// Ticket (justificante interno) con sus acciones: factura, anular e imprimir.
function muestraTicket(t, alCambiar) {
  const vigente = (t.facturas || []).find((f) => !f.rectificada && f.tipo !== "rectificativa");
  const acciones = [];
  if (!t.anulado && esGestion()) {
    acciones.push(vigente
      ? h("button", { type: "button", class: "secundario", onclick: intenta(async () => muestraFactura(await api("GET", `/api/facturas/${vigente.id}`), alCambiar)) }, `Ver factura ${vigente.codigo}`)
      : h("button", { type: "button", class: "secundario", onclick: () => dialogoFacturarTicket(t, alCambiar) }, "Hacer factura"));
    acciones.push(h("button", { type: "button", class: "secundario peligro-suave", onclick: () => dialogoAnular(t, alCambiar) }, "Anular ticket"));
  }
  acciones.push(h("button", { type: "button", class: "secundario", onclick: () => window.print() }, "Imprimir"), h("button", { type: "button", onclick: cierraDialogo }, "Cerrar"));
  abreDialogo(
    t.anulado ? h("p", { class: "alerta no-imprimir" }, `Anulado el ${fecha(t.anulado_en)} por ${t.anulado_por_nombre}. Motivo: ${t.motivo_anulacion}`) : null,
    h("div", { class: `ticket${t.anulado ? " anulado" : ""}` },
      h("div", { class: "centro" }, h("strong", {}, t.centro.nombre), t.centro.nif ? h("div", {}, "NIF " + t.centro.nif) : null, t.centro.direccion ? h("div", {}, t.centro.direccion) : null),
      h("p", {}, `Ticket ${t.numero}`, h("br"), fecha(t.fecha), t.cliente ? [h("br"), `Cliente: ${t.cliente}`] : null),
      t.anulado ? h("p", { class: "sello-anulado" }, "Anulado") : null,
      h("table", {}, h("tbody", {}, t.lineas.map((l) => h("tr", {}, h("td", {}, `${l.cantidad} × ${l.descripcion}`), h("td", { class: "num" }, euros(l.total_cent)))),
        h("tr", {}, h("th", {}, "Total"), h("th", { class: "num" }, euros(t.total_cent))),
        t.pagos.map((p) => h("tr", {}, h("td", {}, NOMBRE_FORMA[p.forma] || p.forma), h("td", { class: "num" }, euros(p.importe_cent)))))),
      h("p", {}, `Le atendió: ${t.cobrado_por_nombre}`),
      (t.facturas || []).length ? h("p", {}, "Facturas: " + t.facturas.map((f) => f.codigo + (f.rectificada ? " (rectificada)" : "")).join(", ")) : null,
      h("p", { class: "vacio" }, t.aviso)),
    h("div", { class: "acciones no-imprimir" }, acciones));
}

function dialogoFacturarTicket(t, alCambiar) {
  let tipo = "simplificada";
  const campos = h("div", { class: "datos-fiscales" });
  const pintaCampos = async () => {
    if (tipo !== "completa") return campos.replaceChildren();
    let c = null;
    if (t.cliente_id) c = (await api("GET", `/api/clientes/${t.cliente_id}`)).cliente;
    campos.replaceChildren(
      h("label", {}, "Nombre o razón social", h("input", { name: "nombre", required: true, maxlength: 120, value: c ? c.fiscal_nombre || `${c.nombre} ${c.apellidos || ""}`.trim() : "" })),
      h("label", {}, "NIF", h("input", { name: "nif", required: true, maxlength: 20, value: c ? c.fiscal_nif || "" : "" })),
      h("label", {}, "Dirección", h("input", { name: "direccion", required: true, maxlength: 200, value: c ? c.fiscal_direccion || "" : "" })));
  };
  const seg = h("div", { class: "segmentado" }, [["simplificada", "Factura simplificada"], ["completa", "Factura con datos"]].map(([k, txt]) =>
    h("button", { type: "button", class: k === tipo ? "activa" : null, onclick: intenta(async (ev) => { tipo = k; for (const b of seg.children) b.classList.toggle("activa", b === ev.currentTarget); await pintaCampos(); }) }, txt)));
  const form = h("form", {},
    h("h2", {}, `Factura del ticket ${t.numero}`),
    h("p", { class: "tenue" }, `${euros(t.total_cent)} · ${fecha(t.fecha)}${t.cliente ? " · " + t.cliente : ""}`),
    seg, campos,
    h("div", { class: "acciones" },
      h("button", { type: "button", class: "secundario", onclick: () => muestraTicket(t, alCambiar) }, "Volver"),
      h("button", { type: "submit" }, "Emitir factura")));
  form.addEventListener("submit", intenta(async (ev) => {
    ev.preventDefault();
    // Fecha de hoy: facturar un ticket de otro día no puede ir hacia atrás en la serie (fallaba si ya había facturas posteriores).
    const cuerpo = { ticket_id: t.id, tipo, fecha: hoyISO() };
    if (tipo === "completa") cuerpo.destinatario = { nombre: valor(form, "nombre"), nif: valor(form, "nif"), direccion: valor(form, "direccion") };
    const f = await api("POST", "/api/facturas", cuerpo);
    avisa(`Factura ${f.codigo} emitida.`);
    muestraFactura(f, alCambiar);
    if (alCambiar) alCambiar();
  }));
  abreDialogo(form);
}

function dialogoAnular(t, alCambiar) {
  const vigente = (t.facturas || []).find((f) => !f.rectificada && f.tipo !== "rectificativa");
  const pagos = t.pagos.map((p) => `${euros(p.importe_cent)} en ${(NOMBRE_FORMA[p.forma] || p.forma).toLowerCase()}`);
  const efectos = [
    pagos.length ? `Hay que devolver ${pagos.join(" y ")}.` : "No hay dinero que devolver (todo iba con bono).",
    t.lineas.some((l) => l.tipo === "producto") ? "Los productos vuelven al stock." : null,
    t.lineas.some((l) => l.tipo === "servicio" && l.bono_id) ? "Las sesiones de bono vuelven a su bono." : null,
    t.lineas.some((l) => l.cita_id) ? "La cita vuelve a quedar pendiente de cobro." : null,
    t.lineas.some((l) => l.tipo === "bono") ? "El bono vendido queda anulado (si no se ha gastado ninguna sesión)." : null,
    vigente ? `Se emite la rectificativa de la factura ${vigente.codigo}.` : null,
    "El ticket no se borra: queda como anulado, con tu nombre y el motivo."].filter(Boolean);
  const form = h("form", {},
    h("h2", {}, `Anular el ticket ${t.numero}`),
    h("ul", { class: "efectos" }, efectos.map((e) => h("li", {}, e))),
    h("label", {}, "Motivo", h("textarea", { name: "motivo", required: true, minlength: 5, maxlength: 300, rows: 2 })),
    h("div", { class: "chips" }, ["Cobrado por error", "Cobrado dos veces", "Devolución del producto", "Servicio equivocado"].map((m) =>
      h("button", { type: "button", class: "chip", onclick: () => { form.elements.motivo.value = m; form.elements.motivo.focus(); } }, m))),
    h("div", { class: "acciones" },
      h("button", { type: "button", class: "secundario", onclick: () => muestraTicket(t, alCambiar) }, "Volver"),
      h("button", { type: "submit", class: "peligro" }, "Anular ticket")));
  form.addEventListener("submit", intenta(async (ev) => {
    ev.preventDefault();
    const r = await api("POST", `/api/tickets/${t.id}/anular`, { motivo: valor(form, "motivo") });
    const dev = Object.entries(r.devolver).map(([f, c]) => `${euros(c)} en ${(NOMBRE_FORMA[f] || f).toLowerCase()}`).join(" y ");
    avisa(`Ticket ${r.ticket} anulado.${dev ? " Devuelve " + dev + "." : ""}${r.rectificativa ? " Rectificativa " + r.rectificativa + "." : ""}`);
    await cargaCatalogo();
    muestraTicket(r.detalle, alCambiar);
    if (alCambiar) alCambiar();
  }));
  abreDialogo(form);
}

// Pestaña «Tickets y cierre»: lo cobrado de un día y su cierre.
async function vistaTicketsCierre() {
  const dia = estado.diaCaja && estado.diaCaja <= hoyISO() ? estado.diaCaja : hoyISO();
  const r = await api("GET", "/api/caja?dia=" + dia);
  const recarga = () => { if (estado.vista === "caja") pintaCaja(); };
  const irA = (d) => { estado.diaCaja = d; pintaCaja(); };
  const barraDia = h("div", { class: "barra-agenda" },
    h("div", { class: "grupo-botones" },
      h("button", { type: "button", class: "secundario", "aria-label": "Día anterior", onclick: () => irA(sumarDias(dia, -1)) }, "‹"),
      h("button", { type: "button", class: "secundario", disabled: dia === hoyISO(), onclick: () => irA(hoyISO()) }, "Hoy"),
      h("button", { type: "button", class: "secundario", "aria-label": "Día siguiente", disabled: dia >= hoyISO(), onclick: () => irA(sumarDias(dia, 1)) }, "›")),
    h("h2", {}, fechaLarga(dia)),
    campoFecha(null, dia, { etiqueta: "Elegir día", clase: "compacta", hasta: hoyISO(), alCambiar: (v) => { if (v) irA(v > hoyISO() ? hoyISO() : v); } }));
  const abrir = (t) => intenta(async () => muestraTicket(await api("GET", `/api/tickets/${t.id}`), recarga));
  const tabla = r.tickets_dia.length ? h("table", { class: "tabla-tickets tabla-caja" },
    h("thead", {}, h("tr", {}, h("th", {}, "Hora"), h("th", {}, "Ticket"), h("th", {}, "Cliente y concepto"), h("th", {}, "Pago"), h("th", { class: "num" }, "Total"), h("th", {}, ""))),
    h("tbody", {}, r.tickets_dia.map((t) => h("tr", { class: t.anulado ? "anulado" : null, tabindex: "0", onclick: abrir(t), onkeydown: (ev) => { if (ev.key === "Enter") abrir(t)(); } },
      h("td", { class: "num" }, t.fecha.slice(11, 16)),
      h("td", {}, h("span", { class: "codigo" }, t.numero)),
      h("td", { class: "concepto-ticket" }, h("strong", {}, t.cliente || "Venta de mostrador"), h("span", { class: "tenue" }, t.concepto || "")),
      h("td", { class: "tenue" }, (t.formas || "").split(",").filter(Boolean).map((f) => NOMBRE_FORMA[f] || f).join(" + ") || "Bono"),
      h("td", { class: "num importe" }, euros(t.total_cent)),
      h("td", {}, t.anulado ? h("span", { class: "pastilla mal" }, "Anulado") : t.factura ? h("span", { class: "pastilla ok" }, t.factura) : null)))))
    : h("div", { class: "vacio-grande" }, h("strong", {}, dia === hoyISO() ? "Todavía no hay tickets hoy" : "Este día no hubo tickets"),
      h("span", { class: "tenue" }, "Lo que cobres aparecerá aquí, con su forma de pago."),
      dia === hoyISO() && !r.cerrada ? h("button", { type: "button", onclick: () => { estado.pestanaCaja = "cobrar"; pintaCaja(); } }, "Ir a cobrar") : null);
  return h("div", {}, barraDia,
    h("div", { class: "caja-dia" },
      h("section", { class: "tarjeta" }, h("div", { class: "titulo-bloque" }, h("h2", {}, "Tickets"),
        h("span", { class: "tenue" }, `${r.tickets} cobrado${r.tickets === 1 ? "" : "s"}${r.anulados ? ` · ${r.anulados} anulado${r.anulados === 1 ? "" : "s"}` : ""}`)), h("div", { class: "tabla-desliza" }, tabla)),
      panelCierre(r, recarga)));
}

// Lo que entra en la caja sin ser un ticket (T16, F1): recibos devueltos de Fit y cobros de facturas del taller.
function otrosCobrosCaja(r) {
  const partes = [];
  const rd = r.recibos_devueltos_cobrados, ft = r.facturas_taller_cobradas;
  if (rd && rd.recibos) partes.push(`${plural(rd.recibos, "recibo devuelto", "recibos devueltos")} (${euros(rd.importe_cent)})`);
  if (ft && ft.cobros) partes.push(`${plural(ft.cobros, "cobro de factura del taller", "cobros de facturas del taller")} (${euros(ft.importe_cent)})`);
  return partes.join(" y ");
}

function panelCierre(r, recarga) {
  const formas = Object.entries(r.por_forma);
  const maximo = Math.max(1, ...formas.map(([, c]) => c));
  const desglose = h("div", { class: "desglose-formas" }, formas.map(([f, c]) => h("div", { class: `forma-fila${c ? "" : " cero"}` },
    h("span", {}, NOMBRE_FORMA[f] || f), h("div", { class: "barra-forma", "aria-hidden": "true" }, h("span", { style: `width:${(c / maximo) * 100}%` })), h("strong", { class: "num" }, euros(c)))),
    h("div", { class: "forma-fila total" }, h("span", {}, "Total cobrado"), h("span", {}), h("strong", { class: "num" }, euros(r.cobrado_cent ?? r.total_cent))),
    otrosCobrosCaja(r) ? h("p", { class: "tenue pequeno" }, `Incluye ${otrosCobrosCaja(r)}.`) : null);
  const anulados = r.anulados ? h("p", { class: "tenue pequeno" }, `${r.anulados} ticket${r.anulados === 1 ? "" : "s"} anulado${r.anulados === 1 ? "" : "s"} (${euros(r.anulado_cent)}) no cuenta${r.anulados === 1 ? "" : "n"}.`) : null;
  const panel = h("section", { class: "tarjeta cierre" }, h("h2", {}, "Cierre del día"), desglose, anulados);
  if (r.cerrada) {
    const c = r.cierre;
    const cuadra = c.diferencia_cent === 0;
    panel.append(
      h("div", { class: `estado-cierre ${cuadra ? "ok" : "descuadre"}` }, h("strong", {}, cuadra ? "Caja cerrada y cuadrada" : `Caja cerrada con ${c.diferencia_cent > 0 ? "sobrante" : "faltante"} de ${euros(Math.abs(c.diferencia_cent))}`),
        h("span", {}, `Cerrada el ${fecha(c.cerrado_en)}`)),
      cuentaEfectivo(c.fondo_inicial_cent, r.por_forma.efectivo, c.efectivo_contado_cent),
      h("div", { class: "acciones" }, h("button", { type: "button", class: "secundario", onclick: () => imprimeCierre(r) }, "Imprimir el cierre")));
    return panel;
  }
  if (!esGestion()) { panel.append(h("p", { class: "vacio" }, "El cierre lo hace recepción o dirección.")); return panel; }
  // Cerrar por error un día que no ha llegado lo dejaba sin poder cobrar, y un cierre no se deshace (24/12).
  if (r.dia > hoyISO()) { panel.append(h("p", { class: "vacio" }, "Ese día todavía no ha llegado: su caja se cierra al terminar el día.")); return panel; }
  const fondo = h("input", { inputmode: "decimal", value: "0,00", "aria-label": "Fondo inicial en euros" });
  const contado = h("input", { inputmode: "decimal", placeholder: "0,00", "aria-label": "Efectivo contado en euros" });
  const cuenta = h("div", {});
  const actualiza = () => {
    const f = aCent(fondo.value || "0"); const k = contado.value.trim() === "" ? null : aCent(contado.value);
    cuenta.replaceChildren(cuentaEfectivo(f >= 0 ? f : 0, r.por_forma.efectivo, k !== null && k >= 0 ? k : null));
  };
  fondo.addEventListener("input", actualiza); contado.addEventListener("input", actualiza);
  const cerrar = h("button", { type: "button", class: "grande", onclick: intenta(async () => {
    const f = aCent(fondo.value || "0"); const k = aCent(contado.value);
    if (!(f >= 0)) throw new Error("Escribe el fondo inicial en euros, por ejemplo 100,00.");
    if (contado.value.trim() === "" || !(k >= 0)) throw new Error("Cuenta el efectivo del cajón y escríbelo, por ejemplo 245,50.");
    const dif = k - (f + r.por_forma.efectivo);
    const ok = await confirma(`Cerrar la caja del ${fecha(r.dia)}`,
      [`Cobrado: ${euros(r.cobrado_cent ?? r.total_cent)} en ${r.tickets} ticket${r.tickets === 1 ? "" : "s"}${otrosCobrosCaja(r) ? ` y ${otrosCobrosCaja(r)}` : ""}.`, `Efectivo: debería haber ${euros(f + r.por_forma.efectivo)} y has contado ${euros(k)}${dif === 0 ? " (cuadra)." : dif > 0 ? ` (sobran ${euros(dif)}).` : ` (faltan ${euros(-dif)}).`}`, "Después de cerrar ya no se puede cobrar ni anular en este día."],
      "Cerrar la caja");
    if (!ok) return;
    const c = await api("POST", "/api/caja/cierre", { dia: r.dia, efectivo_contado_cent: k, fondo_inicial_cent: f });
    avisa(c.diferencia_cent === 0 ? "Caja cerrada y cuadrada." : `Caja cerrada con descuadre de ${euros(c.diferencia_cent)}.`, c.diferencia_cent !== 0);
    recarga();
  }) }, "Cerrar la caja");
  panel.append(
    h("h3", {}, "Efectivo del cajón"),
    h("div", { class: "fila" }, h("label", {}, "Fondo al abrir (€)", fondo), h("label", {}, "Contado ahora (€)", contado)),
    cuenta, cerrar);
  actualiza();
  return panel;
}

// Cuenta del efectivo: fondo + cobrado en efectivo = debería haber; contado y diferencia.
function cuentaEfectivo(fondo, cobrado, contado) {
  const esperado = fondo + cobrado;
  const dif = contado === null ? null : contado - esperado;
  return h("dl", { class: "cuenta-efectivo" },
    h("div", {}, h("dt", {}, "Fondo al abrir"), h("dd", {}, euros(fondo))),
    h("div", {}, h("dt", {}, "+ Cobrado en efectivo"), h("dd", {}, euros(cobrado))),
    h("div", { class: "subtotal" }, h("dt", {}, "= Debería haber"), h("dd", {}, euros(esperado))),
    contado === null ? null : h("div", {}, h("dt", {}, "Contado"), h("dd", {}, euros(contado))),
    dif === null ? null : h("div", { class: `diferencia ${dif === 0 ? "ok" : "mal"}` }, h("dt", {}, dif === 0 ? "Cuadra" : dif > 0 ? "Sobran" : "Faltan"), h("dd", {}, dif === 0 ? "✓" : euros(Math.abs(dif)))));
}

function imprimeCierre(r) {
  const c = r.cierre;
  abreDialogo(h("article", { class: "documento-factura" },
    h("div", { class: "cabecera-doc" }, h("div", { class: "emisor" }, h("strong", {}, estado.cat.centro.nombre), estado.cat.centro.nif ? h("span", {}, "NIF " + estado.cat.centro.nif) : null),
      h("div", { class: "titulo-factura" }, h("span", { class: "tenue" }, "Cierre de caja"), h("strong", {}, fecha(r.dia)), h("span", {}, "Cerrada el " + fecha(c.cerrado_en)))),
    h("table", { class: "lineas-factura" }, h("tbody", {},
      Object.entries(r.por_forma).map(([f, v]) => h("tr", {}, h("td", {}, NOMBRE_FORMA[f] || f), h("td", { class: "num" }, euros(v)))),
      h("tr", {}, h("th", {}, `Total (${r.tickets} tickets${otrosCobrosCaja(r) ? ` y ${otrosCobrosCaja(r)}` : ""})`), h("th", { class: "num" }, euros(r.cobrado_cent ?? r.total_cent))),
      r.anulados ? h("tr", {}, h("td", {}, `Anulados (${r.anulados}, no cuentan)`), h("td", { class: "num" }, euros(r.anulado_cent))) : null)),
    cuentaEfectivo(c.fondo_inicial_cent, r.por_forma.efectivo, c.efectivo_contado_cent)),
  h("div", { class: "acciones no-imprimir" }, h("button", { type: "button", class: "secundario", onclick: () => window.print() }, "Imprimir o guardar como PDF"), h("button", { type: "button", onclick: cierraDialogo }, "Cerrar")));
}

// Confirmación propia (en lugar de confirm del navegador). Devuelve true si se acepta.
function confirma(titulo, lineas, boton, peligro = false) {
  return new Promise((resolver) => {
    const d = document.getElementById("dialogo");
    const fin = (v) => { d.removeEventListener("close", alCerrar); resolver(v); };
    const alCerrar = () => fin(false);
    d.addEventListener("close", alCerrar);
    abreDialogo(h("h2", {}, titulo), h("ul", { class: "efectos" }, lineas.map((l) => h("li", {}, l))),
      h("div", { class: "acciones" },
        h("button", { type: "button", class: "secundario", onclick: () => { fin(false); cierraDialogo(); } }, "Volver"),
        h("button", { type: "button", class: peligro ? "peligro" : null, onclick: () => { fin(true); cierraDialogo(); } }, boton)));
  });
}

// Los periodos de las listas y los informes. En enero, lo que se busca es el trimestre y el año que acaban de cerrar.
const PERIODOS = [["mes", "Este mes"], ["mes_pasado", "Mes pasado"], ["trimestre", "Este trimestre"], ["trimestre_pasado", "Trimestre pasado"], ["anio", "Este año"], ["anio_pasado", "Año pasado"]];
// El trimestre que toca mirar: el que ha cerrado mientras dura su plazo de IVA (`gastos.plazo`), y si no, el de hoy.
function trimestreDe(hoy) {
  const a = Number(hoy.slice(0, 4)), m = Number(hoy.slice(5, 7)), t = Math.ceil(m / 3);
  if (m % 3 !== 1 || Number(hoy.slice(8, 10)) > (m === 1 ? 30 : 20)) return { anio: a, t };
  return t === 1 ? { anio: a - 1, t: 4 } : { anio: a, t: t - 1 };
}

// Pestaña «Facturas»: listado por fechas con totales, libro para la gestoría, datos fiscales y series.
function rangoFacturas(clave) {
  const hoy = hoyISO(); const a = Number(hoy.slice(0, 4)); const m = Number(hoy.slice(5, 7));
  const iso = (y, mm, d) => `${y}-${String(mm).padStart(2, "0")}-${String(d).padStart(2, "0")}`;
  const finMes = (y, mm) => new Date(y, mm, 0).getDate();
  if (clave === "mes_pasado") { const y = m === 1 ? a - 1 : a; const mm = m === 1 ? 12 : m - 1; return [iso(y, mm, 1), iso(y, mm, finMes(y, mm))]; }
  if (clave === "trimestre") { const t0 = Math.floor((m - 1) / 3) * 3 + 1; return [iso(a, t0, 1), hoy]; }
  if (clave === "trimestre_pasado") { const t0 = Math.floor((m - 1) / 3) * 3 - 2; const y = t0 < 1 ? a - 1 : a; const mm = t0 < 1 ? 10 : t0; return [iso(y, mm, 1), iso(y, mm + 2, finMes(y, mm + 2))]; }
  if (clave === "anio") return [iso(a, 1, 1), hoy];
  if (clave === "anio_pasado") return [iso(a - 1, 1, 1), iso(a - 1, 12, 31)];
  return [iso(a, m, 1), hoy];
}

async function vistaFacturas() {
  if (!estado.rangoFacturas) estado.rangoFacturas = { clave: "mes", desde: rangoFacturas("mes")[0], hasta: rangoFacturas("mes")[1] };
  const rg = estado.rangoFacturas;
  const [r, conf] = await Promise.all([api("GET", `/api/facturas?desde=${rg.desde}&hasta=${rg.hasta}`), api("GET", "/api/facturacion")]);
  const recarga = () => { if (estado.vista === "caja") pintaCaja(); };
  const elige = (clave) => { const [d, hh] = rangoFacturas(clave); estado.rangoFacturas = { clave, desde: d, hasta: hh }; pintaCaja(); };
  const desde = campoFecha(null, rg.desde, { etiqueta: "Desde", clase: "compacta", alCambiar: (v) => { if (v) { estado.rangoFacturas = { ...rg, clave: null, desde: v }; pintaCaja(); } } });
  const hasta = campoFecha(null, rg.hasta, { etiqueta: "Hasta", clase: "compacta", alCambiar: (v) => { if (v) { estado.rangoFacturas = { ...rg, clave: null, hasta: v }; pintaCaja(); } } });
  const descargar = h("button", { type: "button", class: "secundario", onclick: intenta(async () => {
    const resp = await fetch(`/api/facturas/libro.csv?desde=${rg.desde}&hasta=${rg.hasta}`, { headers: { Authorization: "Bearer " + estado.token } });
    if (!resp.ok) { let m = "No se ha podido descargar el libro."; try { m = (await resp.json()).detalle || m; } catch { /* nada */ } throw new Error(m); }
    const url = URL.createObjectURL(await resp.blob());
    const a = h("a", { href: url, download: `libro-facturas-${rg.desde}-${rg.hasta}.csv` });
    document.body.append(a); a.click(); a.remove();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
    avisa("Libro de facturas descargado: ábrelo con la hoja de cálculo o envíalo a la gestoría.");
  }) }, "Descargar libro (CSV)");
  const filtros = h("div", { class: "filtros-agenda filtros-facturas" },
    h("div", { class: "chips" }, PERIODOS.map(([k, t]) =>
      h("button", { type: "button", class: `chip${rg.clave === k ? " activa" : ""}`, "aria-pressed": String(rg.clave === k), onclick: () => elige(k) }, t))),
    h("div", { class: "rango" }, desde, h("span", { class: "tenue" }, "a"), hasta), descargar);
  const t = r.totales;
  const cifras = h("div", { class: "kpis kpis-facturas" },
    [["Facturas", String(t.numero)], ["Base imponible", euros(t.base_cent)], ["IVA", euros(t.cuota_cent)], ["Exento", euros(t.exento_cent)], ["Total", euros(t.total_cent)]].map(([e, v]) =>
      h("div", { class: "kpi estatico" }, h("span", { class: "tenue" }, e), h("strong", {}, v))));
  const abrir = (f) => intenta(async () => muestraFactura(await api("GET", `/api/facturas/${f.id}`), recarga));
  const tabla = r.facturas.length ? h("table", { class: "tabla-tickets tabla-facturas-caja" },
    h("thead", {}, h("tr", {}, h("th", {}, "Fecha"), h("th", {}, "Número"), h("th", {}, "Tipo"), h("th", {}, "Cliente"), h("th", { class: "num" }, "Total"), h("th", {}, ""))),
    h("tbody", {}, r.facturas.map((f) => h("tr", { tabindex: "0", class: f.rectificada_por ? "rectificada" : null, onclick: abrir(f), onkeydown: (ev) => { if (ev.key === "Enter") abrir(f)(); } },
      h("td", { class: "num" }, fecha(f.fecha)),
      h("td", {}, h("span", { class: "codigo" }, f.codigo)),
      h("td", {}, h("span", { class: `pastilla ${f.tipo === "rectificativa" ? "aviso" : f.tipo === "completa" ? "conf" : "gris"}` }, TIPO_FACTURA_CORTO[f.tipo])),
      h("td", { class: "concepto-ticket" }, h("strong", {}, f.destinatario_nombre || f.cliente || "Sin cliente"), f.destinatario_nif ? h("span", { class: "tenue" }, "NIF " + f.destinatario_nif) : null),
      h("td", { class: "num importe" }, euros(f.total_cent)),
      h("td", { class: "tenue pequeno" }, f.rectificada_por ? `Rectificada por ${f.rectificada_por}` : f.rectifica ? `Rectifica ${f.rectifica}` : "")))))
    : h("div", { class: "vacio-grande" }, h("strong", {}, "No hay facturas en estas fechas"), h("span", { class: "tenue" }, "Al cobrar, elige «Factura» o «Factura con datos». También puedes facturar un ticket desde «Tickets y cierre»."));
  return h("div", {}, filtros, cifras, avisoSinFactura(r.sin_factura),
    h("div", { class: "caja-dia" }, h("section", { class: "tarjeta" }, h("div", { class: "tabla-desliza" }, tabla)), panelFacturacion(conf, recarga)));
}

// Lo cobrado que no está en el libro de esas fechas (repaso del 26/12): sin esto, el libro y «Impuestos» daban ventas distintas y nadie lo decía.
function avisoSinFactura(s, enImpuestos = false) {
  if (!s || (!s.tickets && !s.despues)) return null;
  const libro = enImpuestos ? "Este resumen los cuenta, pero no están en el libro de facturas que descargas en Caja" : "No están en esta lista ni en el libro, y el resumen de Impuestos sí los cuenta";
  return h("div", { class: "aviso-orientativo aviso-sin-factura" },
    s.tickets ? h("p", {}, h("strong", {}, `${plural(s.tickets, "cobro", "cobros")} de estas fechas solo con ticket: ${euros(s.total_cent)}. `), `${libro}. Pregunta a tu gestoría si les hace falta factura.`) : null,
    s.despues ? h("p", {}, `${plural(s.despues, "cobro", "cobros")} de estas fechas, ${euros(s.despues_cent)}, con factura de después: están en el libro de esa otra fecha.`) : null,
    s.tickets ? h("button", { type: "button", class: "secundario no-imprimir", onclick: () => { estado.diaCaja = s.ultimo; estado.pestanaCaja = "tickets"; muestra("caja"); } }, `Ver los del ${fecha(s.ultimo)}`) : null);
}

function panelFacturacion(conf, recarga) {
  const esAdmin = estado.yo.rol === "admin";
  const emisor = conf.emisor || {};
  const datos = esAdmin ? h("form", {},
    h("label", {}, "NIF del centro", h("input", { name: "nif", value: emisor.nif || "", required: true, maxlength: 20 })),
    h("label", {}, "Dirección fiscal", h("input", { name: "direccion", value: emisor.direccion || "", required: true, maxlength: 200 })),
    h("button", { type: "submit", class: "secundario" }, "Guardar datos fiscales"))
    : h("dl", { class: "cuenta-efectivo" }, h("div", {}, h("dt", {}, "NIF"), h("dd", {}, emisor.nif || "Sin poner")), h("div", {}, h("dt", {}, "Dirección"), h("dd", {}, emisor.direccion || "Sin poner")));
  if (esAdmin) datos.addEventListener("submit", intenta(async (ev) => {
    ev.preventDefault();
    await api("PUT", "/api/facturacion/emisor", { nif: valor(datos, "nif"), direccion: valor(datos, "direccion") });
    await cargaCatalogo(); avisa("Datos fiscales guardados."); recarga();
  }));
  const series = h("ul", { class: "series" }, conf.series.map((s) => h("li", {}, h("span", { class: "codigo" }, s.codigo), h("span", {}, s.descripcion), s.activa ? null : h("span", { class: "pastilla gris" }, "Inactiva"))));
  let nueva = null;
  if (esAdmin) {
    nueva = h("details", { class: "bloque-caja" }, h("summary", {}, "Nueva serie"),
      h("form", { class: "fila" },
        h("label", {}, "Letras", h("input", { name: "codigo", required: true, maxlength: 4, pattern: "[A-Za-z]{1,4}", style: "text-transform:uppercase" })),
        h("label", {}, "Tipo", h("select", { name: "tipo" }, h("option", { value: "simplificada" }, "Simplificada"), h("option", { value: "completa" }, "Completa"), h("option", { value: "rectificativa" }, "Rectificativa"))),
        h("label", {}, "Descripción", h("input", { name: "descripcion", required: true, maxlength: 120 })),
        h("button", { type: "submit", class: "secundario" }, "Crear serie")),
      h("p", { class: "tenue pequeno" }, "Crear una serie no cambia la que usa el programa. Elegir otra al facturar todavía no se puede desde la pantalla."));
    const f = nueva.querySelector("form");
    f.addEventListener("submit", intenta(async (ev) => {
      ev.preventDefault();
      await api("POST", "/api/facturacion/series", { codigo: valor(f, "codigo").toUpperCase(), tipo: valor(f, "tipo"), descripcion: valor(f, "descripcion") });
      avisa("Serie creada."); recarga();
    }));
  }
  return h("aside", { class: "tarjeta" },
    h("h2", {}, "Datos para facturar"),
    !emisor.nif || !emisor.direccion ? h("p", { class: "alerta" }, "Faltan el NIF y la dirección del centro: sin ellos no se puede facturar.") : null,
    datos,
    h("h3", {}, "Series"), series, nueva,
    h("p", { class: "tenue pequeno" }, "VERI*FACTU: desactivado hasta tener la especificación oficial de la AEAT y la declaración responsable. Revisa los textos y tipos de IVA con tu asesor fiscal."));
}

// Psicología habla de sesiones; nutrición, de consultas.
function palabraSesion() { return estado.cat.centro.sector === "psicologia" ? "Sesión" : "Consulta"; }

// Un bono sirve para su servicio y para los que gastan sus sesiones (D4: la consulta online gasta el de «Revisión»).
function bonoSirve(b, servicioId) {
  if (b.servicio_id === servicioId) return true;
  const s = estado.cat.servicios.find((x) => x.id === servicioId);
  return !!s && s.bono_servicio_id === b.servicio_id;
}

// ---------- módulos del sector en la ficha (C3) ----------
function tieneModulo(m) { return estado.cat.perfil.modulos.includes(m); }
// Taller (T16, F2 de la auditoría): el mecánico no ve clientes ni importes; la API ya no se los da.
function esMecanicoTaller() { return !!estado.cat && tieneModulo("ordenes") && !esGestion(); }
function esJefeObra() { return !!estado.cat && (tieneModulo("obras") || tieneModulo("presupuestos")) && !esGestion(); }  // reformas (R1) y el colaborador de un autónomo (B1)
function soloMira() { return !!estado.cat && tieneModulo("presupuestos") && !esGestion(); }  // B5: ve su agenda y no la cambia
function sinClientesNiCaja() { return esMecanicoTaller() || esJefeObra() || esLimpieza(); }
// Alojamientos (A11, F9 de la auditoría A10): si lo primero que falta son viajeros, no son «datos»: faltan sus partes.
function textoFaltanParte(n, f) {
  const m = f.campo === "viajeros" ? /^Faltan (\d+) de (\d+) viajeros$/.exec(f.texto) : null;
  // A12: la firma del art. 4.2 cuenta en «Falta» (no frena comunicar la llegada); no es un «dato».
  if (!m && f.campo === "firma") return n > 1 ? `al parte le faltan ${n} cosas (la primera: ${f.texto}, ${f.inciso})` : `falta la firma del parte (${f.inciso})`;
  if (!m) return `al parte le faltan ${plural(n, "dato", "datos")} (el primero: ${f.texto}, ${f.inciso})`;
  return `faltan los partes de ${m[1]} de los ${m[2]} viajeros (${f.inciso})${n > 1 ? ` y ${plural(n - 1, "dato más", "datos más")}` : ""}`;
}
function esComercial() { return !!estado.cat && tieneModulo("coches") && !esGestion(); }  // concesionario (K7, F1): ve clientes, no la caja
// Facturas de proveedores suelto (E3): gastos y pagos, sin presupuestos. Ni ahí ni en hostelería hay citas, clientes o caja.
function soloFacturas() { return tieneModulo("facturas") && !tieneModulo("presupuestos"); }
function sinCitas() { return tieneModulo("carta") || soloFacturas(); }
function sinCaja() { return sinClientesNiCaja() || esComercial(); }
function palabraCentro() { return tieneModulo("presupuestos") ? "negocio" : tieneModulo("ordenes") ? "taller" : tieneModulo("coches") || tieneModulo("obras") ? "empresa" : tieneModulo("reservas") ? "alojamiento" : "centro"; }  // T16 (F9); reformas, R11 (F7); alojamientos, A11 (F6)
function elCentro() { return tieneModulo("coches") || tieneModulo("obras") ? "la empresa" : `el ${palabraCentro()}`; }  // R11 (F7)
function delCentro() { return tieneModulo("coches") || tieneModulo("obras") ? "de la empresa" : `del ${palabraCentro()}`; }
function nombreDeCliente(c) { return c && c.nombre ? `${c.nombre} ${c.apellidos || ""}`.trim() : ""; }
function esGestion() { return ["admin", "recepcion"].includes(estado.yo.rol); }

function modulosFicha(c, d) {
  const bloques = [];
  if (tieneModulo("clases")) {  // fit: sus clases, su asistencia y su acceso a la página de reservas
    bloques.push(bloqueClasesSocio(c));
    if (tieneModulo("cuotas") && esGestion()) bloques.push(bloqueCuotaSocio(c));
    if (tieneModulo("consentimientos")) bloques.push(bloqueConsentimientos(c, d));
    return h("div", { class: "columnas modulos-ficha" }, bloques);
  }
  if (tieneModulo("reservas")) {  // alojamientos: las reservas del titular (A1)
    bloques.push(bloqueReservasCliente(c));
    if (tieneModulo("consentimientos")) bloques.push(bloqueConsentimientos(c, d));
    return h("div", { class: "modulos-ficha" }, bloques);
  }
  if (tieneModulo("presupuestos")) return h("div", { class: "modulos-ficha" }, bloquePresupuestosCliente(c));  // B1
  if (tieneModulo("coches")) {  // concesionario: los coches del cliente (K7, F5), en coches.js
    bloques.push(bloqueCochesCliente(c));
    if (tieneModulo("consentimientos")) bloques.push(bloqueConsentimientos(c, d));
    return h("div", { class: "modulos-ficha" }, bloques);
  }
  if (tieneModulo("obras")) {  // reformas: las obras del cliente (R1)
    bloques.push(bloqueObrasCliente(c));
    if (tieneModulo("consentimientos")) bloques.push(bloqueConsentimientos(c, d));
    return h("div", { class: "modulos-ficha" }, bloques);
  }
  if (tieneModulo("vehiculos")) {  // taller: los vehículos del cliente, cada uno con su ficha (T2)
    bloques.push(bloqueVehiculos(c));
    if (tieneModulo("consentimientos")) bloques.push(bloqueConsentimientos(c, d));
    return h("div", { class: "modulos-ficha" }, bloques);
  }
  if (tieneModulo("animales")) {  // veterinaria: los animales del cliente, cada uno con su peso, cartilla e historia
    bloques.push(bloqueAnimales(c));
    if (tieneModulo("consentimientos")) bloques.push(bloqueConsentimientos(c, d));
    return h("div", { class: "modulos-ficha" }, bloques);
  }
  if (tieneModulo("odontograma")) {  // dental: odontograma arriba; luego lo pendiente y los planes; fotos clínicas
    bloques.push(bloqueOdontograma(c));
    if (tieneModulo("plan_tratamiento")) bloques.push(bloqueTratamientos(c), bloquePlanes(c));
    if (tieneModulo("fotos") && esClinico()) bloques.push(bloqueFotos(c));
    if (tieneModulo("consentimientos")) bloques.push(bloqueConsentimientos(c, d));
    return h("div", { class: "columnas modulos-ficha" }, bloques);
  }
  if (tieneModulo("historia_clinica")) {  // fisio (y psicología y nutrición): historia común; recepción solo firma
    if (esClinico()) {
      if (tieneModulo("mediciones")) bloques.push(bloqueMediciones(c));  // nutrición: lo que más se mira, arriba
      if (tieneModulo("revisiones")) bloques.push(bloqueRevision(c));
      bloques.push(bloqueHistoria(c));
      if (tieneModulo("dietas")) bloques.push(bloqueDietas(c));
      if (tieneModulo("ejercicios")) bloques.push(bloqueEjercicios(c));
      if (tieneModulo("tareas")) bloques.push(bloqueTareas(c));
      if (tieneModulo("notas_sesion")) bloques.push(bloqueNotas(c));
      if (tieneModulo("notas_confidenciales")) bloques.push(estado.yo.notas_confidenciales ? bloqueConfidenciales(c) : avisoConfidenciales());
    } else if (tieneModulo("revisiones")) bloques.push(bloqueRevision(c));  // recepción: cuándo vuelve, para darle hora
    if (tieneModulo("consentimientos")) bloques.push(bloqueConsentimientos(c, d));
    return h("div", { class: "columnas modulos-ficha" }, bloques);
  }
  if (tieneModulo("formula_color")) bloques.push(bloqueFormulas(c));
  if (tieneModulo("fotos")) bloques.push(bloqueFotos(c));  // ancha: el comparador va arriba, a todo lo ancho
  if (tieneModulo("consentimientos")) bloques.push(bloqueConsentimientos(c, d));
  if (tieneModulo("notas_sesion") && esClinico()) bloques.push(bloqueNotas(c));
  return bloques.length ? h("div", { class: "columnas modulos-ficha" }, bloques) : null;
}

const CAMPOS_FORMULA = [["fecha", "Fecha"], ["persona", "Quién"], ["zona", "Zona"], ["marca", "Marca"], ["tono", "Tono"], ["oxidante", "Oxidante"], ["proporcion", "Proporción"], ["tiempo_min", "Tiempo"], ["resultado", "Resultado"]];
function valorFormula(f, k) {
  if (k === "fecha") return fecha(f.fecha);
  if (k === "tiempo_min") return f.tiempo_min ? `${f.tiempo_min} min` : "";
  return f[k] || "";
}

function bloqueFormulas(c) {
  const cuerpo = h("div", {}, h("p", { class: "cargando" }, "Cargando…"));
  const elegidas = new Set();
  let todas = [];
  const form = h("form", { class: "form-formula" },
    h("div", { class: "fila" },
      h("label", {}, "Marca", h("input", { name: "marca", required: true, maxlength: 60 })),
      h("label", {}, "Tono", h("input", { name: "tono", required: true, maxlength: 60, placeholder: "7.1 + 8.0" })),
      h("label", {}, "Oxidante", h("input", { name: "oxidante", maxlength: 30, placeholder: "20 vol" }))),
    h("div", { class: "fila" },
      h("label", {}, "Proporción", h("input", { name: "proporcion", maxlength: 30, placeholder: "1:1,5" })),
      h("label", {}, "Tiempo (min)", h("input", { name: "tiempo_min", type: "number", min: 1, max: 240, inputmode: "numeric" })),
      h("label", {}, "Zona", h("input", { name: "zona", maxlength: 60, placeholder: "raíz, medios…" }))),
    h("label", {}, "Resultado", h("input", { name: "resultado", maxlength: 500, placeholder: "Cómo quedó, qué cambiar la próxima vez" })),
    h("div", { class: "acciones" }, h("button", { type: "submit" }, "Guardar fórmula")));
  const plegable = h("details", { class: "nueva-formula" }, h("summary", {}, "Nueva fórmula"), form);
  const repite = (f) => {
    for (const k of ["marca", "tono", "oxidante", "proporcion", "zona"]) form.elements[k].value = f[k] || "";
    form.elements.tiempo_min.value = f.tiempo_min || ""; form.elements.resultado.value = "";
    plegable.open = true; form.elements.resultado.focus();
    plegable.scrollIntoView({ behavior: "smooth", block: "nearest" });
    avisa(`Fórmula del ${fecha(f.fecha)} copiada: ajusta lo que cambie y guárdala.`);
  };
  const comparativa = () => {
    const cols = todas.filter((f) => elegidas.has(f.id));
    if (cols.length < 2) return h("p", { class: "tenue pequeno nota-comparar" }, todas.length > 1 ? "Marca dos o tres visitas para compararlas lado a lado." : "");
    const base = cols[0];
    return h("div", { class: "tabla-desliza comparar-formulas" }, h("table", { class: "tabla-comparar" },
      h("thead", {}, h("tr", {}, h("th", {}, ""), cols.map((f, n) => h("th", {}, n === 0 ? "Más reciente" : `Antes (${n})`)))),
      h("tbody", {}, CAMPOS_FORMULA.map(([k, t]) => h("tr", {}, h("th", { scope: "row" }, t),
        cols.map((f, n) => { const v = valorFormula(f, k); const cambia = n > 0 && !["fecha", "persona"].includes(k) && v !== valorFormula(base, k);
          return h("td", { class: cambia ? "cambia" : null, title: cambia ? "Distinto de la más reciente" : null }, v || h("span", { class: "tenue" }, "—")); }))))),
      h("p", { class: "tenue pequeno" }, h("span", { class: "muestra-cambia" }), " Lo que cambia respecto a la más reciente."));
  };
  const pintaLista = () => {
    if (!todas.length) return cuerpo.replaceChildren(h("div", { class: "vacio-grande" }, h("strong", {}, "Sin fórmulas todavía"), h("span", {}, "Apunta la de hoy para poder repetirla en la próxima visita."), h("button", { type: "button", onclick: () => { plegable.open = true; form.elements.marca.focus(); } }, "Apuntar la primera")));
    const zonaComparar = h("div", {}, comparativa());
    cuerpo.replaceChildren(
      h("ol", { class: "lista-formulas" }, todas.map((f, n) => h("li", { class: `formula${elegidas.has(f.id) ? " elegida" : ""}` },
        h("div", { class: "cabeza-formula" },
          h("span", { class: "fecha-formula" }, fecha(f.fecha), n === 0 ? h("span", { class: "pastilla conf" }, "Última") : null),
          h("span", { class: "tenue pequeno" }, f.persona)),
        h("div", { class: "receta" }, h("strong", {}, `${f.marca} ${f.tono}`),
          [f.oxidante, f.proporcion, f.tiempo_min ? `${f.tiempo_min} min` : null].filter(Boolean).map((x) => h("span", { class: "dato-receta" }, x))),
        f.zona || f.resultado ? h("p", { class: "tenue pequeno" }, [f.zona, f.resultado].filter(Boolean).join(" · ")) : null,
        h("div", { class: "acciones-fila" },
          h("button", { type: "button", class: "secundario pequeno", onclick: () => repite(f) }, "Repetir"),
          todas.length > 1 ? h("label", { class: "marca-comparar" }, h("input", { type: "checkbox", checked: elegidas.has(f.id), onchange: (ev) => {
            if (ev.target.checked) { if (elegidas.size >= 3) { ev.target.checked = false; return avisa("Se comparan hasta tres visitas.", true); } elegidas.add(f.id); } else elegidas.delete(f.id);
            pintaLista();
          } }), "Comparar") : null)))),
      todas.length > 1 ? h("div", { class: "bloque-comparar" }, h("h3", {}, "Comparar visitas"), zonaComparar) : null);
  };
  const carga = intenta(async () => {
    todas = (await api("GET", `/api/clientes/${c.id}/formulas`)).formulas;
    elegidas.clear(); todas.slice(0, 2).forEach((f) => elegidas.add(f.id));
    pintaLista();
  });
  form.addEventListener("submit", intenta(async (ev) => {
    ev.preventDefault();
    const datos = { marca: valor(form, "marca"), tono: valor(form, "tono") };
    for (const k of ["oxidante", "proporcion", "zona", "resultado"]) if (valor(form, k)) datos[k] = valor(form, k);
    if (valor(form, "tiempo_min")) datos.tiempo_min = Number(valor(form, "tiempo_min"));
    await api("POST", `/api/clientes/${c.id}/formulas`, datos);
    form.reset(); plegable.open = false; avisa("Fórmula guardada."); carga();
  }));
  carga();
  return h("div", { class: "tarjeta bloque-formulas" }, h("h2", {}, "Fórmula de color"), cuerpo, plegable);
}

// ---------- consentimientos, notas de sesión y fotos antes y después (C3; estética terminada en B4) ----------
function fechaHora(iso) { return iso ? `${fecha(iso.slice(0, 10))} a las ${iso.slice(11, 16)}` : ""; }
// Avisos de salud de la ficha que salen en cada cita (contraindicaciones, alergias…), como en la agenda.
// «Ninguna conocida», «No» o «-» no son una alarma (lo mismo que `clientes._sin_nada` en el servidor).
const NADA_FICHA = new Set(["no", "ninguna", "ninguno", "ningunas", "ningunos", "ninguna conocida", "ninguno conocido", "ningunas conocidas", "ningunos conocidos", "no conocidas", "no conocida", "nada", "sin alergias", "no tiene", "-", "—"]);
function sinNada(v) { return typeof v === "string" && NADA_FICHA.has(v.normalize("NFKD").replace(/[\u0300-\u036f]/g, "").trim().replace(/^\.+|\.+$/g, "").toLowerCase().split(/\s+/).join(" ")); }
function alertasFicha(c) {
  return estado.cat.perfil.campos_ficha.filter((cf) => cf.alerta_cita && c.ficha && c.ficha[cf.clave] !== undefined && c.ficha[cf.clave] !== null && c.ficha[cf.clave] !== "" && c.ficha[cf.clave] !== false && !sinNada(c.ficha[cf.clave]))
    .map((cf) => (c.ficha[cf.clave] === true ? cf.etiqueta : `${cf.etiqueta}: ${c.ficha[cf.clave]}`));
}
// Consentimientos que piden las próximas citas del cliente y aún no ha firmado: [plantilla, primera cita]. Las
// autorizaciones de una intervención (cirugía y anestesia, VE3) van una por cita.
function firmasPendientes(d) {
  const salida = [], vistas = new Set();
  for (const ci of [...(d ? d.citas : [])].reverse()) {
    if (!ci.falta_consentimiento || ci.estado !== "pendiente") continue;
    const porCita = (estado.cat.perfil.consentimientos_por_cita || []).includes(ci.falta_consentimiento);
    const clave = porCita ? `${ci.falta_consentimiento}#${ci.id}` : ci.falta_consentimiento;
    if (!vistas.has(clave)) { vistas.add(clave); salida.push([ci.falta_consentimiento, ci, porCita]); }
  }
  return salida;
}
async function firmarConsentimiento(cliente, plantilla, alTerminar, cita) {
  dialogoFirma(cliente, await api("GET", `/api/consentimientos/plantillas?cliente_id=${cliente.id}`), alTerminar || (() => {}), plantilla, cita || null);
}

function bloqueConsentimientos(c, d) {
  const cuerpo = h("div", {}, h("p", { class: "cargando" }, "Cargando…"));
  const pendientes = firmasPendientes(d);
  const carga = intenta(async () => {
    const r = await api("GET", `/api/clientes/${c.id}/consentimientos`);
    const vigentes = new Set(r.consentimientos.filter((x) => !x.revocado_en).map((x) => x.plantilla));
    const faltan = pendientes.filter(([p, , porCita]) => porCita || !vigentes.has(p));
    const avisos = faltan.map(([p, ci, porCita]) => h("div", { class: "falta-firma" },
      h("span", { class: "icono-firma", "aria-hidden": "true" }, "✍"),
      h("div", {}, h("strong", {}, `Falta firmar «${p}»${porCita && ci.animal ? ` de ${ci.animal}` : ""}`), h("span", { class: "tenue pequeno" }, `Lo pide la cita del ${fechaHora(ci.inicio)} (${ci.servicio}).`)),
      h("button", { type: "button", class: "pequeno", onclick: intenta(() => firmarConsentimiento(c, p, recarga, porCita ? ci : null)) }, "Firmar ahora")));
    const lista = r.consentimientos.length ? h("ul", { class: "lista-consentimientos" }, r.consentimientos.map((x) => h("li", { class: x.revocado_en ? "retirado" : null },
      h("button", { type: "button", class: "doc-consentimiento", onclick: intenta(async () => verConsentimiento(await api("GET", `/api/consentimientos/${x.id}`), recarga)) },
        h("span", { class: "icono-doc", "aria-hidden": "true" }, "▤"),
        h("span", { class: "texto-doc" }, h("strong", {}, x.plantilla + (x.animal ? ` · ${x.animal}` : "")), h("span", { class: "tenue pequeno" }, (x.cita_inicio ? `${x.cita_servicio} del ${fecha(x.cita_inicio.slice(0, 10))} · ` : "") + `Firmado el ${fechaHora(x.firmado_en)} · recogió ${x.persona}`)),
        h("span", { class: `pastilla ${x.revocado_en ? "gris" : "ok"}` }, x.revocado_en ? `Retirado el ${fecha(x.revocado_en.slice(0, 10))}` : "Vigente")))))
      : h("div", { class: "vacio-grande" }, h("strong", {}, "Sin consentimientos firmados"), h("span", {}, tieneModulo("ordenes") || tieneModulo("coches") ? "Lo que firme el cliente en la tablet (por ejemplo, las comunicaciones) sale aquí." : "Antes de un tratamiento que lo pida, el cliente lo firma con el dedo en la tablet."));
    cuerpo.replaceChildren(...limpia([avisos, lista]));
  });
  const recarga = () => (d ? abreFicha(c.id) : carga());
  carga();
  return h("div", { class: "tarjeta" }, h("div", { class: "titulo-bloque" }, h("h2", {}, "Consentimientos"),
    h("button", { type: "button", class: "secundario pequeno", onclick: intenta(() => firmarConsentimiento(c, null, recarga)) }, "Firmar en la tablet")), cuerpo);
}

function lienzoFirma() {
  const lienzo = h("canvas", { class: "firma", width: 600, height: 200, "aria-label": "Espacio para firmar con el dedo" });
  const ctx = lienzo.getContext("2d");
  ctx.lineWidth = 3; ctx.lineCap = "round"; ctx.lineJoin = "round"; ctx.strokeStyle = "#1f2328";
  let pintando = false; lienzo.trazos = 0;
  const zona = h("div", { class: "zona-firma" }, lienzo, h("span", { class: "pista-firma", "aria-hidden": "true" }, "Firma aquí con el dedo"));
  const punto = (ev) => { const r = lienzo.getBoundingClientRect(); return [(ev.clientX - r.left) * lienzo.width / r.width, (ev.clientY - r.top) * lienzo.height / r.height]; };
  lienzo.addEventListener("pointerdown", (ev) => { ev.preventDefault(); pintando = true; lienzo.setPointerCapture(ev.pointerId); ctx.beginPath(); ctx.moveTo(...punto(ev)); zona.classList.add("firmando"); });
  lienzo.addEventListener("pointermove", (ev) => { if (!pintando) return; ctx.lineTo(...punto(ev)); ctx.stroke(); lienzo.trazos += 1; });
  lienzo.addEventListener("pointerup", () => { pintando = false; });
  lienzo.borrar = () => { ctx.clearRect(0, 0, lienzo.width, lienzo.height); lienzo.trazos = 0; zona.classList.remove("firmando"); };
  zona.lienzo = lienzo;
  return zona;
}

function dialogoFirma(c, r, alTerminar, elegida, cita) {
  // Las autorizaciones de una intervención (VE3) solo se firman desde su cita: sin cita, no salen en la lista.
  r = { ...r, plantillas: r.plantillas.filter((p) => !p.por_cita || (cita && p.nombre === elegida)) };
  if (!r.plantillas.length) { avisa("Este centro todavía no tiene textos de consentimiento activos (Gestión › Consentimientos).", true); return; }
  const nombre = `${c.nombre} ${c.apellidos || ""}`.trim();
  const inicial = Math.max(0, r.plantillas.findIndex((p) => p.nombre === elegida));
  const sel = h("select", { "aria-label": "Documento" }, r.plantillas.map((p, i) => h("option", { value: i, selected: i === inicial }, p.nombre)));
  const intervencion = cita ? h("dl", { class: "datos-documento intervencion" },
    cita.animal ? h("div", {}, h("dt", {}, "Animal"), h("dd", {}, cita.animal)) : null,
    h("div", {}, h("dt", {}, "Intervención"), h("dd", {}, cita.servicio)),
    h("div", {}, h("dt", {}, "Cuándo"), h("dd", {}, `${fechaLarga(cita.inicio.slice(0, 10))}, a las ${cita.inicio.slice(11, 16)}`)),
    h("div", {}, h("dt", {}, "Con"), h("dd", {}, cita.persona + (cita.sala ? ` · ${cita.sala}` : "")))) : null;
  const texto = h("div", { class: "documento texto-plantilla" });
  const explicacion = h("textarea", { maxlength: 3000, rows: 3, placeholder: "Qué le has explicado: en qué consiste, riesgos, cuidados antes y después, alternativas" });
  const etiquetaExp = h("label", {}, "Lo que ha explicado el profesional (sale en el documento)", explicacion);
  const pon = () => {
    const p = r.plantillas[Number(sel.value)];
    texto.replaceChildren(h("p", { class: "alerta" }, r.aviso), ...p.parrafos.map((x) => h("p", {}, x)));
    etiquetaExp.hidden = !p.pide_explicacion;
    if (intervencion) intervencion.hidden = !p.por_cita;
  };
  const zona = lienzoFirma();
  // Menores (PS4): firman los progenitores; si firma uno solo, se escribe por qué no firma el otro.
  const relaciones = ["Madre", "Padre", "Tutor o tutora legal"];
  const progenitor = (n, rel) => {
    const nombreP = h("input", { maxlength: 120, autocomplete: "off", placeholder: "Nombre y apellidos" });
    const relacion = h("select", {}, relaciones.map((r) => h("option", { value: r, selected: r === rel }, r)));
    const lienzo = lienzoFirma();
    const caja = h("div", { class: "firmante" },
      h("div", { class: "fila" }, h("label", {}, `Quien firma (${n}.º)`, nombreP), h("label", {}, "Es", relacion)),
      h("div", { class: "titulo-bloque" }, h("h3", {}, `Firma ${n === 1 ? "del primer" : "del segundo"} progenitor`), h("button", { type: "button", class: "enlace", onclick: () => lienzo.lienzo.borrar() }, "Borrar y repetir")),
      lienzo);
    return { caja, leer: () => ({ nombre: nombreP.value.trim(), relacion: relacion.value, firma_png_base64: lienzo.lienzo.toDataURL("image/png") }), nombreP, lienzo };
  };
  const p1 = progenitor(1, "Madre"), p2 = progenitor(2, "Padre");
  const motivo = h("textarea", { maxlength: 300, rows: 2, placeholder: "Por ejemplo: tiene la patria potestad en exclusiva por resolución judicial" });
  const etiquetaMotivo = h("label", {}, "Por qué no firma el otro progenitor (sale en el documento)", motivo);
  const uno = h("input", { type: "checkbox" });
  const ponUno = () => { p2.caja.hidden = uno.checked; etiquetaMotivo.hidden = !uno.checked; };
  uno.addEventListener("change", ponUno); ponUno();
  const bloqueMenores = h("div", { class: "bloque-menores" },
    h("p", { class: "alerta suave" }, `${nombre} es menor: firman por él o ella sus progenitores o tutores, los dos si es posible. Propuesta sin revisión legal.`),
    p1.caja, h("label", { class: "casilla" }, uno, h("span", {}, "Firma un solo progenitor")), etiquetaMotivo, p2.caja);
  const firmaPropia = h("div", {},
    h("div", { class: "titulo-bloque" }, h("h3", {}, `Firma de ${nombre}`), h("button", { type: "button", class: "enlace", onclick: () => zona.lienzo.borrar() }, "Borrar y repetir")),
    zona);
  const ponMenores = () => { const m = !!r.plantillas[Number(sel.value)].menores || r.firman_otros; bloqueMenores.hidden = !m; firmaPropia.hidden = m; };
  sel.addEventListener("change", () => { pon(); ponMenores(); }); pon(); ponMenores();
  abreDialogo(h("div", { class: "dialogo-firma" },
    h("div", { class: "cabecera-dialogo" }, h("div", {}, h("span", { class: "tenue pequeno" }, "Consentimiento para firmar en la tablet"), h("h2", {}, nombre))),
    h("label", {}, "Documento", sel), intervencion, texto, etiquetaExp,
    firmaPropia, bloqueMenores,
    h("p", { class: "tenue pequeno" }, `Al guardar se apuntan la fecha y la hora, y quién lo recoge (${estado.yo.nombre}). Lo firmado no se puede cambiar; si el cliente cambia de opinión, se retira.`),
    h("div", { class: "acciones" },
      h("button", { type: "button", class: "secundario", onclick: cierraDialogo }, "Cancelar"),
      h("button", { type: "button", onclick: intenta(async () => {
        const p = r.plantillas[Number(sel.value)];
        if (p.pide_explicacion && !explicacion.value.trim()) { explicacion.focus(); throw new Error("Escribe lo que has explicado: sale en el documento firmado."); }
        const datos = { plantilla: p.nombre, huella_vista: p.huella };
        if (p.por_cita) Object.assign(datos, { cita_id: cita.id, cita_vista: { inicio: cita.inicio.slice(0, 16), servicio: cita.servicio, animal: cita.animal } });
        if (p.menores || r.firman_otros) {
          const lista = [p1, ...(uno.checked ? [] : [p2])];
          for (const x of lista) {
            if (x.nombreP.value.trim().length < 3) { x.nombreP.focus(); throw new Error("Escribe el nombre y apellidos de quien firma."); }
            if (x.lienzo.lienzo.trazos < 5) throw new Error(`Falta la firma de ${x.nombreP.value.trim()}.`);
          }
          if (uno.checked && motivo.value.trim().length < 10) { motivo.focus(); throw new Error("Escribe por qué no firma el otro progenitor."); }
          datos.firmantes = lista.map((x) => x.leer());
          if (uno.checked) datos.motivo_un_firmante = motivo.value.trim();
        } else {
          if (zona.lienzo.trazos < 5) throw new Error("Falta la firma del cliente.");
          datos.firma_png_base64 = zona.lienzo.toDataURL("image/png");
        }
        if (p.pide_explicacion) datos.explicacion = explicacion.value.trim();
        const firmado = await api("POST", `/api/clientes/${c.id}/consentimientos`, datos);
        avisa(`«${p.nombre}» firmado y guardado.`); verConsentimiento(firmado, alTerminar); alTerminar();
      }) }, "Guardar firmado"))));
}

function verConsentimiento(x, alTerminar) {
  const centro = estado.cat.centro;
  const dato = (t, v) => h("div", {}, h("dt", {}, t), h("dd", {}, v));
  abreDialogo(h("article", { class: "documento-factura documento-consentimiento" },
    h("div", { class: "cabecera-doc" },
      h("div", { class: "emisor" }, h("strong", {}, centro.nombre), centro.nif ? h("span", {}, "NIF " + centro.nif) : null, centro.direccion ? h("span", {}, centro.direccion) : null),
      h("div", { class: "titulo-factura" }, h("span", { class: "tenue" }, "Consentimiento informado"), h("strong", {}, x.plantilla), h("span", {}, `Plantilla ${x.version}`))),
    x.revocado_en ? h("p", { class: "alerta" }, `Retirado el ${fechaHora(x.revocado_en)}${x.retirado_por ? " (lo apuntó " + x.retirado_por + ")" : ""}${x.motivo ? ": " + x.motivo : "."}`) : null,
    h("dl", { class: "datos-documento" },
      dato("Cliente", `${x.cliente} · ficha ${x.cliente_id}`),
      dato("Firmado", `${fecha(x.firmado_en.slice(0, 10))} a las ${x.firmado_en.slice(11, 19)}`),
      dato("Lo recogió", x.persona)),
    h("h3", { class: "titulo-texto-firmado" }, "Texto firmado"),
    h("div", { class: "texto-firmado" }, x.documento),
    (x.firmantes && x.firmantes.length ? x.firmantes : [{ nombre: x.cliente, firma: x.firma }]).map((f) => h("div", { class: "bloque-firma" },
      h("img", { class: "firma", src: f.firma, alt: `Firma de ${f.nombre}` }),
      h("div", { class: "pie-firma" }, h("strong", {}, f.nombre + (f.relacion ? ` (${f.relacion.toLowerCase()} de ${x.cliente})` : "")), h("span", {}, `Firmado con el dedo en la tablet el ${fecha(x.firmado_en.slice(0, 10))} a las ${x.firmado_en.slice(11, 19)}`)))),
    h("p", { class: `huella ${x.integro ? "integra" : "rota"}` },
      x.integro ? "✓ Comprobado: el texto y la firma son los mismos que el día de la firma." : "⚠ Las huellas no cuadran: el documento o la firma se han cambiado después de firmar.",
      h("span", { class: "codigo" }, ` Huella SHA-256 del texto: ${x.documento_sha256}`))),
  h("div", { class: "acciones no-imprimir" },
    !x.revocado_en && esGestion() ? h("button", { type: "button", class: "secundario peligro-suave", onclick: () => dialogoRetirar(x, alTerminar) }, "Retirar") : null,
    h("span", { class: "hueco-acciones" }),
    h("button", { type: "button", class: "secundario", onclick: () => window.print() }, "Imprimir o guardar como PDF"),
    h("button", { type: "button", onclick: cierraDialogo }, "Cerrar")));
}

function dialogoRetirar(x, alTerminar) {
  const form = h("form", {},
    h("h2", {}, `Retirar «${x.plantilla}»`),
    h("p", { class: "tenue" }, `${x.cliente} deja sin efecto lo que firmó el ${fecha(x.firmado_en.slice(0, 10))}. El documento firmado no se borra: queda en la ficha marcado como retirado, con la fecha y el motivo.`),
    h("label", {}, "Motivo (opcional)", h("input", { name: "motivo", maxlength: 300, placeholder: "Por ejemplo: lo pide el cliente" })),
    h("div", { class: "acciones" },
      h("button", { type: "button", class: "secundario", onclick: () => verConsentimiento(x, alTerminar) }, "Volver"),
      h("button", { type: "submit", class: "peligro" }, "Retirar consentimiento")));
  form.addEventListener("submit", intenta(async (ev) => {
    ev.preventDefault();
    await api("POST", `/api/consentimientos/${x.id}/retirar`, { motivo: valor(form, "motivo") || null });
    avisa(`«${x.plantilla}» retirado.`); cierraDialogo(); alTerminar();
  }));
  abreDialogo(form);
}

// Notas de sesión: solo profesionales y dirección (pueden llevar datos de salud).
// Escala de dolor de 0 a 10 con botones grandes (táctil); «Sin medir» si no se preguntó.
function escalaDolor(inicial) {
  const caja = h("fieldset", { class: "escala-dolor" }, h("legend", {}, "Dolor hoy (0 nada · 10 el peor imaginable)"),
    h("div", { class: "botones-dolor" },
      h("label", { class: "sin-medir" }, h("input", { type: "radio", name: "dolor", value: "", checked: inicial === null || inicial === undefined }), h("span", {}, "Sin medir")),
      Array.from({ length: 11 }, (_, n) => h("label", { class: `nivel-${nivelDolor(n)}` }, h("input", { type: "radio", name: "dolor", value: String(n), checked: inicial === n }), h("span", {}, String(n))))));
  return caja;
}

function formNota(c, citas, pre, alGuardar) {
  const corrige = pre.corrige || null;
  const conDolor = tieneModulo("escala_dolor");
  const form = h("form", { class: "form-nota" },
    corrige ? h("p", { class: "alerta suave" }, `Corriges la nota del ${fechaHora(corrige.cita_inicio || corrige.momento)}. La original no se borra: se verán las dos.`) : null,
    h("label", {}, "Sesión", h("select", { name: "cita_id" },
      h("option", { value: "" }, "Sin cita (nota suelta)"),
      citas.map((ci) => h("option", { value: ci.id, selected: (pre.cita_id || null) === ci.id }, `${fecha(ci.inicio.slice(0, 10))} · ${ci.servicio}${ci.con_nota ? " · ya tiene nota" : ""}`)))),
    h("div", { class: "fila" },
      h("label", {}, "Zona", h("input", { name: "zona", maxlength: 60, value: pre.zona || "", placeholder: conDolor ? "lumbar, hombro derecho…" : "rostro, axilas, piernas…" })),
      h("label", {}, conDolor ? "Técnicas" : "Ajustes del equipo o producto", h("input", { name: "ajustes", maxlength: 300, value: pre.ajustes || "", placeholder: conDolor ? "Terapia manual, punción seca, ejercicio…" : "Nivel, programa, producto…" }))),
    conDolor ? escalaDolor(pre.dolor) : null,
    h("label", {}, conDolor ? "Evolución: qué se hizo y cómo respondió" : "Qué se hizo y cómo respondió la piel", h("textarea", { name: "texto", maxlength: 2000, rows: 4, required: true, placeholder: "Lo que conviene saber en la próxima sesión" })),
    h("div", { class: "acciones" },
      pre.cancelar ? h("button", { type: "button", class: "secundario", onclick: pre.cancelar }, "Cancelar") : null,
      h("button", { type: "submit" }, corrige ? "Guardar corrección" : "Guardar nota")));
  form.addEventListener("submit", intenta(async (ev) => {
    ev.preventDefault();
    if (!valor(form, "texto")) { form.elements.texto.focus(); throw new Error("Escribe la nota de la sesión."); }
    const datos = { texto: form.elements.texto.value.trim() };
    for (const k of ["zona", "ajustes"]) if (valor(form, k)) datos[k] = valor(form, k);
    if (conDolor && form.elements.dolor.value !== "") datos.dolor = Number(form.elements.dolor.value);
    if (valor(form, "cita_id")) datos.cita_id = Number(valor(form, "cita_id"));
    if (corrige) datos.corrige_id = corrige.id;
    const r = await api("POST", `/api/clientes/${c.id}/notas`, datos);
    avisa(corrige ? "Corrección guardada." : "Nota de la sesión guardada.");
    alGuardar(r);
  }));
  return form;
}

async function dialogoNota(cita) {
  const cliente = { id: cita.cliente_id, nombre: cita.cliente };
  const r = await api("GET", `/api/clientes/${cliente.id}/notas`);
  const anteriores = r.notas.filter((n) => !n.corregida_por).slice(0, 3);
  abreDialogo(h("div", { class: "cabecera-dialogo" }, h("div", {}, h("span", { class: "tenue pequeno" }, "Nota de la sesión"), h("h2", {}, cita.cliente))),
    anteriores.length ? h("div", { class: "notas-previas" }, h("h3", {}, "Últimas notas"), anteriores.map((n) => tarjetaNota(n))) : null,
    formNota(cliente, r.citas, { cita_id: cita.id, cancelar: cierraDialogo }, () => cierraDialogo()));
}

function tarjetaNota(n, acciones) {
  return h("li", { class: `nota-sesion${n.corregida_por ? " corregida" : ""}` },
    h("div", { class: "cabeza-nota" },
      h("strong", {}, fecha((n.cita_inicio || n.momento).slice(0, 10))),
      h("span", { class: "tenue pequeno" }, [n.servicio, n.sala, n.persona].filter(Boolean).join(" · ")),
      n.dolor !== null && n.dolor !== undefined ? pastillaDolor(n.dolor) : null),
    n.zona || n.ajustes ? h("div", { class: "receta" }, n.zona ? h("span", { class: "dato-receta" }, n.zona) : null, n.ajustes ? h("span", { class: "dato-receta" }, n.ajustes) : null) : null,
    h("p", { class: "texto-nota" }, n.texto),
    n.corrige_id ? h("p", { class: "tenue pequeno" }, "Corrige una nota anterior.") : null,
    n.corregida_por ? h("p", { class: "tenue pequeno" }, "Corregida: la nota buena es la más nueva.") : null,
    acciones || null);
}

function bloqueNotas(c) {
  const cuerpo = h("div", {}, h("p", { class: "cargando" }, "Cargando…"));
  const plegable = h("details", { class: "nueva-formula" }, h("summary", {}, "Nueva nota de sesión"));
  let datos = null;
  const ponForm = (pre) => {
    plegable.replaceChildren(h("summary", {}, pre.corrige ? "Corregir una nota" : "Nueva nota de sesión"),
      formNota(c, datos.citas, { ...pre, cancelar: () => { plegable.open = false; ponForm({ cita_id: (datos.citas.find((x) => !x.con_nota) || {}).id }); } }, (r) => { datos.notas = r.notas; carga(); }));
  };
  const conDolor = tieneModulo("escala_dolor");
  const grafica = h("div", {});
  const pinta = () => {
    ponForm({ cita_id: (datos.citas.find((x) => !x.con_nota) || {}).id });
    if (conDolor) {
      const serie = datos.notas.filter((n) => !n.corregida_por && n.dolor !== null && n.dolor !== undefined)
        .map((n) => ({ fecha: n.cita_inicio || n.momento, dolor: n.dolor, zona: n.zona })).sort((a, b) => a.fecha.localeCompare(b.fecha));
      grafica.replaceChildren(graficaDolor(serie));
    }
    cuerpo.replaceChildren(datos.notas.length ? h("ol", { class: "lista-notas" }, datos.notas.map((n) => tarjetaNota(n,
      n.corregida_por ? null : h("div", { class: "acciones-fila" }, h("button", { type: "button", class: "enlace pequeno", onclick: () => {
        ponForm({ corrige: n, cita_id: n.cita_id, zona: n.zona, ajustes: n.ajustes, dolor: n.dolor }); plegable.open = true;
        plegable.querySelector("textarea").focus(); plegable.scrollIntoView({ behavior: "smooth", block: "nearest" });
      } }, "Corregir")))))
      : h("div", { class: "vacio-grande" }, h("strong", {}, "Sin notas de sesión"), h("span", {}, conDolor ? "Apunta qué se hizo, cómo respondió y el dolor de 0 a 10: verás la evolución en la gráfica." : "Apunta qué se hizo y cómo respondió la piel: en la próxima sesión lo tendrás delante."),
        h("button", { type: "button", onclick: () => { plegable.open = true; plegable.querySelector("textarea").focus(); } }, "Escribir la primera")));
  };
  const carga = intenta(async () => { datos = await api("GET", `/api/clientes/${c.id}/notas`); pinta(); });
  carga();
  return h("div", { class: `tarjeta bloque-notas${conDolor ? " con-dolor" : ""}` }, h("h2", {}, conDolor ? "Evolución por sesión" : "Notas de cada sesión"), conDolor ? grafica : null, plegable, cuerpo);
}

// ---------- psicología: notas de sesión confidenciales (D1, PS1) ----------
// Solo las lee quien las escribe: el servidor las guarda cifradas con la clave de cada profesional y no se las da
// a nadie más (ni a dirección ni a recepción, tampoco al exportar).
const LEYENDA_CONFIDENCIAL = "Van cifradas con tu clave: ni recepción ni dirección las ven en su pantalla, tampoco al exportar. Se abren con tu PIN: no lo compartas, y si te lo cambian sin pedirlo tú, dilo.";

function avisoConfidenciales() {
  return h("div", { class: "tarjeta bloque-confidencial bloqueado" }, h("h2", {}, "🔒 Notas de cada sesión"),
    h("p", {}, "Las notas de sesión de psicología solo las lee el profesional que las escribe."),
    h("p", { class: "tenue pequeno" }, "La dirección ve la historia clínica, los consentimientos, las citas y los cobros, pero no estas notas."));
}

function formConfidencial(c, citas, pre, alGuardar) {
  const corrige = pre.corrige || null;
  const form = h("form", { class: "form-nota" },
    corrige ? h("p", { class: "alerta suave" }, `Corriges tu nota del ${fechaHora(corrige.cita_inicio || corrige.momento)}. La original no se borra: se verán las dos.`) : null,
    h("label", {}, "Sesión", h("select", { name: "cita_id" },
      h("option", { value: "" }, "Sin cita (nota suelta)"),
      citas.map((ci) => h("option", { value: ci.id, selected: (pre.cita_id || null) === ci.id }, `${fecha(ci.inicio.slice(0, 10))} · ${ci.servicio}`)))),
    h("label", {}, "Nota de la sesión", h("textarea", { name: "texto", maxlength: 5000, rows: 6, required: true, placeholder: "Lo que trabajasteis, lo que observas y lo que queda para la próxima" })),
    h("p", { class: "tenue pequeno candado" }, LEYENDA_CONFIDENCIAL),
    h("div", { class: "acciones" },
      pre.cancelar ? h("button", { type: "button", class: "secundario", onclick: pre.cancelar }, "Cancelar") : null,
      h("button", { type: "submit" }, corrige ? "Guardar corrección" : "Guardar nota")));
  form.addEventListener("submit", intenta(async (ev) => {
    ev.preventDefault();
    if (!valor(form, "texto")) { form.elements.texto.focus(); throw new Error("Escribe la nota de la sesión."); }
    const datos = { texto: form.elements.texto.value.trim() };
    if (valor(form, "cita_id")) datos.cita_id = Number(valor(form, "cita_id"));
    if (corrige) datos.corrige_id = corrige.id;
    const r = await api("POST", `/api/clientes/${c.id}/confidenciales`, datos);
    avisa(corrige ? "Corrección guardada (cifrada)." : "Nota guardada (cifrada).");
    alGuardar(r);
  }));
  return form;
}

function tarjetaConfidencial(n, acciones) {
  return h("li", { class: `nota-sesion${n.corregida_por ? " corregida" : ""}` },
    h("div", { class: "cabeza-nota" },
      h("strong", {}, fecha((n.cita_inicio || n.momento).slice(0, 10))),
      h("span", { class: "tenue pequeno" }, n.servicio || "Nota suelta")),
    h("p", { class: "texto-nota" }, n.texto),
    n.corrige_id ? h("p", { class: "tenue pequeno" }, "Corrige una nota anterior.") : null,
    n.corregida_por ? h("p", { class: "tenue pequeno" }, "Corregida: la nota buena es la más nueva.") : null,
    acciones || null);
}

async function dialogoConfidencial(cita) {
  const cliente = { id: cita.cliente_id, nombre: cita.cliente };
  const r = await api("GET", `/api/clientes/${cliente.id}/confidenciales`);
  const anteriores = r.notas.filter((n) => !n.corregida_por).slice(0, 3);
  abreDialogo(h("div", { class: "cabecera-dialogo" }, h("div", {}, h("span", { class: "tenue pequeno" }, "🔒 Nota de la sesión (solo tú)"), h("h2", {}, cita.cliente))),
    anteriores.length ? h("div", { class: "notas-previas" }, h("h3", {}, "Tus últimas notas"), anteriores.map((n) => tarjetaConfidencial(n))) : null,
    formConfidencial(cliente, r.citas, { cita_id: cita.id, cancelar: cierraDialogo }, () => cierraDialogo()));
}

function bloqueConfidenciales(c) {
  const cuerpo = h("div", {}, h("p", { class: "cargando" }, "Cargando…"));
  const plegable = h("details", { class: "nueva-formula" }, h("summary", {}, "Nueva nota de sesión"));
  const otros = h("p", { class: "tenue pequeno", hidden: true });
  let datos = null;
  const libre = () => (datos.citas.find((x) => !datos.notas.some((n) => n.cita_id === x.id)) || {}).id;
  const ponForm = (pre) => {
    plegable.replaceChildren(h("summary", {}, pre.corrige ? "Corregir una nota" : "Nueva nota de sesión"),
      formConfidencial(c, datos.citas, { ...pre, cancelar: () => { plegable.open = false; ponForm({ cita_id: libre() }); } }, (r) => { datos.notas = r.notas; datos.de_otros = r.de_otros; pinta(); }));
  };
  const pinta = () => {
    ponForm({ cita_id: libre() });
    otros.hidden = !datos.de_otros;
    otros.textContent = datos.de_otros ? `Hay ${plural(datos.de_otros, "nota", "notas")} de otros profesionales sobre este paciente: solo las lee quien las escribió.` : "";
    cuerpo.replaceChildren(datos.notas.length ? h("ol", { class: "lista-notas" }, datos.notas.map((n) => tarjetaConfidencial(n,
      n.corregida_por ? null : h("div", { class: "acciones-fila" }, h("button", { type: "button", class: "enlace pequeno", onclick: () => {
        ponForm({ corrige: n, cita_id: n.cita_id }); plegable.open = true;
        plegable.querySelector("textarea").focus(); plegable.scrollIntoView({ behavior: "smooth", block: "nearest" });
      } }, "Corregir")))))
      : h("div", { class: "vacio-grande" }, h("strong", {}, "Sin notas tuyas"), h("span", {}, "Apunta lo de cada sesión: solo tú podrás leerlo."),
        h("button", { type: "button", onclick: () => { plegable.open = true; plegable.querySelector("textarea").focus(); } }, "Escribir la primera")));
  };
  const carga = intenta(async () => { datos = await api("GET", `/api/clientes/${c.id}/confidenciales`); pinta(); });
  carga();
  return h("div", { class: "tarjeta bloque-notas bloque-confidencial" }, h("h2", {}, "🔒 Mis notas de sesión"),
    h("p", { class: "tenue pequeno candado" }, LEYENDA_CONFIDENCIAL), otros, plegable, cuerpo);
}

// Fotos antes y después: comparador lado a lado por zona, galería y subida con la cámara de la tablet.
function bloqueFotos(c) {
  const clinicas = tieneModulo("odontograma");  // dental: fotos clínicas (sonrisa, arcadas, radiografías)
  const cuerpo = h("div", {}, h("p", { class: "cargando" }, "Cargando…"));
  const urls = {};
  let fotos = [], zonaElegida = null, izq = null, der = null, autorizada = true;
  const imagen = async (a) => {
    if (!urls[a.id]) {
      const resp = await fetch(`/api/archivos/${a.id}`, { headers: { Authorization: "Bearer " + estado.token } });
      if (!resp.ok) throw new Error("No se ha podido abrir la foto.");
      urls[a.id] = URL.createObjectURL(await resp.blob());
    }
    return urls[a.id];
  };
  const etiquetaTipo = (a) => (a.tipo === "foto_antes" ? "Antes" : a.tipo === "foto_despues" ? "Después" : "Documento");
  const dias = (a, b) => Math.round((new Date(b.momento.slice(0, 10) + "T12:00") - new Date(a.momento.slice(0, 10) + "T12:00")) / 86400000);
  const figura = (a, lado) => {
    const img = h("img", { alt: a ? `${etiquetaTipo(a)} · ${a.zona || "sin zona"} · ${fecha(a.momento.slice(0, 10))}` : "" });
    if (a) imagen(a).then((u) => { img.src = u; }).catch((e) => avisa(e.message, true));
    return h("figure", { class: `foto-comparada ${lado}` }, a ? img : h("div", { class: "sin-foto" }, lado === "izq" ? "Falta la foto de antes" : "Falta la foto de después"),
      h("figcaption", {}, h("strong", {}, lado === "izq" ? "Antes" : "Después"), a ? h("span", { class: "tenue" }, `${fecha(a.momento.slice(0, 10))} · ${a.persona}`) : null));
  };
  const pinta = () => {
    const imagenes = fotos.filter((a) => a.mime.startsWith("image/") && a.tipo !== "documento");
    const zonas = [...new Set(imagenes.map((a) => a.zona || "Sin zona"))];
    if (!zonas.includes(zonaElegida)) zonaElegida = [...zonas].sort((a, b) => imagenes.filter((x) => (x.zona || "Sin zona") === b).length - imagenes.filter((x) => (x.zona || "Sin zona") === a).length)[0] || null;
    const deZona = imagenes.filter((a) => (a.zona || "Sin zona") === zonaElegida);
    if (!deZona.includes(izq)) izq = deZona.find((a) => a.tipo === "foto_antes") || deZona[0] || null;
    if (!deZona.includes(der)) der = [...deZona].reverse().find((a) => a.tipo === "foto_despues" && a !== izq) || null;
    const comparador = imagenes.length ? h("div", { class: "comparador" },
      zonas.length > 1 ? h("div", { class: "chips", role: "group", "aria-label": "Zona" }, zonas.map((z) => h("button", { type: "button", class: `chip${z === zonaElegida ? " activa" : ""}`, "aria-pressed": z === zonaElegida ? "true" : "false", onclick: () => { zonaElegida = z; izq = der = null; pinta(); } }, z,
        h("span", { class: "cuenta" }, String(imagenes.filter((a) => (a.zona || "Sin zona") === z).length))))) : null,
      h("div", { class: "lado-a-lado" }, figura(izq, "izq"),
        h("div", { class: "entre-fotos", "aria-hidden": izq && der ? null : "true" }, izq && der ? h("span", {}, plural(dias(izq, der), "día", "días")) : null),
        figura(der, "der")),
      deZona.length > 2 ? h("div", { class: "tira-fotos" }, h("span", { class: "tenue pequeno" }, "Toca una foto para ponerla a la izquierda o a la derecha:"),
        h("div", { class: "miniaturas" }, deZona.map((a) => {
          const mini = h("img", { alt: "" });
          imagen(a).then((u) => { mini.src = u; }).catch(() => {});
          return h("div", { class: `miniatura${a === izq || a === der ? " elegida" : ""}` }, mini, h("span", { class: "pequeno" }, `${etiquetaTipo(a)} · ${fecha(a.momento.slice(0, 10)).slice(0, 5)}`),
            h("div", { class: "botones-mini" }, h("button", { type: "button", class: "secundario pequeno", onclick: () => { izq = a; pinta(); } }, "Izq."), h("button", { type: "button", class: "secundario pequeno", onclick: () => { der = a; pinta(); } }, "Der.")));
        }))) : null)
      : h("div", { class: "vacio-grande" }, h("strong", {}, "Sin fotos todavía"), h("span", {}, clinicas ? "Haz la foto de la sonrisa o de la arcada antes de empezar; con la de después, aquí se ven lado a lado." : "Haz la foto de antes en la primera sesión; con la de después, aquí se ven lado a lado."));
    const documentos = fotos.filter((a) => a.tipo === "documento");
    cuerpo.replaceChildren(...limpia([comparador,
      documentos.length ? h("div", { class: "documentos-ficha" }, h("h3", {}, "Documentos"), documentos.map((a) => h("button", { type: "button", class: "enlace", onclick: intenta(async () => window.open(await imagen(a), "_blank", "noopener")) }, `Documento del ${fecha(a.momento.slice(0, 10))}${a.zona ? " · " + a.zona : ""}`))) : null]));
  };
  const zonasLista = h("datalist", { id: `zonas-${c.id}` });
  const form = h("form", { class: "form-foto" },
    h("div", { class: "fila" },
      h("label", {}, "Tipo", h("select", { name: "tipo" }, h("option", { value: "foto_antes" }, "Antes"), h("option", { value: "foto_despues" }, "Después"), h("option", { value: "documento" }, "Documento (PDF o imagen)"))),
      h("label", {}, "Zona", h("input", { name: "zona", maxlength: 60, list: zonasLista.id, placeholder: clinicas ? "sonrisa, arcada superior, radiografía…" : "rostro, axilas, piernas…" }), zonasLista)),
    h("label", {}, "Foto", h("input", { name: "archivo", type: "file", accept: "image/jpeg,image/png,image/webp,application/pdf", capture: "environment", required: true })),
    h("div", { class: "acciones" }, h("button", { type: "submit" }, "Guardar foto")));
  const permiso = h("div", { class: "falta-firma", hidden: true }, h("span", { class: "icono-firma", "aria-hidden": "true" }, "✍"),
    h("div", {}, h("strong", {}, "Falta la autorización para hacer fotos"), h("span", { class: "tenue pequeno" }, "Antes de la primera foto, el cliente firma «Fotos antes y después».")),
    h("button", { type: "button", class: "pequeno", onclick: intenta(() => firmarConsentimiento(c, "Fotos antes y después", () => abreFicha(c.id))) }, "Firmar ahora"));
  const plegable = h("details", { class: "nueva-formula" }, h("summary", {}, "Añadir foto"), permiso, form);
  form.addEventListener("submit", intenta(async (ev) => {
    ev.preventDefault();
    const archivo = form.elements.archivo.files[0];
    if (!archivo) throw new Error("Elige o haz una foto.");
    const contenido = await new Promise((ok, mal) => { const lector = new FileReader(); lector.onload = () => ok(String(lector.result).split(",")[1]); lector.onerror = mal; lector.readAsDataURL(archivo); });
    const datos = { tipo: valor(form, "tipo"), contenido_base64: contenido };
    if (valor(form, "zona")) datos.zona = valor(form, "zona");
    await api("POST", `/api/clientes/${c.id}/archivos`, datos);
    zonaElegida = datos.zona || "Sin zona"; izq = der = null;
    form.reset(); plegable.open = false; avisa("Foto guardada."); carga();
  }));
  const carga = intenta(async () => {
    fotos = (await api("GET", `/api/clientes/${c.id}/archivos`)).archivos;
    zonasLista.replaceChildren(...[...new Set([...(estado.cat.perfil.zonas_fotos || []), ...fotos.map((a) => a.zona).filter(Boolean)])].map((z) => h("option", { value: z })));
    if (tieneModulo("consentimientos") && estado.cat.perfil.consentimientos.includes("Fotos antes y después")) {
      const r = await api("GET", `/api/clientes/${c.id}/consentimientos`);
      autorizada = r.consentimientos.some((x) => x.plantilla === "Fotos antes y después" && !x.revocado_en);
      permiso.hidden = autorizada; form.hidden = !autorizada;
    }
    pinta();
  });
  carga();
  return h("div", { class: "tarjeta bloque-fotos ancha" }, h("h2", {}, clinicas ? "Fotos clínicas" : "Fotos antes y después"), cuerpo, plegable);
}

// ---------- dental: odontograma, plan de tratamiento, presupuesto firmado y lo hecho y pendiente (C4, B5) ----------
function esClinico() { return ["admin", "profesional"].includes(estado.yo.rol); }
let leyendaOdonto = null;
async function leyenda() { if (!leyendaOdonto) leyendaOdonto = await api("GET", "/api/odontograma/leyenda"); return leyendaOdonto; }

// Filas del odontograma como se ve al paciente de frente: su derecha (cuadrantes 1, 4, 5 y 8) a la izquierda.
const FILAS_PERMANENTES = [[18, 17, 16, 15, 14, 13, 12, 11, 21, 22, 23, 24, 25, 26, 27, 28], [48, 47, 46, 45, 44, 43, 42, 41, 31, 32, 33, 34, 35, 36, 37, 38]];
const FILAS_TEMPORALES = [[55, 54, 53, 52, 51, 61, 62, 63, 64, 65], [85, 84, 83, 82, 81, 71, 72, 73, 74, 75]];
// Hallazgos por tratar (rojo o ámbar) y trabajo ya hecho (acento). Abreviatura bajo la pieza: no depende del color.
const POR_TRATAR = ["caries", "extraer", "fractura"];
const CORTO_PIEZA = { ausente: "Aus.", extraer: "Extr.", endodoncia: "Endo", corona: "Cor.", implante: "Impl.", puente: "Pte.", fractura: "Fract." };
const SVG = "http://www.w3.org/2000/svg";
function s(tag, attrs, ...hijos) {
  const el = document.createElementNS(SVG, tag);
  for (const [k, v] of Object.entries(attrs || {})) if (v !== null && v !== undefined) el.setAttribute(k, v);
  for (const x of hijos) if (x) el.append(x);
  return el;
}
// Caras de la pieza vista desde fuera: arriba vestibular (superior) o lingual (inferior); mesial hacia la línea media.
function carasEnPantalla(n) {
  const derecha = [1, 4, 5, 8].includes(Math.floor(n / 10)), superior = [1, 2, 5, 6].includes(Math.floor(n / 10));
  return { arriba: superior ? "V" : "L", abajo: superior ? "L" : "V", izq: derecha ? "D" : "M", der: derecha ? "M" : "D" };
}
// Dibujo de una pieza: cinco caras que se pueden tocar y, encima, la marca del estado de la pieza entera.
function dibujoPieza(n, d, opciones = {}) {
  const pos = carasEnPantalla(n);
  const formas = { [pos.arriba]: "2,2 38,2 27,13 13,13", [pos.abajo]: "2,38 38,38 27,27 13,27", [pos.izq]: "2,2 13,13 13,27 2,38", [pos.der]: "38,2 27,13 27,27 38,38" };
  const svg = s("svg", { viewBox: "-2 -2 44 44", class: `diente ${d.estado ? "p-" + d.estado : ""}`, "aria-hidden": opciones.alPulsarCara ? null : "true" });
  const cara = (k, el) => {
    el.setAttribute("class", `cara-d ${d.caras[k] ? "c-" + d.caras[k] : ""}${opciones.elegida === k ? " elegida" : ""}`);
    if (opciones.alPulsarCara) {
      el.setAttribute("tabindex", "0"); el.setAttribute("role", "button");
      el.setAttribute("aria-label", `Cara ${opciones.nombreCara(k)}${d.caras[k] ? ": " + opciones.nombres[d.caras[k]] : ""}`);
      el.addEventListener("click", () => opciones.alPulsarCara(k));
      el.addEventListener("keydown", (ev) => { if (ev.key === "Enter" || ev.key === " ") { ev.preventDefault(); opciones.alPulsarCara(k); } });
    }
    return el;
  };
  for (const [k, puntos] of Object.entries(formas)) svg.append(cara(k, s("polygon", { points: puntos })));
  svg.append(cara("O", s("rect", { x: 13, y: 13, width: 14, height: 14 })));
  const e = d.estado;
  if (e === "ausente" || e === "extraer") { svg.append(s("line", { x1: 4, y1: 4, x2: 36, y2: 36, class: `marca m-${e}` }), s("line", { x1: 36, y1: 4, x2: 4, y2: 36, class: `marca m-${e}` })); }
  if (e === "corona") svg.append(s("circle", { cx: 20, cy: 20, r: 20.5, class: "marca m-corona" }));
  if (e === "implante") { svg.append(s("circle", { cx: 20, cy: 20, r: 20.5, class: "marca m-implante" })); for (const y of [14, 20, 26]) svg.append(s("line", { x1: 11, y1: y, x2: 29, y2: y, class: "marca m-implante" })); }
  if (e === "endodoncia") svg.append(s("line", { x1: 20, y1: -1, x2: 20, y2: 41, class: "marca m-endodoncia" }));
  if (e === "puente") svg.append(s("line", { x1: -2, y1: 20, x2: 42, y2: 20, class: "marca m-puente" }));
  if (e === "fractura") svg.append(s("polyline", { points: "6,8 16,18 12,22 24,32 34,34", class: "marca m-fractura" }));
  return svg;
}

function bloqueOdontograma(c) {
  let temporales = false, elegida = null, cara = "", datos = null, ley = null;
  const rejilla = h("div", { class: "odonto-rejilla" }, h("p", { class: "cargando" }, "Cargando…"));
  const panel = h("aside", { class: "odonto-panel" });
  const leyendaEl = h("div", { class: "odonto-leyenda" });
  const nombres = () => ({ ...ley.estados_pieza, ...ley.estados_cara });
  const nCara = (n, k) => (k ? nombreCara(n, k, ley) : "pieza entera");
  const pintaRejilla = () => {
    const filas = temporales ? FILAS_TEMPORALES : FILAS_PERMANENTES;
    const mitad = filas[0].length / 2;
    const fila = (lista, arriba) => h("div", { class: `odonto-arcada ${arriba ? "sup" : "inf"}`, style: `--mitad:${lista.length / 2}` }, lista.map((n, i) => {
      const d = datos.piezas[String(n)] || { estado: null, caras: {} };
      const hall = [d.estado, ...Object.values(d.caras)].filter(Boolean);
      const etiqueta = `Pieza ${n}` + (hall.length ? ": " + [...new Set(hall)].map((x) => nombres()[x] || x).join(", ") : ", sin hallazgos");
      return [i === mitad ? h("span", { class: "odonto-linea-media", "aria-hidden": "true" }) : null, h("button", { type: "button", class: `odonto-pieza${n === elegida ? " elegida" : ""}${hall.some((x) => POR_TRATAR.includes(x)) ? " por-tratar" : ""}`, "aria-label": etiqueta, "aria-pressed": n === elegida ? "true" : "false", title: etiqueta, onclick: () => { elegida = n; cara = ""; pintaTodo(); } },
        arriba ? h("span", { class: "num" }, String(n)) : null, dibujoPieza(n, d), arriba ? null : h("span", { class: "num" }, String(n)),
        h("span", { class: "corto" }, d.estado ? CORTO_PIEZA[d.estado] || "" : " "))];
    }));
    rejilla.replaceChildren(
      h("div", { class: "odonto-lados", "aria-hidden": "true" }, h("span", {}, "Derecha del paciente"), h("span", {}, "Izquierda del paciente")),
      h("div", { class: "odonto-arcadas" }, h("span", { class: "odonto-nombre-arcada" }, "Superior"), fila(filas[0], true), h("div", { class: "odonto-oclusal", "aria-hidden": "true" }), fila(filas[1], false), h("span", { class: "odonto-nombre-arcada" }, "Inferior")));
  };
  const pintaLeyenda = () => {
    const usados = {};
    for (const p of Object.values(datos.piezas)) { if (p.estado) usados[p.estado] = (usados[p.estado] || 0) + 1; for (const e of Object.values(p.caras)) usados[e] = (usados[e] || 0) + 1; }
    const muestra = (e, deCara) => h("li", { class: usados[e] ? "" : "sin-uso" }, h("span", { class: `muestra-d ${deCara ? "c-" + e : "p-" + e}`, "aria-hidden": "true" }), nombres()[e], usados[e] ? h("span", { class: "cuenta" }, String(usados[e])) : null);
    leyendaEl.replaceChildren(
      h("div", {}, h("h3", {}, "Por tratar"), h("ul", {}, muestra("caries", true), muestra("extraer"), muestra("fractura", true))),
      h("div", {}, h("h3", {}, "Tratado"), h("ul", {}, muestra("obturacion", true), muestra("sellador", true), muestra("endodoncia"), muestra("corona"), muestra("implante"), muestra("puente"))),
      h("div", {}, h("h3", {}, "Otros"), h("ul", {}, muestra("ausente"))));
  };
  const filaHist = (x, conPieza) => h("li", {}, h("span", { class: `muestra-d ${x.cara ? "c-" : "p-"}${x.estado}`, "aria-hidden": "true" }),
    h("span", { class: "texto-hist" }, h("strong", {}, (conPieza ? `${x.pieza} · ` : "") + (nombres()[x.estado] || x.estado)), h("span", { class: "tenue pequeno" }, [nCara(x.pieza, x.cara), fecha(x.momento.slice(0, 10)), x.persona, x.nota].filter(Boolean).join(" · "))));
  const pintaPanel = () => {
    if (!elegida) {
      const conHallazgo = Object.entries(datos.piezas);
      const porTratar = conHallazgo.filter(([, p]) => [p.estado, ...Object.values(p.caras)].some((x) => POR_TRATAR.includes(x))).length;
      const ausentes = conHallazgo.filter(([, p]) => p.estado === "ausente").length;
      panel.replaceChildren(...limpia([h("h3", {}, "Resumen"),
        h("div", { class: "odonto-cifras" }, h("div", {}, h("strong", { class: porTratar ? "rojo" : "" }, String(porTratar)), h("span", {}, "por tratar")), h("div", {}, h("strong", {}, String(conHallazgo.length - ausentes)), h("span", {}, "con trabajo o hallazgo")), h("div", {}, h("strong", {}, String(ausentes)), h("span", {}, "ausentes"))),
        h("p", { class: "tenue pequeno" }, "Toca una pieza para ver su historial" + (esClinico() ? " y anotar." : ".")),
        datos.historial.length ? [h("h3", {}, "Últimas anotaciones"), h("ul", { class: "odonto-hist" }, datos.historial.slice(0, 6).map((x) => filaHist(x, true)))] : h("div", { class: "vacio-grande" }, h("strong", {}, "Sin anotaciones todavía"), h("span", {}, "En la primera visita, toca cada pieza y apunta lo que veas."))]));
      return;
    }
    const d = datos.piezas[String(elegida)] || { estado: null, caras: {} };
    const hist = datos.historial.filter((x) => x.pieza === elegida);
    const estados = cara ? ley.estados_cara : ley.estados_pieza;
    const actual = cara ? d.caras[cara] || "sana" : d.estado || "sana";
    let elegido = actual;
    const nota = h("input", { maxlength: 300, placeholder: "Opcional: qué has visto o hecho", "aria-label": "Nota" });
    const chips = h("div", { class: "chips odonto-estados", role: "radiogroup", "aria-label": "Estado" }, Object.entries(estados).map(([k, v]) => h("button", { type: "button", role: "radio", "aria-checked": k === elegido ? "true" : "false", class: `chip${k === elegido ? " activa" : ""}`, onclick: (ev) => { elegido = k; for (const b of chips.children) { b.classList.toggle("activa", b === ev.currentTarget); b.setAttribute("aria-checked", b === ev.currentTarget ? "true" : "false"); } } }, h("span", { class: `muestra-d ${cara ? "c-" : "p-"}${k}`, "aria-hidden": "true" }), v)));
    const anotar = intenta(async () => {
      if (elegido === actual) throw new Error(`La ${cara ? "cara" : "pieza"} ya está como «${estados[elegido]}». Elige otro estado.`);
      const cuerpo = { pieza: elegida, cara, estado: elegido };
      if (nota.value.trim()) cuerpo.nota = nota.value.trim();
      await api("POST", `/api/clientes/${c.id}/odontograma`, cuerpo);
      avisa(`Pieza ${elegida}${cara ? ", cara " + nombreCara(elegida, cara, ley) : ""}: ${estados[elegido].toLowerCase()}.`);
      await carga();
    });
    const propuesta = (estado.cat.perfil.hallazgo_tratamiento || {})[actual];
    const servicioSugerido = propuesta ? estado.cat.servicios.find((x) => x.nombre === propuesta.servicio) : null;
    panel.replaceChildren(...limpia([
      h("div", { class: "odonto-cabecera-panel" }, h("h3", {}, `Pieza ${elegida}`), h("button", { type: "button", class: "secundario pequeno", onclick: () => { elegida = null; pintaTodo(); } }, "Ver resumen")),
      h("div", { class: "odonto-grande" }, dibujoPieza(elegida, d, { alPulsarCara: (k) => { cara = cara === k ? "" : k; pintaPanel(); }, elegida: cara, nombreCara: (k) => nombreCara(elegida, k, ley), nombres: nombres() }),
        h("div", {}, h("p", { class: "pequeno" }, "Toca una cara del dibujo o elige:"),
          h("div", { class: "chips caras-chips" }, h("button", { type: "button", class: `chip${cara ? "" : " activa"}`, "aria-pressed": cara ? "false" : "true", onclick: () => { cara = ""; pintaPanel(); } }, "Pieza entera"),
            Object.keys(ley.caras).map((k) => h("button", { type: "button", class: `chip${cara === k ? " activa" : ""}`, "aria-pressed": cara === k ? "true" : "false", title: nombreCara(elegida, k, ley), onclick: () => { cara = k; pintaPanel(); } }, k))),
          h("p", { class: "tenue pequeno" }, `${mayus(nCara(elegida, cara))}: ${(estados[actual] || actual).toLowerCase()}`))),
      esClinico() ? h("div", { class: "odonto-anotar" }, chips, nota,
        h("div", { class: "acciones" },
          servicioSugerido ? h("button", { type: "button", class: "secundario", onclick: intenta(() => anadirAlPlan(c, servicioSugerido, elegida, cara, propuesta.fase)) }, `Añadir «${servicioSugerido.nombre}» al plan`) : null,
          h("button", { type: "button", onclick: anotar }, "Anotar"))) : null,
      h("h3", {}, "Historial de la pieza"),
      hist.length ? h("ul", { class: "odonto-hist" }, hist.map((x) => filaHist(x, false))) : h("p", { class: "tenue" }, "Sin anotaciones en esta pieza.")]));
  };
  const pintaTodo = () => { pintaRejilla(); pintaLeyenda(); pintaPanel(); };
  const carga = intenta(async () => {
    [ley, datos] = await Promise.all([leyenda(), api("GET", `/api/clientes/${c.id}/odontograma`)]);
    pintaTodo();
  });
  estado.recargaOdonto = carga; // el plan lo refresca al marcar un tratamiento como hecho
  const botonDenticion = (t, valorT) => h("button", { type: "button", class: temporales === valorT ? "activa" : null, "aria-pressed": temporales === valorT ? "true" : "false", onclick: (ev) => { temporales = valorT; elegida = null; for (const b of ev.currentTarget.parentNode.children) { b.classList.toggle("activa", b === ev.currentTarget); b.setAttribute("aria-pressed", b === ev.currentTarget ? "true" : "false"); } pintaTodo(); } }, t);
  carga();
  return h("div", { class: "tarjeta ancha bloque-odonto" },
    h("div", { class: "cabecera-bloque" }, h("div", {}, h("h2", {}, "Odontograma"), h("p", { class: "tenue pequeno" }, "Numeración FDI, visto de frente.")),
      h("div", { class: "segmentado", role: "group", "aria-label": "Dentición" }, botonDenticion("Permanente", false), botonDenticion("Temporal", true))),
    h("div", { class: "odonto-cuerpo" }, h("div", { class: "odonto-izq" }, rejilla, leyendaEl), panel));
}

function nombreCara(n, k, ley) {
  if (k === "O" && n % 10 <= 3) return "incisal";
  if (k === "L" && [1, 2, 5, 6].includes(Math.floor(n / 10))) return "palatina";
  return ley.caras[k];
}

// Desde el odontograma: añade el tratamiento al borrador abierto o abre un plan nuevo con él.
async function anadirAlPlan(c, servicio, pieza, cara, fase) {
  const r = await api("GET", `/api/clientes/${c.id}/planes`);
  let plan = r.planes.find((p) => p.estado === "borrador");
  if (!plan) plan = await api("POST", `/api/clientes/${c.id}/planes`, { titulo: "Plan de tratamiento" });
  const p = await api("POST", `/api/planes/${plan.id}/lineas`, { servicio_id: servicio.id, pieza, cara: cara || "", fase: fase || 1 });
  avisa(`Añadido al plan «${p.titulo}»: ${servicio.nombre}, pieza ${pieza}.`);
  if (estado.recargaPlanes) estado.recargaPlanes();
}

const ESTADOS_PLAN = { borrador: "Borrador", presupuestado: "Por decidir", aceptado: "En tratamiento", rechazado: "Rechazado", terminado: "Terminado" };
const CLASE_PLAN = { borrador: "gris", presupuestado: "ambar", aceptado: "", rechazado: "gris", terminado: "verde" };
const ESTADOS_LINEA = { propuesta: "Propuesta", aceptada: "Pendiente", no_aceptada: "No aceptada", hecha: "Hecha" };
const CLASE_LINEA = { propuesta: "gris", aceptada: "ambar", no_aceptada: "gris", hecha: "verde" };

function barraProgreso(hecho, total, texto) {
  const pct = total ? Math.round((hecho / total) * 100) : 0;
  return h("div", { class: "progreso-plan" }, h("div", { class: "barra", role: "progressbar", "aria-valuenow": pct, "aria-valuemin": 0, "aria-valuemax": 100, "aria-label": texto }, h("span", { style: `width:${pct}%` })), h("span", { class: "tenue pequeno" }, texto));
}

function bloquePlanes(c) {
  const lista = h("div", {}, h("p", { class: "cargando" }, "Cargando…"));
  const abrir = (id) => intenta(async () => dialogoPlan(await api("GET", `/api/planes/${id}`), carga));
  const carga = intenta(async () => {
    const r = await api("GET", `/api/clientes/${c.id}/planes`);
    lista.replaceChildren(r.planes.length ? h("ul", { class: "lista-planes" }, r.planes.map((p) => {
      const aceptado = p.hecho_cent + p.pendiente_cent;
      return h("li", {}, h("button", { type: "button", class: "plan-fila", onclick: abrir(p.id) },
        h("span", { class: "plan-titulo" }, h("strong", {}, p.titulo), h("span", { class: "tenue pequeno" }, [p.presupuesto_numero, p.presupuestado_en ? fecha(p.presupuestado_en) : fecha(p.creado.slice(0, 10)), `${p.lineas} ${p.lineas === 1 ? "tratamiento" : "tratamientos"}`].filter(Boolean).join(" · "))),
        h("span", { class: `etiqueta ${CLASE_PLAN[p.estado]}` }, ESTADOS_PLAN[p.estado]),
        h("span", { class: "num" }, p.total_cent !== null ? euros(p.total_cent) : ""),
        ["aceptado", "terminado"].includes(p.estado) && aceptado ? barraProgreso(p.hecho_cent, aceptado, p.pendiente_cent ? `Hecho ${euros(p.hecho_cent)} de ${euros(aceptado)}` : "Todo hecho") : null,
        p.firmado_en ? h("span", { class: "tenue pequeno firma-plan" }, `✍ Aceptado y firmado el ${fecha(p.firmado_en.slice(0, 10))}`) : null));
    })) : h("div", { class: "vacio-grande" }, h("strong", {}, "Sin planes de tratamiento"), h("span", {}, "Tras la revisión, crea el plan: se llena solo con lo que hay por tratar en el odontograma.")));
  });
  estado.recargaPlanes = carga;
  carga();
  return h("div", { class: "tarjeta" }, h("div", { class: "cabecera-bloque" }, h("h2", {}, "Planes y presupuestos"),
    esClinico() ? h("button", { type: "button", class: "pequeno", onclick: () => dialogoNuevoPlan(c, carga) }, "Nuevo plan") : null), lista);
}

function dialogoNuevoPlan(c, alCrear) {
  const form = h("form", {},
    h("h2", {}, "Nuevo plan de tratamiento"),
    h("label", {}, "Título", h("input", { name: "titulo", value: "Plan de tratamiento", maxlength: 120, required: true })),
    h("label", { class: "casilla" }, h("input", { type: "checkbox", name: "hallazgos", checked: true }), "Empezar con lo que hay por tratar en el odontograma (caries, piezas para extraer, fracturas)"),
    h("div", { class: "acciones" }, h("button", { type: "button", class: "secundario", onclick: cierraDialogo }, "Cancelar"), h("button", { type: "submit" }, "Crear plan")));
  form.addEventListener("submit", intenta(async (ev) => {
    ev.preventDefault();
    let p = await api("POST", `/api/clientes/${c.id}/planes`, { titulo: valor(form, "titulo") });
    if (form.elements.hallazgos.checked) {
      const r = await api("POST", `/api/planes/${p.id}/desde_odontograma`, {});
      p = r.plan;
      avisa(r.anadidas ? `Plan creado con ${plural(r.anadidas, "tratamiento", "tratamientos")} del odontograma.` : "Plan creado. El odontograma no tiene nada por tratar: añade los tratamientos a mano.");
    } else avisa("Plan creado.");
    alCrear(); dialogoPlan(p, alCrear);
  }));
  abreDialogo(form);
}

function piezaTexto(l) { return l.pieza ? `${l.pieza}${l.cara ? " · " + l.cara : ""}` : "—"; }

function dialogoPlan(p, alCambiar) {
  const cat = estado.cat;
  const recarga = (nuevo) => { alCambiar(); if (estado.recargaOdonto) estado.recargaOdonto(); if (estado.recargaTratamientos) estado.recargaTratamientos(); dialogoPlan(nuevo, alCambiar); };
  const borrador = p.estado === "borrador";
  const filas = [];
  for (const fase of p.fases) {
    const deFase = p.lineas.filter((x) => x.fase === fase);
    filas.push(h("tr", { class: "fila-fase" }, h("th", { colspan: 5 }, `Fase ${fase}`, h("span", { class: "tenue" }, ` · ${euros(deFase.reduce((t, l) => t + l.precio_cent, 0))}`))));
    for (const l of deFase) {
      const accion = [];
      if (borrador && esClinico()) accion.push(h("button", { type: "button", class: "secundario pequeno", "aria-label": `Quitar ${l.descripcion}`, onclick: intenta(async () => {
        if (!(await confirma(`¿Quitar «${l.descripcion}» del plan?`, [`${l.pieza ? `Pieza ${l.pieza} · ` : ""}${euros(l.precio_cent)}.`, "El plan sigue en borrador: lo puedes volver a añadir desde el odontograma."], "Quitar del plan", true))) return;
        recarga(await api("DELETE", `/api/planes/lineas/${l.id}`)); avisa("Tratamiento quitado del plan.");
      }) }, "Quitar"));
      if (l.estado === "aceptada" && esClinico()) accion.push(h("button", { type: "button", class: "pequeno", onclick: () => dialogoHecha(p, l, recarga, alCambiar) }, "Hecho"));
      filas.push(h("tr", {},
        h("td", {}, h("strong", {}, l.descripcion.split(" · pieza")[0]), l.exento_iva ? null : h("span", { class: "etiqueta gris" }, "con IVA")),
        h("td", { class: "num" }, piezaTexto(l)),
        h("td", {}, borrador ? "" : h("span", { class: `etiqueta ${CLASE_LINEA[l.estado]}` }, ESTADOS_LINEA[l.estado]), l.hecha_en ? h("span", { class: "tenue pequeno" }, ` ${fecha(l.hecha_en.slice(0, 10))}`) : null),
        h("td", { class: "num" }, euros(l.precio_cent)),
        h("td", { class: "acciones-fila no-imprimir" }, accion)));
    }
  }
  const sm = p.sumas_cent;
  const resumen = h("dl", { class: "totales-factura totales-plan" },
    h("dt", {}, "Exento de IVA"), h("dd", {}, euros(sm.exento_iva)),
    sm.con_iva ? [h("dt", {}, "Con IVA incluido"), h("dd", {}, euros(sm.con_iva))] : null,
    !borrador && p.estado !== "presupuestado" ? [h("dt", {}, "Aceptado"), h("dd", {}, euros(sm.aceptado)), h("dt", {}, "Hecho"), h("dd", {}, euros(sm.hecho)), h("dt", {}, "Pendiente"), h("dd", {}, euros(sm.pendiente))] : null,
    h("dt", { class: "total" }, "Total"), h("dd", { class: "total" }, euros(sm.total)));
  let formLinea = null;
  if (borrador && esClinico()) {
    formLinea = h("details", { class: "nueva-formula", open: !p.lineas.length || null }, h("summary", {}, "Añadir un tratamiento a mano"), h("form", {},
      h("div", { class: "fila" },
        h("label", {}, "Tratamiento", h("select", { name: "servicio_id" }, cat.servicios.map((x) => h("option", { value: x.id }, `${x.nombre} · ${euros(x.precio_cent)}${x.exento_iva ? "" : " · con IVA"}`)))),
        h("label", {}, "Fase", h("input", { name: "fase", type: "number", min: 1, max: 20, value: p.fases.length ? Math.max(...p.fases) : 1 }))),
      h("div", { class: "fila" },
        h("label", {}, "Pieza (FDI)", h("input", { name: "pieza", type: "number", min: 11, max: 85, placeholder: "Opcional" })),
        h("label", {}, "Cara", h("select", { name: "cara" }, [["", "Pieza entera"], ["O", "O · oclusal o incisal"], ["M", "M · mesial"], ["D", "D · distal"], ["V", "V · vestibular"], ["L", "L · lingual o palatina"]].map(([k, t]) => h("option", { value: k }, t)))),
        h("label", {}, "Precio (€)", h("input", { name: "precio", inputmode: "decimal", placeholder: "El del servicio" }))),
      h("div", { class: "acciones" }, h("button", { type: "submit", class: "secundario" }, "Añadir al plan"))));
    const f = formLinea.querySelector("form");
    f.addEventListener("submit", intenta(async (ev) => {
      ev.preventDefault();
      const datos = { servicio_id: Number(valor(f, "servicio_id")), fase: Number(valor(f, "fase") || 1), cara: valor(f, "cara") };
      if (valor(f, "pieza")) datos.pieza = Number(valor(f, "pieza"));
      if (datos.cara && !datos.pieza) throw new Error("Para elegir una cara, indica la pieza.");
      if (valor(f, "precio")) { datos.precio_cent = aCent(valor(f, "precio")); if (Number.isNaN(datos.precio_cent)) throw new Error("El precio no es válido: escribe, por ejemplo, 60 o 60,50."); }
      recarga(await api("POST", `/api/planes/${p.id}/lineas`, datos));
      avisa("Tratamiento añadido.");
    }));
  }
  const acciones = [h("button", { type: "button", class: "secundario", onclick: cierraDialogo }, "Cerrar")];
  if (borrador && esClinico()) acciones.unshift(h("button", { type: "button", class: "secundario", onclick: intenta(async () => {
    const r = await api("POST", `/api/planes/${p.id}/desde_odontograma`, {});
    avisa(r.anadidas ? `Añadidos ${plural(r.anadidas, "tratamiento", "tratamientos")} del odontograma.` : "No hay nada nuevo por tratar en el odontograma.");
    recarga(r.plan);
  }) }, "Traer lo del odontograma"));
  if (borrador && p.lineas.length) acciones.push(h("button", { type: "button", onclick: intenta(async () => {
    const ok = await confirma("¿Crear el presupuesto?", [`Recibe número y es válido 30 días. Total: ${euros(sm.total)}.`, "Desde ese momento los tratamientos y los precios no cambian; si hay que cambiar algo, se hace un plan nuevo.", "Después lo imprimes o lo firma el paciente en la tablet."], "Crear presupuesto");
    if (!ok) return dialogoPlan(p, alCambiar);
    const nuevo = await api("POST", `/api/planes/${p.id}/presentar`, { huella_vista: p.huella }).catch(async (e) => { if (e.cambiado) recarga(await api("GET", `/api/planes/${p.id}`)); throw e; });
    alCambiar(); avisa(`Presupuesto ${nuevo.presupuesto_numero} creado.`);
    verPresupuesto(await api("GET", `/api/planes/${p.id}/documento`), alCambiar);
  }) }, "Crear presupuesto"));
  if (!borrador) acciones.splice(acciones.length - 1, 0, h("button", { type: "button", class: "secundario", onclick: intenta(async () => verPresupuesto(await api("GET", `/api/planes/${p.id}/documento`), alCambiar)) }, "Ver presupuesto"));
  if (p.estado === "presupuestado") {
    acciones.unshift(h("button", { type: "button", class: "peligro", onclick: intenta(async () => {
      const ok = await confirma(`¿El paciente rechaza el presupuesto ${p.presupuesto_numero}?`, ["El plan queda como rechazado y no se puede aceptar después.", "Si cambia de idea, se hace un plan nuevo."], "Rechazado", true);
      if (!ok) return dialogoPlan(p, alCambiar);
      recarga(await api("POST", `/api/planes/${p.id}/decidir`, { rechazar: true })); avisa("Presupuesto rechazado.");
    }) }, "Rechaza"));
    acciones.push(h("button", { type: "button", onclick: () => dialogoAceptar(p, alCambiar) }, "Aceptar y firmar"));
  }
  const cabecera = h("div", { class: "cabecera-plan" },
    h("div", {}, h("h2", {}, p.titulo), h("p", { class: "tenue" }, p.presupuesto_numero ? `Presupuesto ${p.presupuesto_numero} del ${fecha(p.presupuestado_en.slice(0, 10))} · válido hasta el ${fecha(p.valido_hasta)}` : "Borrador: añade, quita y ordena por fases. Al crear el presupuesto ya no cambia.")),
    h("span", { class: `etiqueta ${CLASE_PLAN[p.estado]}` }, ESTADOS_PLAN[p.estado]));
  abreDialogo(h("div", { class: "dialogo-plan" }, cabecera,
    p.firmado ? h("p", { class: "aviso-ok" }, `✍ Aceptado y firmado por el paciente el ${fechaHora(p.firmado.firmado_en)} · recogió ${p.firmado.persona}`) : null,
    p.lineas.length ? h("table", { class: "tabla-plan" }, h("thead", {}, h("tr", {}, h("th", {}, "Tratamiento"), h("th", { class: "num" }, "Pieza"), h("th", {}, borrador ? "" : "Estado"), h("th", { class: "num" }, "Importe"), h("th", { class: "no-imprimir" }, ""))), h("tbody", {}, filas)) : h("div", { class: "vacio-grande" }, h("strong", {}, "El plan está vacío"), h("span", {}, "Trae lo que hay por tratar en el odontograma o añade tratamientos a mano.")),
    p.lineas.length ? resumen : null,
    borrador && cat.perfil.nota_iva ? h("p", { class: "tenue pequeno" }, cat.perfil.nota_iva) : null,
    formLinea, h("div", { class: "acciones" }, acciones)));
}

// Firma de aceptación en la tablet: el paciente marca lo que acepta y firma con el dedo.
function dialogoAceptar(p, alCambiar) {
  const marcadas = new Set(p.lineas.map((l) => l.id));
  const total = h("strong", {});
  const ponTotal = () => { total.textContent = euros(p.lineas.filter((l) => marcadas.has(l.id)).reduce((t, l) => t + l.precio_cent, 0)); };
  ponTotal();
  const zona = lienzoFirma();
  // Un menor de 16 años no firma él: se escribe quién firma en su nombre.
  const quien = h("input", { maxlength: 120, autocomplete: "off", placeholder: "Nombre y apellidos" });
  const es = h("select", {}, ["Madre", "Padre", "Tutor o tutora legal"].map((x) => h("option", { value: x }, x)));
  const menor = p.firman_otros ? h("div", { class: "bloque-menores" }, h("p", { class: "alerta suave" }, "El paciente es menor de 16 años: firma en su nombre su madre, su padre o su tutor. Propuesta sin revisión legal."),
    h("div", { class: "fila" }, h("label", {}, "Quien firma", quien), h("label", {}, "Es", es))) : null;
  const filas = p.lineas.map((l) => h("label", { class: "casilla linea-aceptar" },
    h("input", { type: "checkbox", checked: true, onchange: (ev) => { if (ev.target.checked) marcadas.add(l.id); else marcadas.delete(l.id); ponTotal(); } }),
    h("span", {}, h("strong", {}, l.descripcion.split(" · pieza")[0]), h("span", { class: "tenue pequeno" }, ` Fase ${l.fase}${l.pieza ? " · pieza " + piezaTexto(l) : ""}`)),
    h("span", { class: "num" }, euros(l.precio_cent))));
  abreDialogo(h("div", { class: "dialogo-plan" },
    h("h2", {}, `Aceptar el presupuesto ${p.presupuesto_numero}`),
    h("p", { class: "tenue" }, "El paciente marca lo que acepta. Lo que no marque queda en el plan como «No aceptada»."),
    h("div", { class: "lista-aceptar" }, filas),
    h("p", { class: "total-aceptar" }, "Acepta ", total, ` de ${euros(p.sumas_cent.total)} presupuestados`),
    menor, zona,
    h("p", { class: "tenue pequeno" }, `Al guardar se apuntan la fecha, la hora y quién lo recoge (${estado.yo.nombre}). Presupuesto orientativo: no es factura.`),
    h("div", { class: "acciones" },
      h("button", { type: "button", class: "secundario", onclick: () => zona.lienzo.borrar() }, "Borrar firma"),
      h("button", { type: "button", class: "secundario", onclick: () => dialogoPlan(p, alCambiar) }, "Volver"),
      h("button", { type: "button", onclick: intenta(async () => {
        if (!marcadas.size) throw new Error("Marca al menos un tratamiento. Si no acepta ninguno, vuelve y pulsa «Rechaza».");
        if (menor && quien.value.trim().length < 3) { quien.focus(); throw new Error("Escribe el nombre y apellidos de quien firma."); }
        if (zona.lienzo.trazos < 5) throw new Error(menor ? "Falta la firma." : "Falta la firma del paciente.");
        const todas = marcadas.size === p.lineas.length;
        await api("POST", `/api/planes/${p.id}/aceptar_firmado`, { aceptadas: todas ? null : [...marcadas], firma_png_base64: zona.lienzo.toDataURL("image/png"),
          representante: menor ? { nombre: quien.value.trim(), relacion: es.value } : null });
        alCambiar(); if (estado.recargaTratamientos) estado.recargaTratamientos();
        avisa("Presupuesto aceptado y firmado.");
        verPresupuesto(await api("GET", `/api/planes/${p.id}/documento`), alCambiar);
      }) }, "Guardar firmado"))));
}

// Presupuesto para el paciente: hoja A4 imprimible, con la firma de aceptación si la hay.
function verPresupuesto(doc, alCambiar) {
  const centro = doc.centro, cl = doc.cliente, a = doc.aceptacion;
  const decidido = !["borrador", "presupuestado"].includes(doc.estado);
  const filas = [];
  for (const fase of doc.fases) {
    const deFase = doc.lineas.filter((x) => x.fase === fase);
    filas.push(h("tr", { class: "fila-fase" }, h("th", { colspan: decidido ? 4 : 3 }, `Fase ${fase}`)));
    for (const l of deFase) filas.push(h("tr", {},
      h("td", {}, l.descripcion.split(" · pieza")[0], l.exento_iva ? h("span", { class: "tenue" }, " · exento") : h("span", { class: "tenue" }, " · IVA incluido")),
      h("td", { class: "num" }, piezaTexto(l)),
      decidido ? h("td", {}, l.estado === "no_aceptada" ? "No aceptado" : l.estado === "hecha" ? "Hecho" : "Aceptado") : null,
      h("td", { class: "num" }, euros(l.precio_cent))));
  }
  const sm = doc.sumas_cent;
  const totales = h("dl", { class: "totales-factura" },
    h("dt", {}, "Exento de IVA"), h("dd", {}, euros(sm.exento_iva)),
    sm.con_iva ? [h("dt", {}, "Con IVA incluido"), h("dd", {}, euros(sm.con_iva))] : null,
    h("dt", { class: "total" }, "Total del presupuesto"), h("dd", { class: "total" }, euros(sm.total)),
    decidido && doc.estado !== "rechazado" ? [h("dt", {}, "Aceptado por el paciente"), h("dd", {}, euros(sm.aceptado))] : null);
  const firma = a
    ? h("section", { class: "firma-doc" },
      h("div", {}, h("span", { class: "tenue" }, "Firma del paciente"), h("img", { src: a.firma, alt: "Firma del paciente" })),
      h("p", {}, `Aceptado y firmado en el centro el ${fechaHora(a.firmado_en)}. Lo recogió ${a.persona}.`),
      h("p", { class: a.integro ? "aviso-ok" : "alerta" }, a.integro ? "✓ Comprobado: el documento y la firma no han cambiado desde que se firmó." : "⚠ El documento o la firma no coinciden con lo que se firmó. Avisa a dirección."))
    : doc.estado === "presupuestado" ? h("section", { class: "firma-papel" },
      h("div", {}, h("span", { class: "tenue" }, "Firma del paciente (acepta lo marcado)"), h("div", { class: "hueco-firma" })),
      h("div", {}, h("span", { class: "tenue" }, "Fecha"), h("div", { class: "hueco-firma corto" })))
      : doc.estado === "rechazado" ? h("p", { class: "nota-factura" }, `El paciente no aceptó este presupuesto (${fecha(doc.decidido_en)}).`) : null;
  const acciones = [h("button", { type: "button", class: "secundario", onclick: () => window.print() }, "Imprimir o guardar como PDF")];
  if (doc.estado === "presupuestado") acciones.push(h("button", { type: "button", class: "secundario", onclick: intenta(async () => dialogoPlan(await api("GET", `/api/planes/${doc.id}`), alCambiar || (() => {}))) }, "Volver al plan"),
    h("button", { type: "button", onclick: intenta(async () => dialogoAceptar(await api("GET", `/api/planes/${doc.id}`), alCambiar || (() => {}))) }, "Aceptar y firmar en la tablet"));
  else acciones.push(h("button", { type: "button", onclick: cierraDialogo }, "Cerrar"));
  abreDialogo(h("article", { class: "documento-factura documento-presupuesto" },
    h("div", { class: "cabecera-doc" },
      h("div", { class: "emisor" }, h("strong", {}, centro.nombre), centro.nif ? h("span", {}, "NIF " + centro.nif) : null, centro.direccion ? h("span", {}, centro.direccion) : null, centro.telefono ? h("span", {}, "Tel. " + centro.telefono) : null),
      h("div", { class: "titulo-factura" }, h("span", { class: "tenue" }, "Presupuesto"), h("strong", {}, doc.presupuesto_numero), h("span", {}, "Fecha " + fecha(doc.presupuestado_en.slice(0, 10))), h("span", {}, "Válido hasta el " + fecha(doc.valido_hasta)))),
    h("section", { class: "destinatario" }, h("span", { class: "tenue" }, "Paciente"), h("strong", {}, `${cl.nombre} ${cl.apellidos || ""}`.trim()), h("span", {}, `Ficha ${cl.id}${cl.telefono ? " · " + cl.telefono : ""}`),
      doc.profesional ? h("span", {}, `Plan de ${doc.profesional}: ${doc.titulo}`) : null),
    h("table", { class: "lineas-factura" }, h("thead", {}, h("tr", {}, h("th", {}, "Tratamiento"), h("th", { class: "num" }, "Pieza"), decidido ? h("th", {}, "Estado") : null, h("th", { class: "num" }, "Importe"))), h("tbody", {}, filas)),
    totales,
    h("p", { class: "nota-factura" }, "Presupuesto orientativo. No es factura: cada tratamiento se factura al hacerlo. Si durante el tratamiento hiciera falta algo distinto, se explica y se presupuesta antes."),
    firma),
  h("div", { class: "acciones no-imprimir" }, acciones));
}

function dialogoHecha(p, l, recarga, alCambiar) {
  const sel = h("select", {}, h("option", { value: "" }, "No anotar"));
  const servicio = estado.cat.servicios.find((x) => x.id === l.servicio_id);
  const sugerido = { Empaste: "obturacion", "Extracción simple": "ausente", Corona: "corona", Endodoncia: "endodoncia", Implante: "implante" }[servicio ? servicio.nombre : ""];
  leyenda().then((ley) => {
    // Un empaste de varias caras es una línea sin cara: se anota en las caras que tenían caries.
    const lista = l.cara ? ley.estados_cara : sugerido === "obturacion" ? { obturacion: ley.estados_cara.obturacion, ...ley.estados_pieza } : ley.estados_pieza;
    sel.append(...Object.entries(lista).map(([k, v]) => h("option", { value: k, selected: k === sugerido }, v)));
  }).catch((e) => avisa(e.message, true));
  abreDialogo(h("h2", {}, `Hecho: ${l.descripcion}`),
    l.pieza ? h("label", {}, `Cómo queda en el odontograma (pieza ${piezaTexto(l)})`, sel) : h("p", { class: "tenue" }, "Sin pieza: no se anota en el odontograma."),
    h("p", { class: "tenue pequeno" }, `Se apunta hoy, a tu nombre (${estado.yo.nombre}).`),
    h("div", { class: "acciones" },
      h("button", { type: "button", class: "secundario", onclick: () => dialogoPlan(p, alCambiar) }, "Volver"),
      h("button", { type: "button", onclick: intenta(async () => {
        const datos = {};
        if (l.pieza && sel.value) datos.estado_odontograma = sel.value;
        recarga(await api("POST", `/api/planes/lineas/${l.id}/hecha`, datos));
        avisa("Tratamiento marcado como hecho. Queda en la ficha, en «Hecho sin cobrar», para cobrarlo con un toque.");
      }) }, "Marcar hecho")));
}

// Lleva a la caja los tratamientos hechos, cada uno con su línea del plan y el precio del presupuesto aceptado.
function cobrarTratamientos(c, lineas) {
  estado.caja = lineas.map((l) => ({ tipo: "servicio", ref_id: l.servicio_id, cantidad: 1, plan_linea_id: l.id,
    descripcion: l.descripcion, precio_cent: l.precio_cent }));
  estado.clienteCaja = { id: c.id, nombre: `${c.nombre} ${c.apellidos || ""}`.trim() };
  estado.datosFiscalesCaja = null; estado.pestanaCaja = "cobrar";
  muestra("caja");
}

// Lo pendiente y lo hecho del paciente, de todos sus planes.
function bloqueTratamientos(c) {
  const cuerpo = h("div", {}, h("p", { class: "cargando" }, "Cargando…"));
  const carga = intenta(async () => {
    const r = await api("GET", `/api/clientes/${c.id}/tratamientos`);
    const fila = (l, hecho) => h("li", { class: hecho ? "hecho" : "" },
      h("span", { class: `marca-trat ${hecho ? "ok" : ""}`, "aria-hidden": "true" }, hecho ? "✓" : ""),
      h("span", { class: "texto-trat" }, h("strong", {}, l.descripcion.split(" · pieza")[0] + (l.pieza ? ` · ${piezaTexto(l)}` : "")),
        h("span", { class: "tenue pequeno" }, hecho ? [fecha(l.hecha_en.slice(0, 10)), l.hecha_por, l.presupuesto_numero].filter(Boolean).join(" · ") : [`Fase ${l.fase}`, l.presupuesto_numero].filter(Boolean).join(" · "))),
      hecho ? h("span", { class: "cobro-trat" }, h("span", { class: "num" }, euros(l.cobrado_ticket ? l.cobrado_cent : l.precio_cent)),
        l.cobrado_ticket ? h("span", { class: "pastilla ok", title: `Cobrado en el ticket ${l.cobrado_ticket}` }, "✓ Cobrado")
          : h("button", { type: "button", class: "pequeno secundario", onclick: () => cobrarTratamientos(c, [l]) }, "Cobrar"))
        : h("span", { class: "num" }, euros(l.precio_cent)),
      !hecho && esClinico() ? h("button", { type: "button", class: "pequeno secundario", onclick: intenta(async () => { const p = await api("GET", `/api/planes/${l.plan_id}`); dialogoHecha(p, p.lineas.find((x) => x.id === l.id), (nuevo) => { carga(); if (estado.recargaPlanes) estado.recargaPlanes(); if (estado.recargaOdonto) estado.recargaOdonto(); dialogoPlan(nuevo, () => { if (estado.recargaPlanes) estado.recargaPlanes(); }); }, () => {}); }) }, "Hecho") : null);
    const total = r.pendiente_cent + r.hecho_cent;
    const sinCobrar = r.hechos.filter((l) => !l.cobrado_ticket);
    cuerpo.replaceChildren(...limpia([
      total ? barraProgreso(r.hecho_cent, total, `Hecho ${euros(r.hecho_cent)} · pendiente ${euros(r.pendiente_cent)}`) : null,
      // Lo hecho que aún no ha pasado por caja (idea 4 del 04/12), con su precio del presupuesto.
      sinCobrar.length ? h("div", { class: "cobrar-hecho" },
        h("span", {}, h("strong", {}, `Hecho sin cobrar: ${euros(r.hecho_sin_cobrar_cent)}`), h("span", { class: "tenue pequeno" }, ` · ${plural(sinCobrar.length, "tratamiento", "tratamientos")}`)),
        h("button", { type: "button", class: "pequeno", onclick: () => cobrarTratamientos(c, sinCobrar) }, "Cobrar lo hecho")) : null,
      h("h3", {}, "Pendiente", h("span", { class: "cuenta" }, String(r.pendientes.length))),
      r.pendientes.length ? h("ul", { class: "lista-trat" }, r.pendientes.map((l) => fila(l, false))) : h("p", { class: "tenue" }, r.hechos.length ? "Nada pendiente: todo lo aceptado está hecho." : "Nada aceptado todavía. Lo pendiente sale aquí cuando el paciente acepta un presupuesto."),
      r.hechos.length ? [h("h3", {}, "Hecho", h("span", { class: "cuenta" }, String(r.hechos.length))), h("ul", { class: "lista-trat" }, r.hechos.map((l) => fila(l, true)))] : null]));
  });
  estado.recargaTratamientos = carga;
  carga();
  return h("div", { class: "tarjeta bloque-trat" }, h("h2", {}, "Tratamientos: pendiente y hecho"), cuerpo);
}

// ---------- historia clínica común (fisio; después psicología y nutrición) y ejercicios para casa (C5) ----------
function svg(tag, attrs, ...hijos) {
  const el = document.createElementNS("http://www.w3.org/2000/svg", tag);
  for (const [k, v] of Object.entries(attrs || {})) if (v !== null && v !== undefined && v !== false) el.setAttribute(k, v);
  for (const hijo of hijos.flat(Infinity)) if (hijo !== null && hijo !== undefined && hijo !== false) el.append(hijo instanceof Node ? hijo : document.createTextNode(String(hijo)));
  return el;
}
function nivelDolor(n) { return n >= 7 ? "mal" : n >= 4 ? "en" : "ok"; }
function pastillaDolor(n) { return h("span", { class: `pastilla dolor ${nivelDolor(n)}`, title: "Escala de dolor de 0 (nada) a 10 (el peor imaginable)" }, `Dolor ${n}/10`); }

// Gráfica de la escala de dolor: una medida por sesión, de la más antigua a la más reciente. El texto de arriba
// dice lo mismo que la línea, para no depender de verla.
function graficaDolor(serie) {
  if (!serie.length) return h("div", { class: "vacio-grande" }, h("strong", {}, "Sin medidas de dolor"), h("span", {}, "Al escribir la nota de cada sesión, marca el dolor de 0 a 10: aquí verás cómo evoluciona."));
  const W = 1000, H = 220, iz = 34, de = 14, ar = 14, ab = 30;
  const x = (i) => serie.length === 1 ? (iz + W - de) / 2 : iz + (i * (W - iz - de)) / (serie.length - 1);
  const y = (v) => ar + ((10 - v) * (H - ar - ab)) / 10;
  const primero = serie[0], ultimo = serie[serie.length - 1];
  const dif = ultimo.dolor - primero.dolor;
  const resumen = serie.length === 1 ? `Una medida: ${ultimo.dolor} de 10 (${fecha(ultimo.fecha.slice(0, 10))}).`
    : `De ${primero.dolor} a ${ultimo.dolor} en ${serie.length} sesiones` + (dif < 0 ? ` (${Math.abs(dif)} ${Math.abs(dif) === 1 ? "punto" : "puntos"} menos).` : dif > 0 ? ` (${dif} ${dif === 1 ? "punto" : "puntos"} más).` : " (igual).");
  const marcas = [0, 5, 10].map((v) => [svg("line", { x1: iz, x2: W - de, y1: y(v), y2: y(v), class: "rejilla" }), svg("text", { x: iz - 8, y: y(v) + 4, class: "eje", "text-anchor": "end" }, String(v))]);
  const linea = serie.map((p, i) => `${i ? "L" : "M"}${x(i).toFixed(1)},${y(p.dolor).toFixed(1)}`).join(" ");
  const area = `${linea} L${x(serie.length - 1).toFixed(1)},${y(0)} L${x(0).toFixed(1)},${y(0)} Z`;
  const puntos = serie.map((p, i) => svg("circle", { cx: x(i), cy: y(p.dolor), r: i === serie.length - 1 ? 5.5 : 4, class: `punto ${nivelDolor(p.dolor)}` },
    svg("title", {}, `${fecha(p.fecha.slice(0, 10))}: dolor ${p.dolor} de 10${p.zona ? ` · ${p.zona}` : ""}`)));
  const fechas = [svg("text", { x: x(0), y: H - 8, class: "eje", "text-anchor": serie.length === 1 ? "middle" : "start" }, fecha(primero.fecha.slice(0, 10)))];
  if (serie.length > 1) fechas.push(svg("text", { x: x(serie.length - 1), y: H - 8, class: "eje", "text-anchor": "end" }, fecha(ultimo.fecha.slice(0, 10))));
  return h("figure", { class: "grafica-dolor" },
    h("figcaption", {}, h("span", { class: `cifra-dolor ${nivelDolor(ultimo.dolor)}` }, String(ultimo.dolor), h("small", {}, "/10")), h("span", {}, h("strong", {}, "Dolor en la última sesión"), h("span", { class: "tenue pequeno" }, resumen))),
    svg("svg", { viewBox: `0 0 ${W} ${H}`, role: "img", "aria-label": `Escala de dolor por sesión. ${resumen}` },
      marcas, svg("path", { d: area, class: "area" }), svg("path", { d: linea, class: "linea" }), puntos, fechas));
}

function bloqueHistoria(c) {
  const cuerpo = h("div", {}, h("p", { class: "cargando" }, "Cargando…"));
  const carga = intenta(async () => {
    const r = await api("GET", `${c.base || `/api/clientes/${c.id}`}/historia`);
    const a = r.actual;
    if (!a) {
      cuerpo.replaceChildren(h("div", { class: "vacio-grande" }, h("strong", {}, "Sin valoración inicial"),
        h("span", {}, "Motivo de consulta, antecedentes, alergias, medicación y lo que encuentras al explorar. Las alergias y la medicación saldrán como aviso en cada cita."),
        h("button", { type: "button", onclick: () => dialogoHistoria(c, r, carga) }, "Hacer la valoración")));
      return;
    }
    const filas = r.campos.filter((cp) => a[cp.clave]).map((cp) => [h("dt", {}, cp.etiqueta),
      h("dd", { class: ["alergias", "medicacion"].includes(cp.clave) && !/^(ninguna|no|-)/i.test(a[cp.clave]) ? "dato-alerta" : null }, a[cp.clave])]);
    const vacios = r.campos.filter((cp) => !a[cp.clave]).map((cp) => cp.etiqueta.toLowerCase());
    cuerpo.replaceChildren(...limpia([
      h("p", { class: "tenue pequeno" }, `Versión ${a.version} · ${fechaHora(a.momento)} · ${a.persona}`),
      h("dl", { class: "historia" }, filas),
      vacios.length ? h("p", { class: "tenue pequeno" }, `Sin rellenar: ${vacios.join(", ")}.`) : null,
      h("div", { class: "acciones-fila" }, h("button", { type: "button", class: "secundario", onclick: () => dialogoHistoria(c, r, carga) }, "Actualizar la valoración")),
      r.versiones.length > 1 ? h("details", { class: "versiones" }, h("summary", {}, `Versiones anteriores (${r.versiones.length - 1})`),
        h("ol", { class: "lista-versiones" }, r.versiones.slice(1).map((v) => h("li", {},
          h("strong", {}, `Versión ${v.version}`), h("span", { class: "tenue pequeno" }, ` · ${fechaHora(v.momento)} · ${v.persona}`),
          h("p", { class: "pequeno" }, v.version === 1 ? "Valoración inicial." : `Cambió: ${v.cambios.join(", ").toLowerCase()}.`),
          h("dl", { class: "historia pequeno" }, r.campos.filter((cp) => v[cp.clave]).map((cp) => [h("dt", {}, cp.etiqueta), h("dd", {}, v[cp.clave])])))))) : null]));
  });
  carga();
  return h("div", { class: "tarjeta bloque-historia" }, h("h2", {}, "Valoración"), cuerpo);
}

function dialogoHistoria(c, r, alGuardar) {
  const a = r.actual || {};
  const ayuda = { motivo: "Qué le pasa y desde cuándo", antecedentes: "Lesiones, operaciones, enfermedades que importen", alergias: "Medicamentos, látex, cremas… o «Ninguna conocida»",
    medicacion: "Lo que toma ahora o «Ninguna»", habitos: "Trabajo, deporte, sueño, postura", exploracion: "Lo que encuentras al explorar y tu valoración", objetivos: "Qué quiere conseguir el paciente" };
  if (tieneModulo("mediciones")) Object.assign(ayuda, { antecedentes: "Enfermedades, operaciones, embarazo, analíticas que traiga", alergias: "Alimentos, medicamentos… o «Ninguna conocida»",
    habitos: "Comidas al día, horarios, picoteo, comer fuera, actividad física, sueño", exploracion: "Lo que observas y tu valoración (las medidas van en Mediciones)" });
  if (tieneModulo("animales")) Object.assign(ayuda, { antecedentes: "Enfermedades, cirugías, de dónde viene (criador, protectora…)", alergias: "Medicamentos, alimentos… o «Ninguna conocida»",
    habitos: "Alimentación, dónde vive, paseos, convivencia con otros animales", exploracion: "Lo que encuentras al explorar y tu valoración", objetivos: "Plan y próximos pasos" });
  const filas = { motivo: 2, antecedentes: 3, alergias: 1, medicacion: 2, habitos: 2, exploracion: 4, objetivos: 2 };
  const form = h("form", { class: "form-historia" },
    h("div", { class: "cabecera-dialogo" }, h("div", {}, h("span", { class: "tenue pequeno" }, r.actual ? `Versión ${r.actual.version + 1}` : "Valoración inicial"), h("h2", {}, `${c.nombre} ${c.apellidos || ""}`.trim()))),
    r.actual ? h("p", { class: "tenue pequeno" }, "Se guarda como versión nueva: la anterior no se borra y se ve en «Versiones anteriores».") : null,
    r.campos.map((cp) => h("label", {}, cp.etiqueta, h("textarea", { name: cp.clave, rows: filas[cp.clave] || 2, maxlength: cp.maximo, placeholder: ayuda[cp.clave] || "" }, a[cp.clave] || ""))),
    h("p", { class: "tenue pequeno" }, `Alergias y medicación salen como aviso en cada cita${c.base ? " de este animal" : ""}, también para recepción. El resto solo lo ven los profesionales y dirección.`),
    h("div", { class: "acciones" }, h("button", { type: "button", class: "secundario", onclick: cierraDialogo }, "Cancelar"), h("button", { type: "submit" }, "Guardar valoración")));
  form.addEventListener("submit", intenta(async (ev) => {
    ev.preventDefault();
    const datos = {};
    for (const cp of r.campos) datos[cp.clave] = valor(form, cp.clave) || null;
    if (!Object.values(datos).some(Boolean)) throw new Error("Escribe al menos un apartado de la valoración.");
    await api("POST", `${c.base || `/api/clientes/${c.id}`}/historia`, { ...datos, version_vista: r.actual ? r.actual.version : 0 });
    avisa("Valoración guardada."); cierraDialogo(); alGuardar();
  }));
  abreDialogo(form);
}

// Ejercicios para casa: el plan vigente arriba, los anteriores plegados; imprimir y mandar por WhatsApp.
function cuantoEjercicio(l) {
  const p = [];
  if (l.series && l.repeticiones) p.push(`${l.series} × ${l.repeticiones}`); else if (l.series) p.push(`${l.series} series`); else if (l.repeticiones) p.push(l.repeticiones);
  if (l.frecuencia) p.push(l.frecuencia);
  return p.join(" · ");
}
function bloqueEjercicios(c) {
  const cuerpo = h("div", {}, h("p", { class: "cargando" }, "Cargando…"));
  // «Nuevo plan» en la cabecera del bloque, como en los planes de dental: no se monta en otra fila bajo los botones.
  const nuevo = h("button", { type: "button", class: "pequeno", hidden: true }, "Nuevo plan");
  const carga = intenta(async () => {
    const r = await api("GET", `/api/clientes/${c.id}/ejercicios`);
    const vigente = r.planes[0];
    nuevo.hidden = !vigente;
    nuevo.onclick = () => dialogoPlanEjercicios(c, vigente, carga);
    const resumen = (p) => h("ol", { class: "lista-ejercicios" }, p.lineas.map((l) => h("li", {}, h("strong", {}, l.nombre), h("span", { class: "tenue pequeno" }, cuantoEjercicio(l)))));
    const botones = (p) => h("div", { class: "acciones-fila" },
      h("button", { type: "button", class: "secundario", onclick: intenta(async () => verPlanEjercicios(await api("GET", `/api/planes-ejercicios/${p.id}/documento`))) }, "Ver e imprimir"),
      p.telefono ? h("a", { class: "boton whatsapp", href: enlaceWhatsApp(p.telefono, p.whatsapp), target: "_blank", rel: "noopener" }, "Mandar por WhatsApp") : h("span", { class: "tenue pequeno" }, "Sin teléfono en la ficha"));
    cuerpo.replaceChildren(...limpia(vigente ? [
      h("div", { class: "cabeza-plan" }, h("strong", {}, vigente.titulo), h("span", { class: "tenue pequeno" }, `Vigente desde el ${fecha(vigente.momento.slice(0, 10))} · ${vigente.persona}`)),
      resumen(vigente), botones(vigente),
      r.planes.length > 1 ? h("details", { class: "versiones" }, h("summary", {}, `Planes anteriores (${r.planes.length - 1})`),
        h("ul", { class: "lista-versiones" }, r.planes.slice(1).map((p) => h("li", {}, h("strong", {}, p.titulo), h("span", { class: "tenue pequeno" }, ` · ${fecha(p.momento.slice(0, 10))} · ${p.persona}`), resumen(p), botones(p))))) : null]
      : [h("div", { class: "vacio-grande" }, h("strong", {}, "Sin ejercicios para casa"), h("span", {}, "Elige de tu biblioteca, ajusta series y frecuencia, e imprímelo o mándalo por WhatsApp."),
        h("button", { type: "button", onclick: () => dialogoPlanEjercicios(c, null, carga) }, "Hacer el primer plan"))]));
  });
  carga();
  return h("div", { class: "tarjeta bloque-ejercicios" }, h("div", { class: "cabecera-bloque" }, h("h2", {}, "Ejercicios para casa"), nuevo), cuerpo);
}

async function dialogoPlanEjercicios(c, base, alGuardar) {
  let biblio = (await api("GET", "/api/ejercicios")).ejercicios;
  const elegidos = new Map((base ? base.lineas : []).filter((l) => biblio.some((e) => e.id === l.ejercicio_id)).map((l) => [l.ejercicio_id, { series: l.series, repeticiones: l.repeticiones, frecuencia: l.frecuencia, nota: l.nota }]));
  const lista = h("div", { class: "biblioteca" });
  const cuenta = h("span", { class: "cuenta" });
  const pintaLista = () => {
    cuenta.textContent = String(elegidos.size);
    // Las zonas con algo elegido van primero: al abrir desde el plan vigente se ve lo que ya lleva.
    const todas = [...new Set(biblio.map((e) => e.zona || "General"))];
    const conAlgo = new Set(biblio.filter((e) => elegidos.has(e.id)).map((e) => e.zona || "General"));
    const zonas = [...todas.filter((z) => conAlgo.has(z)), ...todas.filter((z) => !conAlgo.has(z))];
    lista.replaceChildren(...zonas.map((z) => h("fieldset", { class: "zona-ejercicios" }, h("legend", {}, z), biblio.filter((e) => (e.zona || "General") === z).map((e) => {
      const sel = elegidos.get(e.id);
      const casilla = h("input", { type: "checkbox", checked: !!sel, onchange: (ev) => { if (ev.target.checked) elegidos.set(e.id, { series: e.series, repeticiones: e.repeticiones, frecuencia: "Todos los días", nota: null }); else elegidos.delete(e.id); pintaLista(); } });
      const campo = (k, etq, attrs) => h("label", {}, etq, h("input", { ...attrs, value: sel[k] ?? "", oninput: (ev) => { sel[k] = ev.target.value.trim() || null; } }));
      return h("div", { class: `ejercicio${sel ? " elegido" : ""}${e.tiene_imagen ? " con-imagen" : ""}` },
        h("label", { class: "casilla" }, casilla, h("span", {}, h("strong", {}, e.nombre), h("span", { class: "tenue pequeno" }, e.descripcion)),
          e.tiene_imagen ? imagenProtegida(`/api/ejercicios/${e.id}/imagen`, "", "miniatura-ejercicio") : null),
        sel ? h("div", { class: "fila ajustes-ejercicio" }, campo("series", "Series", { type: "number", min: 1, max: 20, inputmode: "numeric" }), campo("repeticiones", "Repeticiones o tiempo", { maxlength: 40 }),
          campo("frecuencia", "Cuándo", { maxlength: 60 }), campo("nota", "Nota para este paciente", { maxlength: 300, placeholder: "Opcional" })) : null);
    }))));
    if (!biblio.length) lista.replaceChildren(h("p", { class: "tenue" }, "Tu biblioteca está vacía: añade el primer ejercicio aquí debajo."));
  };
  const nuevo = h("form", { class: "nuevo-ejercicio" },
    h("div", { class: "fila" }, h("label", {}, "Nombre", h("input", { name: "nombre", maxlength: 80, required: true })), h("label", {}, "Zona", h("input", { name: "zona", maxlength: 40, placeholder: "Hombro, rodilla…" }))),
    h("label", {}, "Cómo se hace", h("textarea", { name: "descripcion", rows: 3, maxlength: 1000, required: true, placeholder: "Con tus palabras, como se lo explicarías al paciente" })),
    h("div", { class: "fila" }, h("label", {}, "Series", h("input", { name: "series", type: "number", min: 1, max: 20, inputmode: "numeric" })), h("label", {}, "Repeticiones o tiempo", h("input", { name: "repeticiones", maxlength: 40, placeholder: "10 repeticiones, 30 segundos…" }))),
    h("label", {}, "Imagen (opcional)", h("input", { name: "imagen", type: "file", accept: "image/jpeg,image/png,image/webp" })),
    h("div", { class: "acciones" }, h("button", { type: "submit", class: "secundario" }, "Añadir a la biblioteca y al plan")));
  nuevo.addEventListener("submit", intenta(async (ev) => {
    ev.preventDefault();
    const datos = { nombre: valor(nuevo, "nombre"), descripcion: valor(nuevo, "descripcion"), zona: valor(nuevo, "zona") || null, repeticiones: valor(nuevo, "repeticiones") || null };
    if (valor(nuevo, "series")) datos.series = Number(valor(nuevo, "series"));
    const archivo = nuevo.elements.imagen.files[0];
    const imagen = archivo ? await reducirImagen(archivo) : null;  // antes de crear: si no vale, no se crea nada
    const r = await api("POST", "/api/ejercicios", datos);
    if (imagen) await api("PUT", `/api/ejercicios/${r.id}/imagen`, { contenido_base64: imagen });
    biblio = (await api("GET", "/api/ejercicios")).ejercicios;
    elegidos.set(r.id, { series: datos.series || null, repeticiones: datos.repeticiones, frecuencia: "Todos los días", nota: null });
    nuevo.reset(); nuevo.parentElement.open = false; pintaLista(); avisa(`«${datos.nombre}» está en tu biblioteca.`);
  }));
  const form = h("form", { class: "form-plan-ejercicios" },
    h("div", { class: "fila" }, h("label", {}, "Título", h("input", { name: "titulo", maxlength: 80, required: true, value: base ? base.titulo : "", placeholder: "Por ejemplo: rodilla, semana 1" }))),
    h("h3", {}, "Ejercicios", cuenta), lista,
    h("label", {}, "Indicaciones generales", h("textarea", { name: "indicaciones", rows: 2, maxlength: 1000, placeholder: "Por ejemplo: hazlos sin dolor; una molestia suave es normal." }, base && base.indicaciones || "")),
    h("div", { class: "acciones" }, h("button", { type: "button", class: "secundario", onclick: cierraDialogo }, "Cancelar"), h("button", { type: "submit" }, "Guardar y ver el plan")));
  form.addEventListener("submit", intenta(async (ev) => {
    ev.preventDefault();
    if (!elegidos.size) throw new Error("Marca al menos un ejercicio.");
    const lineas = [...elegidos].map(([id, x]) => ({ ejercicio_id: id, series: x.series ? Number(x.series) : null, repeticiones: x.repeticiones || null, frecuencia: x.frecuencia || null, nota: x.nota || null }));
    const r = await api("POST", `/api/clientes/${c.id}/ejercicios`, { titulo: valor(form, "titulo"), indicaciones: valor(form, "indicaciones") || null, lineas });
    alGuardar(); avisa("Plan de ejercicios guardado.");
    verPlanEjercicios(await api("GET", `/api/planes-ejercicios/${r.id}/documento`));
  }));
  pintaLista();
  abreDialogo(h("div", { class: "cabecera-dialogo" }, h("div", {}, h("span", { class: "tenue pequeno" }, base ? "Plan nuevo a partir del vigente" : "Plan de ejercicios"), h("h2", {}, `${c.nombre} ${c.apellidos || ""}`.trim()))),
    base ? h("p", { class: "tenue pequeno" }, "El plan que ya tiene no cambia: este será el nuevo vigente y el anterior queda guardado.") : null,
    h("details", { class: "nueva-formula" }, h("summary", {}, "Añadir un ejercicio nuevo a tu biblioteca"), nuevo), form);
}

// Imagen que pide el PIN (no vale un <img src> a secas): se baja con la sesión y se enseña como blob.
function imagenProtegida(ruta, alt, clase) {
  const img = h("img", { alt, class: clase, loading: "lazy" });
  fetch(ruta, { headers: { Authorization: "Bearer " + estado.token } })
    .then((r) => (r.ok ? r.blob() : Promise.reject(new Error("sin imagen"))))
    .then((b) => { img.src = URL.createObjectURL(b); })
    .catch(() => img.replaceWith(h("span", { class: `${clase} sin-imagen`, "aria-hidden": "true" }, "Sin imagen")));
  return img;
}

// Foto de la tablet (4–8 MB) a una imagen de 1.200 px en JPEG: sobra para la hoja y pesa poco en la copia.
async function reducirImagen(archivo, lado = 1200) {
  if (!/^image\/(jpeg|png|webp)$/.test(archivo.type)) throw new Error("La imagen tiene que ser JPEG, PNG o WebP.");
  let mapa;
  try { mapa = await createImageBitmap(archivo); } catch { throw new Error("No se puede leer esa imagen. Prueba con otra."); }
  const k = Math.min(1, lado / Math.max(mapa.width, mapa.height));
  const lienzo = h("canvas", { width: Math.max(1, Math.round(mapa.width * k)), height: Math.max(1, Math.round(mapa.height * k)) });
  const ctx = lienzo.getContext("2d");
  ctx.fillStyle = "#fff"; ctx.fillRect(0, 0, lienzo.width, lienzo.height);  // un PNG con transparencia, sobre blanco
  ctx.drawImage(mapa, 0, 0, lienzo.width, lienzo.height);
  return lienzo.toDataURL("image/jpeg", 0.85).split(",")[1];
}

// --- Gestión › Ejercicios (fisio, D5): la biblioteca del centro con su imagen; cambiar, retirar y volver a usar ---
async function vistaEjercicios() {
  const todos = !!estado.verRetirados;
  const lista = (await api("GET", `/api/ejercicios${todos ? "?todos=true" : ""}`)).ejercicios;
  const repinta = () => { if (estado.vista === "gestion") pintaGestion(); };
  const activos = lista.filter((e) => e.activo).length;
  const zonas = [...new Set(lista.map((e) => e.zona || "General"))];
  const tarjeta = (e) => h("button", { type: "button", class: `ejercicio-biblio${e.activo ? "" : " retirado"}`, onclick: () => dialogoEjercicio(e, repinta) },
    e.tiene_imagen ? imagenProtegida(`/api/ejercicios/${e.id}/imagen`, "", "miniatura-ejercicio") : h("span", { class: "miniatura-ejercicio sin-imagen", "aria-hidden": "true" }, "Sin imagen"),
    h("span", { class: "texto-ejercicio" }, h("strong", {}, e.nombre),
      h("span", { class: "tenue pequeno" }, [cuantoEjercicio(e), e.usos ? `en ${plural(e.usos, "plan", "planes")}` : "sin usar todavía"].filter(Boolean).join(" · ")),
      e.activo ? null : h("span", { class: "pastilla gris" }, "Retirado")));
  return h("section", { class: "tarjeta" },
    h("div", { class: "titulo-bloque" }, h("div", {}, h("h2", {}, "Biblioteca de ejercicios"),
      h("p", { class: "tenue pequeno" }, `${plural(activos, "ejercicio", "ejercicios")} para los planes de casa. Con imagen, sale en la hoja que se lleva el paciente.`)),
      h("div", { class: "acciones-fila" }, interruptor("Ver retirados", todos, (ev) => { estado.verRetirados = ev.target.checked; repinta(); }),
        h("button", { type: "button", onclick: () => dialogoEjercicio(null, repinta) }, "Añadir ejercicio"))),
    lista.length ? zonas.map((z) => h("div", { class: "zona-biblio" }, h("h3", {}, z), h("div", { class: "rejilla-ejercicios" }, lista.filter((e) => (e.zona || "General") === z).map(tarjeta))))
      : h("div", { class: "vacio-grande" }, h("strong", {}, "La biblioteca está vacía"), h("span", {}, "Añade los ejercicios que mandáis para casa, con vuestras palabras y una imagen de la postura."),
        h("button", { type: "button", onclick: () => dialogoEjercicio(null, repinta) }, "Añadir el primero")));
}

function dialogoEjercicio(e, alGuardar) {
  let imagenNueva = null;
  const vista = h("div", { class: "vista-imagen-ejercicio" });
  const pintaVista = () => vista.replaceChildren(
    imagenNueva ? h("img", { alt: "Imagen nueva", class: "imagen-ejercicio-grande", src: "data:image/jpeg;base64," + imagenNueva })
      : e && e.tiene_imagen ? imagenProtegida(`/api/ejercicios/${e.id}/imagen`, `Imagen de «${e.nombre}»`, "imagen-ejercicio-grande")
        : h("span", { class: "imagen-ejercicio-grande sin-imagen" }, "Sin imagen"));
  const archivo = h("input", { type: "file", accept: "image/jpeg,image/png,image/webp", class: "solo-lector", "aria-label": "Imagen del ejercicio" });
  archivo.addEventListener("change", intenta(async () => {
    if (!archivo.files[0]) return;
    imagenNueva = await reducirImagen(archivo.files[0]); pintaVista(); botonQuitar.hidden = false;
  }));
  // Quitar una imagen recién elegida no toca nada; quitar la guardada se confirma y se hace al momento (la
  // confirmación usa la misma ventana, así que después se vuelve a abrir el ejercicio).
  const botonQuitar = h("button", { type: "button", class: "secundario pequeno", hidden: !(e && e.tiene_imagen), onclick: intenta(async () => {
    if (imagenNueva) { imagenNueva = null; archivo.value = ""; botonQuitar.hidden = !(e && e.tiene_imagen); pintaVista(); return; }
    const ok = await confirma(`¿Quitar la imagen de «${e.nombre}»?`, ["Los planes ya entregados se quedan con la suya.", "Puedes poner otra cuando quieras."], "Quitar la imagen", true);
    if (ok) {
      await api("DELETE", `/api/ejercicios/${e.id}/imagen`);
      e.tiene_imagen = 0; alGuardar(); avisa("Imagen quitada.");
    }
    dialogoEjercicio(e, alGuardar);
  }) }, "Quitar la imagen");
  const form = h("form", { class: "form-ejercicio" },
    h("div", { class: "ejercicio-con-imagen" },
      h("div", { class: "columna-imagen" }, vista,
        h("div", { class: "acciones-fila" }, archivo, h("button", { type: "button", class: "secundario pequeno", onclick: () => archivo.click() }, e && e.tiene_imagen ? "Cambiar la imagen" : "Poner imagen"), botonQuitar),
        h("p", { class: "tenue pequeno" }, "Una foto o un dibujo de la postura. Los planes ya entregados se quedan con la imagen que llevaban.")),
      h("div", {},
        h("div", { class: "fila" }, h("label", {}, "Nombre", h("input", { name: "nombre", maxlength: 80, required: true, value: e ? e.nombre : "" })),
          h("label", {}, "Zona", h("input", { name: "zona", maxlength: 40, value: e && e.zona ? e.zona : "", placeholder: "Hombro, rodilla…" }))),
        h("label", {}, "Cómo se hace", h("textarea", { name: "descripcion", rows: 4, maxlength: 1000, required: true, placeholder: "Con tus palabras, como se lo explicarías al paciente" }, e ? e.descripcion : "")),
        h("div", { class: "fila" }, h("label", {}, "Series", h("input", { name: "series", type: "number", min: 1, max: 20, inputmode: "numeric", value: e && e.series ? String(e.series) : "" })),
          h("label", {}, "Repeticiones o tiempo", h("input", { name: "repeticiones", maxlength: 40, value: e && e.repeticiones ? e.repeticiones : "", placeholder: "10 repeticiones, 30 segundos…" }))))),
    h("div", { class: "acciones" },
      e ? h("button", { type: "button", class: e.activo ? "peligro" : "secundario", onclick: intenta(async () => {
        if (e.activo && !(await confirma(`¿Retirar «${e.nombre}»?`, ["Deja de salir al hacer un plan.", "Los planes ya entregados no cambian.", "Puedes volver a usarlo cuando quieras (con «Ver retirados»)."], "Retirar", true))) return;
        await api("PATCH", `/api/ejercicios/${e.id}`, { activo: !e.activo });
        cierraDialogo(); avisa(e.activo ? `«${e.nombre}» retirado.` : `«${e.nombre}» vuelve a la biblioteca.`); alGuardar();
      }) }, e.activo ? "Retirar" : "Volver a usar") : null,
      h("button", { type: "button", class: "secundario", onclick: cierraDialogo }, "Cancelar"), h("button", { type: "submit" }, "Guardar")));
  form.addEventListener("submit", intenta(async (ev) => {
    ev.preventDefault();
    const datos = { nombre: valor(form, "nombre"), descripcion: valor(form, "descripcion"), zona: valor(form, "zona"), repeticiones: valor(form, "repeticiones") };
    datos.series = valor(form, "series") ? Number(valor(form, "series")) : null;
    let id = e && e.id;
    if (e) await api("PATCH", `/api/ejercicios/${id}`, datos);
    else id = (await api("POST", "/api/ejercicios", { ...datos, zona: datos.zona || null, repeticiones: datos.repeticiones || null })).id;
    if (imagenNueva) await api("PUT", `/api/ejercicios/${id}/imagen`, { contenido_base64: imagenNueva });
    cierraDialogo(); avisa(e ? `«${datos.nombre}» guardado.` : `«${datos.nombre}» está en la biblioteca.`); alGuardar();
  }));
  pintaVista();
  abreDialogo(h("div", { class: "cabecera-dialogo" }, h("div", {}, h("span", { class: "tenue pequeno" }, "Biblioteca de ejercicios"), h("h2", {}, e ? e.nombre : "Ejercicio nuevo")),
    e && !e.activo ? h("span", { class: "pastilla gris" }, "Retirado") : null), form);
}

function verPlanEjercicios(doc) {
  const centro = doc.centro;
  abreDialogo(h("article", { class: "documento-factura documento-ejercicios" },
    h("div", { class: "cabecera-doc" },
      h("div", { class: "emisor" }, h("strong", {}, centro.nombre), centro.direccion ? h("span", {}, centro.direccion) : null, centro.telefono ? h("span", {}, "Tel. " + centro.telefono) : null),
      h("div", { class: "titulo-factura" }, h("span", { class: "tenue" }, "Ejercicios para casa"), h("strong", {}, doc.titulo), h("span", {}, "Fecha " + fecha(doc.momento.slice(0, 10))))),
    h("section", { class: "destinatario" }, h("span", { class: "tenue" }, "Paciente"), h("strong", {}, doc.cliente), h("span", {}, `Te los ha preparado ${doc.persona}`)),
    h("ol", { class: "ejercicios-doc" }, doc.lineas.map((l) => h("li", { class: l.tiene_imagen ? "con-imagen" : null },
      h("span", { class: "num-ejercicio", "aria-hidden": "true" }, String(l.orden)),
      h("div", {}, h("div", { class: "cabeza-ejercicio" }, h("strong", {}, l.nombre), cuantoEjercicio(l) ? h("span", { class: "cuanto" }, cuantoEjercicio(l)) : null),
        h("p", {}, l.descripcion), l.nota ? h("p", { class: "nota-ejercicio" }, "Importante: " + l.nota) : null),
      // La imagen tal como se entregó en este plan (aunque luego cambie en la biblioteca).
      l.tiene_imagen ? imagenProtegida(`/api/planes-ejercicios/${doc.id}/imagenes/${l.orden}`, `Cómo se hace «${l.nombre}»`, "imagen-ejercicio-doc") : null))),
    doc.indicaciones ? h("p", { class: "indicaciones-doc" }, doc.indicaciones) : null,
    h("p", { class: "nota-factura" }, "Si algún ejercicio te duele más de lo normal, para y avísanos. Tráelo a la próxima sesión para revisarlo juntos.")),
  h("div", { class: "acciones no-imprimir" },
    h("button", { type: "button", class: "secundario", onclick: () => window.print() }, "Imprimir o guardar como PDF"),
    doc.telefono ? h("a", { class: "boton secundario whatsapp", href: enlaceWhatsApp(doc.telefono, doc.whatsapp), target: "_blank", rel: "noopener" }, "Mandar por WhatsApp") : null,
    h("button", { type: "button", onclick: cierraDialogo }, "Cerrar")));
}

// ---------- tareas para el paciente (psicología, PS3) ----------
// La última arriba y las anteriores plegadas; imprimir y mandar por WhatsApp (lo abre la persona: nada se envía solo).
// Próxima revisión (D4, NU4): cuándo le toca volver. La ven y la apuntan profesionales y recepción; unos días
// antes, el aviso «Revisión» la recuerda a quien todavía no tiene cita.
function bloqueRevision(c) {
  const cuerpo = h("div", {}, h("p", { class: "cargando" }, "Cargando…"));
  const pinta = (r) => {
    const rev = r.revision;
    const apunta = (datos, texto) => intenta(async () => { pinta(await api("POST", `/api/clientes/${c.id}/revision`, datos)); avisa(texto); });
    const chips = h("div", { class: "chips semanas-revision", role: "group", "aria-label": "Próxima revisión dentro de" },
      r.semanas.map((n) => h("button", { type: "button", class: "chip", onclick: apunta({ semanas: n }, `Revisión apuntada para dentro de ${plural(n, "semana", "semanas")}.`) },
        n === 1 ? "1 semana" : `${n} semanas`)));
    const otraFecha = campoFecha(null, "", { etiqueta: "Otra fecha para la revisión", vacia: true, desde: hoyISO(), hasta: sumarDias(hoyISO(), 730) });
    const ponFecha = h("button", { type: "button", class: "secundario", onclick: intenta(async () => {
      const v = otraFecha.valor();
      if (!v) throw new Error("Elige el día, el mes y el año de la revisión.");
      await apunta({ para_dia: v }, `Revisión apuntada para el ${fecha(v)}.`)();
    }) }, "Apuntar");
    const elegir = h("div", { class: "elegir-revision" }, h("span", { class: "tenue pequeno" }, rev ? "Cambiarla a dentro de:" : "Le toca volver dentro de:"), chips,
      h("div", { class: "otra-fecha" }, h("span", { class: "tenue pequeno" }, "u otra fecha"), otraFecha, ponFecha));
    if (!rev) {
      cuerpo.replaceChildren(h("p", { class: "tenue" }, "Sin revisión prevista. Apúntala al terminar la consulta: unos días antes, si no ha pedido hora, sale en los avisos para mandarle un WhatsApp."), elegir);
      return;
    }
    const dias = Math.round((new Date(rev.para_dia + "T12:00") - new Date(hoyISO() + "T12:00")) / 86400000);
    const cuando = dias === 0 ? "hoy" : dias === 1 ? "mañana" : dias > 1 ? `dentro de ${dias} días` : `hace ${-dias} ${-dias === 1 ? "día" : "días"}`;
    const estadoCita = rev.cita
      ? h("p", { class: "estado-revision ok" }, h("span", { "aria-hidden": "true" }, "✓ "), rev.cita.estado === "hecha" ? `Ya vino el ${fecha(rev.cita.inicio.slice(0, 10))}` : `Tiene cita${rev.cita.inicio.slice(0, 10) < rev.para_dia ? " antes" : ""} el ${fecha(rev.cita.inicio.slice(0, 10))} a las ${rev.cita.inicio.slice(11, 16)} (${rev.cita.servicio})`)
      : h("p", { class: `estado-revision ${dias <= 7 ? "atencion" : ""}` }, h("span", { "aria-hidden": "true" }, "! "), "Todavía no tiene cita",
        h("button", { type: "button", class: "enlace", onclick: () => dialogoCita({ inicio: `${rev.para_dia}T10:00`, cliente: { id: c.id, nombre: c.nombre } }) }, "Darle cita"));
    cuerpo.replaceChildren(
      h("div", { class: "cifra-revision" }, h("strong", {}, fecha(rev.para_dia)), h("span", { class: "tenue" }, ` · ${cuando}${rev.con_persona ? " · con " + rev.con_persona : ""}`)),
      estadoCita,
      h("p", { class: "tenue pequeno" }, `Apuntada por ${rev.apuntada_por} el ${fecha(rev.momento.slice(0, 10))}.${rev.nota ? " " + rev.nota : ""}`),
      h("details", { class: "versiones" }, h("summary", {}, "Cambiar o quitar"), elegir,
        h("button", { type: "button", class: "enlace peligro", onclick: intenta(async () => { if (await confirma("¿Quitar la revisión prevista?", ["No saldrá en los avisos.", "Puedes volver a apuntarla cuando quieras."], "Quitarla", true)) await apunta({ para_dia: null }, "Revisión prevista quitada.")(); }) }, "Quitar la revisión prevista")));
  };
  intenta(async () => pinta(await api("GET", `/api/clientes/${c.id}/revision`)))();
  return h("div", { class: "tarjeta bloque-revision" }, h("div", { class: "cabecera-bloque" }, h("h2", {}, "Próxima revisión")), cuerpo);
}

function bloqueTareas(c) {
  const cuerpo = h("div", {}, h("p", { class: "cargando" }, "Cargando…"));
  const nueva = h("button", { type: "button", class: "pequeno", hidden: true }, "Nueva tarea");
  const carga = intenta(async () => {
    const r = await api("GET", `/api/clientes/${c.id}/tareas`);
    const ultima = r.tareas[0];
    nueva.hidden = !ultima;
    nueva.onclick = () => dialogoTarea(c, carga);
    const botones = (t) => h("div", { class: "acciones-fila" },
      h("button", { type: "button", class: "secundario", onclick: intenta(async () => verTarea(await api("GET", `/api/tareas/${t.id}/documento`))) }, "Ver e imprimir"),
      t.telefono ? h("a", { class: "boton whatsapp", href: enlaceWhatsApp(t.telefono, t.whatsapp), target: "_blank", rel: "noopener" }, "Mandar por WhatsApp") : h("span", { class: "tenue pequeno" }, "Sin teléfono en la ficha"));
    const linea = (t) => h("span", { class: "tenue pequeno" }, `${fecha(t.momento.slice(0, 10))} · ${t.persona}${t.para_cuando ? " · para " + t.para_cuando.toLowerCase() : ""}`);
    cuerpo.replaceChildren(...limpia(ultima ? [
      h("div", { class: "cabeza-plan" }, h("strong", {}, ultima.titulo), linea(ultima)),
      h("p", { class: "texto-tarea" }, ultima.instrucciones), botones(ultima),
      r.tareas.length > 1 ? h("details", { class: "versiones" }, h("summary", {}, `Tareas anteriores (${r.tareas.length - 1})`),
        h("ul", { class: "lista-versiones" }, r.tareas.slice(1).map((t) => h("li", {}, h("strong", {}, t.titulo), " ", linea(t), botones(t))))) : null]
      : [h("div", { class: "vacio-grande" }, h("strong", {}, "Sin tareas para casa"), h("span", {}, "Elige una plantilla del centro o escríbela para este paciente, e imprímela o mándala por WhatsApp."),
        h("button", { type: "button", onclick: () => dialogoTarea(c, carga) }, "Entregar la primera tarea"))]));
  });
  carga();
  return h("div", { class: "tarjeta bloque-tareas" }, h("div", { class: "cabecera-bloque" }, h("h2", {}, "Tareas para casa"), nueva), cuerpo);
}

async function dialogoTarea(c, alGuardar) {
  const plantillas = (await api("GET", "/api/tareas/plantillas")).plantillas;
  const sel = h("select", { name: "plantilla" }, h("option", { value: "" }, "Escribirla para este paciente"), plantillas.map((p) => h("option", { value: p.id }, p.titulo)));
  const titulo = h("input", { name: "titulo", maxlength: 80, required: true, placeholder: "Por ejemplo: registro de pensamientos" });
  const texto = h("textarea", { name: "instrucciones", rows: 6, maxlength: 2000, required: true, placeholder: "Qué tiene que hacer, cuándo y cómo apuntarlo, con tus palabras" });
  const guardar = h("input", { type: "checkbox", name: "guardar" });
  const etiquetaGuardar = h("label", { class: "casilla" }, guardar, h("span", {}, "Guardarla también como plantilla del centro"));
  sel.addEventListener("change", () => {
    const p = plantillas.find((x) => String(x.id) === sel.value);
    titulo.value = p ? p.titulo : ""; texto.value = p ? p.instrucciones : "";
    etiquetaGuardar.hidden = !!p; if (p) guardar.checked = false;
  });
  if (plantillas.length) { sel.value = String(plantillas[0].id); sel.dispatchEvent(new Event("change")); }
  const form = h("form", { class: "form-tarea" },
    h("label", {}, "Plantilla", sel),
    h("label", {}, "Título", titulo),
    h("label", {}, "Instrucciones (puedes adaptarlas a este paciente)", texto),
    h("label", {}, "Para cuándo", h("input", { name: "para_cuando", maxlength: 60, placeholder: "La próxima sesión, esta semana…" })),
    etiquetaGuardar,
    h("p", { class: "tenue pequeno" }, "Lo entregado no cambia aunque luego cambies la plantilla. Recepción no ve las tareas."),
    h("div", { class: "acciones" }, h("button", { type: "button", class: "secundario", onclick: cierraDialogo }, "Cancelar"), h("button", { type: "submit" }, "Entregar y ver")));
  form.addEventListener("submit", intenta(async (ev) => {
    ev.preventDefault();
    let plantillaId = sel.value ? Number(sel.value) : null;
    if (!plantillaId && guardar.checked) plantillaId = (await api("POST", "/api/tareas/plantillas", { titulo: titulo.value.trim(), instrucciones: texto.value.trim() })).id;
    const r = await api("POST", `/api/clientes/${c.id}/tareas`, { plantilla_id: plantillaId, titulo: titulo.value.trim(), instrucciones: texto.value.trim(), para_cuando: valor(form, "para_cuando") || null });
    alGuardar(); avisa("Tarea entregada.");
    verTarea(await api("GET", `/api/tareas/${r.id}/documento`));
  }));
  abreDialogo(h("div", { class: "cabecera-dialogo" }, h("div", {}, h("span", { class: "tenue pequeno" }, "Tarea para casa"), h("h2", {}, `${c.nombre} ${c.apellidos || ""}`.trim()))), form);
}

function verTarea(doc) {
  const centro = doc.centro;
  abreDialogo(h("article", { class: "documento-factura documento-tarea" },
    h("div", { class: "cabecera-doc" },
      h("div", { class: "emisor" }, h("strong", {}, centro.nombre), centro.direccion ? h("span", {}, centro.direccion) : null, centro.telefono ? h("span", {}, "Tel. " + centro.telefono) : null),
      h("div", { class: "titulo-factura" }, h("span", { class: "tenue" }, "Tarea para casa"), h("strong", {}, doc.titulo), h("span", {}, "Fecha " + fecha(doc.momento.slice(0, 10))))),
    h("section", { class: "destinatario" }, h("span", { class: "tenue" }, "Para"), h("strong", {}, doc.cliente), h("span", {}, `Te la ha preparado ${doc.persona}`)),
    h("div", { class: "texto-tarea-doc" }, doc.instrucciones),
    doc.para_cuando ? h("p", { class: "indicaciones-doc" }, `Para: ${doc.para_cuando}.`) : null,
    h("div", { class: "hueco-escribir", "aria-hidden": "true" }, h("span", { class: "tenue pequeno" }, "Tus notas")),
    h("p", { class: "nota-factura" }, "Tráela a la próxima sesión y la vemos juntos. Si algo te cuesta, no pasa nada: lo hablamos.")),
  h("div", { class: "acciones no-imprimir" },
    h("button", { type: "button", class: "secundario", onclick: () => window.print() }, "Imprimir o guardar como PDF"),
    doc.telefono ? h("a", { class: "boton secundario whatsapp", href: enlaceWhatsApp(doc.telefono, doc.whatsapp), target: "_blank", rel: "noopener" }, "Mandar por WhatsApp") : null,
    h("button", { type: "button", onclick: cierraDialogo }, "Cerrar")));
}

// ---------- veterinaria (V1): animales de cada cliente con peso e historia (VE1) y su cartilla (VE2) ----------
// El dueño es el cliente; en su ficha, la pestaña «Animales» lista los suyos y, al elegir uno, su ficha: datos,
// peso con su gráfica, cartilla con lo que le toca e historia clínica (esta solo la ven profesionales y dirección).
const ICONO_ESPECIE = { perro: "🐕", gato: "🐈", conejo: "🐇", huron: "🦦", ave: "🐦", roedor: "🐹", reptil: "🦎", otra: "🐾" };
function num2(n) { return n === null || n === undefined ? "—" : Number(n).toLocaleString("es-ES", { maximumFractionDigits: 2 }); }
function chipLegible(c) { return c ? c.replace(/^(\d{3})(\d{4})(\d{4})(\d{4})$/, "$1 $2 $3 $4") : ""; }
const ESTADO_DOSIS = { vencida: ["Vencida", "mal"], este_mes: ["Pronto", "aviso"], al_dia: ["Al día", "ok"], sin_proxima: ["Sin próxima", "gris"] };
function cuandoDosis(p) {
  if (!p.proxima) return "Sin próxima dosis";
  if (p.dias < 0) return `Vencida desde el ${fecha(p.proxima)} (${haceCuanto(-p.dias)})`;
  if (p.dias === 0) return "Toca hoy";
  return `Toca el ${fecha(p.proxima)}${p.dias <= 31 ? ` (en ${plural(p.dias, "día", "días")})` : ""}`;
}
function pastillaDosis(p) { const [t, cls] = ESTADO_DOSIS[p.estado]; return h("span", { class: `pastilla ${cls}` }, t); }
function resumenAnimal(a) { return [a.especie_texto, a.raza, a.sexo_texto, a.edad].filter(Boolean).join(" · "); }

function bloqueAnimales(c) {
  const lista = h("div", { class: "lista-animales" }, h("p", { class: "cargando" }, "Cargando…"));
  const detalle = h("div", { class: "detalle-animal" });
  const nuevo = h("button", { type: "button", class: "pequeno", onclick: () => dialogoAnimal(c, null, (r) => { estado.animalElegido = r.id; carga(); }) }, "Nuevo animal");
  const carga = intenta(async () => {
    const r = await api("GET", `/api/clientes/${c.id}/animales`);
    estado.especies = r.especies; estado.bajasAnimal = r.bajas;
    if (!r.animales.length) {
      lista.replaceChildren(h("div", { class: "vacio-grande" }, h("strong", {}, "Sin animales"),
        h("span", {}, "Da de alta sus animales: cada cita será de uno, con su peso, su cartilla de vacunas y su historia."),
        h("button", { type: "button", onclick: nuevo.onclick }, "Dar de alta el primero")));
      detalle.replaceChildren();
      return;
    }
    if (!r.animales.some((a) => a.id === estado.animalElegido)) estado.animalElegido = (r.animales.find((a) => !a.baja) || r.animales[0]).id;
    lista.replaceChildren(...r.animales.map((a) => {
      const urgente = a.proximas.find((p) => p.estado === "vencida") || a.proximas.find((p) => p.estado === "este_mes");
      return h("button", { type: "button", class: `tarjeta-animal${a.id === estado.animalElegido ? " elegido" : ""}${a.baja ? " de-baja" : ""}`, "aria-pressed": String(a.id === estado.animalElegido),
        onclick: () => { estado.animalElegido = a.id; carga(); } },
        h("span", { class: "icono-especie", "aria-hidden": "true" }, ICONO_ESPECIE[a.especie] || "🐾"),
        h("span", { class: "datos-animal" }, h("strong", {}, a.nombre), h("span", { class: "tenue pequeno" }, resumenAnimal(a)),
          a.peso ? h("span", { class: "tenue pequeno" }, `${num2(a.peso.peso_kg)} kg el ${fecha(a.peso.fecha)}`) : null),
        a.baja ? h("span", { class: "pastilla gris" }, a.baja_texto) : urgente ? h("span", { class: `pastilla ${ESTADO_DOSIS[urgente.estado][1]}` }, `${urgente.pauta}: ${urgente.estado === "vencida" ? "vencida" : `el ${fecha(urgente.proxima).slice(0, 5)}`}`) : null,
        a.alergias ? h("span", { class: "aviso-mini" }, `⚠ ${a.alergias}`) : null);
    }));
    vistaAnimal(c, estado.animalElegido, detalle, carga);
  });
  carga();
  return h("div", { class: "bloque-animales" },
    h("div", { class: "tarjeta" }, h("div", { class: "cabecera-bloque" }, h("h2", {}, "Animales"), nuevo), lista), detalle);
}

async function vistaAnimal(c, animalId, caja, recargaLista) {
  const r = await api("GET", `/api/animales/${animalId}`);
  const a = r.animal;
  const recibe = () => { recargaLista(); };
  const cabecera = h("div", { class: "tarjeta cabecera-animal" },
    h("span", { class: "icono-especie grande", "aria-hidden": "true" }, ICONO_ESPECIE[a.especie] || "🐾"),
    h("div", { class: "datos-cabecera" },
      h("h2", {}, a.nombre, a.baja ? h("span", { class: "pastilla gris" }, ` ${a.baja_texto} desde el ${fecha(a.baja_fecha)}`) : null),
      h("p", { class: "tenue" }, resumenAnimal(a) || a.especie_texto),
      h("dl", { class: "datos-animal-lista" },
        a.fecha_nacimiento ? [h("dt", {}, "Nacimiento"), h("dd", {}, `${a.nacimiento_aprox ? "Hacia el " : ""}${fecha(a.fecha_nacimiento)}`)] : null,
        [h("dt", {}, "Chip"), h("dd", { class: a.chip ? "cifra-chip" : "tenue" }, a.chip ? chipLegible(a.chip) : "Sin chip apuntado")],
        a.color ? [h("dt", {}, "Color o capa"), h("dd", {}, a.color)] : null,
        a.notas ? [h("dt", {}, "Notas"), h("dd", {}, a.notas)] : null),
      r.alertas.map((t) => h("p", { class: "alerta salud" }, "⚠ " + t))),
    h("div", { class: "acciones-cabecera" },
      h("button", { type: "button", class: "secundario", onclick: () => dialogoAnimal(c, r, recibe) }, "Cambiar datos"),
      !a.baja ? h("button", { type: "button", onclick: () => dialogoCita({ inicio: `${hoyISO()}T10:00`, cliente: { id: c.id, nombre: `${c.nombre} ${c.apellidos || ""}`.trim() }, animal_id: a.id }) }, "Dar cita") : null));
  const bloques = [bloquePeso(a, r, recibe), bloqueCartilla(c, a, r, recibe)];
  if (esClinico()) bloques.push(bloqueHistoria({ id: a.id, nombre: a.nombre, apellidos: `(${ICONO_ESPECIE[a.especie] ? a.especie_texto.toLowerCase() : ""} de ${c.nombre})`, base: `/api/animales/${a.id}` }));
  const visitas = h("div", { class: "tarjeta" }, h("h2", {}, "Visitas"),
    r.citas.length ? h("ul", { class: "lista-visitas" }, r.citas.slice(0, 12).map((x) => h("li", {}, h("strong", {}, fechaHora(x.inicio)), h("span", { class: "tenue pequeno" }, ` ${x.servicio} · ${x.persona}${x.estado === "no_vino" ? " · no vino" : x.estado === "pendiente" ? " · pendiente" : ""}`))))
      : h("p", { class: "tenue" }, a.baja ? "Sin visitas apuntadas." : "Todavía no ha venido."));
  bloques.push(visitas);
  caja.replaceChildren(cabecera, h("div", { class: "columnas modulos-ficha" }, bloques));
}

function bloquePeso(a, r, alGuardar) {
  const serie = r.pesos.map((p) => ({ fecha: p.fecha, valor: p.peso_kg }));
  const ult = r.pesos[r.pesos.length - 1];
  const boton = esClinico() && !a.baja ? h("button", { type: "button", class: "pequeno", onclick: () => dialogoPeso(a, null, alGuardar) }, "Apuntar peso") : null;
  const tabla = r.pesos.length ? h("details", { class: "versiones" }, h("summary", {}, `Todas las pesadas (${r.pesos.length})`),
    h("table", { class: "tabla-tickets" }, h("thead", {}, h("tr", {}, h("th", {}, "Fecha"), h("th", { class: "num" }, "Peso"), h("th", {}, "Quién"), esClinico() ? h("th", { class: "no-imprimir" }, "") : null)),
      h("tbody", {}, [...r.pesos].reverse().map((p) => h("tr", {}, h("td", {}, fecha(p.fecha), p.corrige_id ? h("span", { class: "tenue pequeno" }, " (corregido)") : null, p.nota ? h("span", { class: "tenue pequeno nota-medida" }, p.nota) : null),
        h("td", { class: "num" }, `${num2(p.peso_kg)} kg`), h("td", { class: "tenue pequeno" }, p.persona),
        esClinico() ? h("td", { class: "no-imprimir" }, h("button", { type: "button", class: "secundario pequeno", onclick: () => dialogoPeso(a, p, alGuardar) }, "Corregir")) : null))))) : null;
  return h("div", { class: "tarjeta bloque-peso" }, h("div", { class: "cabecera-bloque" }, h("h2", {}, "Peso"), boton),
    ult ? h("p", { class: "tenue pequeno" }, `Última pesada: ${fecha(ult.fecha)} · ${ult.persona}`) : h("div", { class: "vacio-grande" }, h("strong", {}, "Sin pesar"), h("span", {}, "Pésalo en cada visita: verás su evolución en una gráfica (y la dosis de lo que se le dé por peso).")),
    serie.length ? graficaMedida(serie, { etiqueta: "Peso", unidad: "kg", decimales: 2, plural: "pesadas", titulo: "Peso en la última pesada" }, null) : null, tabla);
}

function dialogoPeso(a, corrige, alGuardar) {
  const form = h("form", { class: "form-medicion" },
    h("div", { class: "cabecera-dialogo" }, h("div", {}, h("span", { class: "tenue pequeno" }, corrige ? `Corregir el peso del ${fecha(corrige.fecha)}` : "Apuntar peso"), h("h2", {}, a.nombre))),
    corrige ? h("p", { class: "tenue pequeno" }, "El peso anterior no se borra: queda guardado y la gráfica usa este.") : null,
    h("div", { class: "fila" },
      h("label", {}, "Peso (kg)", h("input", { name: "peso_kg", inputmode: "decimal", autocomplete: "off", required: true, value: corrige ? num2(corrige.peso_kg) : "", placeholder: "Por ejemplo: 4,35" })),
      h("div", { class: "campo" }, h("span", { class: "etiqueta-campo" }, "Fecha"), campoFecha("fecha", corrige ? corrige.fecha : hoyISO(), { etiqueta: "Fecha del peso", hasta: hoyISO() }))),
    h("label", {}, "Nota", h("input", { name: "nota", maxlength: 300, placeholder: "Opcional: por ejemplo, después de comer" })),
    h("div", { class: "acciones" }, h("button", { type: "button", class: "secundario", onclick: cierraDialogo }, "Cancelar"), h("button", { type: "submit" }, "Guardar peso")));
  form.addEventListener("submit", intenta(async (ev) => {
    ev.preventDefault();
    const peso = leeNumero(valor(form, "peso_kg"), "Peso");
    if (peso === null) throw new Error("Escribe el peso en kilos.");
    await api("POST", `/api/animales/${a.id}/pesos`, { peso_kg: peso, fecha: valor(form, "fecha") || null, nota: valor(form, "nota") || null, corrige_id: corrige ? corrige.id : null });
    cierraDialogo(); avisa(`Peso guardado: ${num2(peso)} kg.`); alGuardar();
  }));
  abreDialogo(form);
  form.querySelector("input[name=peso_kg]").focus();
}

function bloqueCartilla(c, a, r, alGuardar) {
  const k = r.cartilla;
  const boton = esClinico() && !a.baja ? h("button", { type: "button", class: "pequeno", onclick: () => dialogoDosis(a, k, null, alGuardar) }, "Apuntar vacuna o desparasitación") : null;
  const proximas = k.proximas.map((p) => h("li", { class: `proxima-dosis ${p.estado}` },
    h("div", {}, h("strong", {}, p.pauta), h("span", { class: "tenue pequeno" }, `${p.tipo_texto} · última el ${fecha(p.ultima)}`)),
    h("div", { class: "cuando-dosis" }, pastillaDosis(p), h("span", { class: "pequeno" }, cuandoDosis(p)),
      p.avisado_en ? h("span", { class: "tenue pequeno" }, `Avisado el ${fecha(p.avisado_en.slice(0, 10))} (${p.avisado_por})`) : null)));
  const tabla = k.dosis.length ? h("details", { class: "versiones" }, h("summary", {}, `Todas las dosis (${k.dosis.length})`),
    h("div", { class: "tabla-desliza" }, h("table", { class: "tabla-tickets" },
      h("thead", {}, h("tr", {}, h("th", {}, "Fecha"), h("th", {}, "Qué"), h("th", {}, "Producto y lote"), h("th", {}, "Próxima"), h("th", {}, "Quién"), esClinico() ? h("th", { class: "no-imprimir" }, "") : null)),
      h("tbody", {}, k.dosis.map((d) => h("tr", {}, h("td", {}, fecha(d.fecha), d.corrige_id ? h("span", { class: "tenue pequeno" }, " (corregida)") : null),
        h("td", {}, d.pauta, d.nota ? h("span", { class: "tenue pequeno nota-medida" }, d.nota) : null), h("td", { class: "pequeno" }, [d.producto, d.lote ? `lote ${d.lote}` : null].filter(Boolean).join(" · ") || "—"),
        h("td", {}, d.proxima ? fecha(d.proxima) : "—"), h("td", { class: "tenue pequeno" }, d.persona),
        esClinico() ? h("td", { class: "no-imprimir" }, h("button", { type: "button", class: "secundario pequeno", onclick: () => dialogoDosis(a, k, d, alGuardar) }, "Corregir")) : null)))))) : null;
  return h("div", { class: "tarjeta bloque-cartilla" }, h("div", { class: "cabecera-bloque" }, h("h2", {}, "Cartilla"), boton),
    // De baja (fallecido, otro dueño o ya no viene): no se anuncia lo que «toca»; queda el historial (D6).
    a.baja ? h("p", { class: "tenue" }, `De baja: ya no se le avisa de ninguna dosis.${k.dosis.length ? " Su historial de dosis sigue aquí." : ""}`)
    : k.proximas.length ? h("ul", { class: "lista-proximas" }, proximas)
      : h("div", { class: "vacio-grande" }, h("strong", {}, "Cartilla vacía"), h("span", {}, "Apunta sus vacunas y desparasitaciones (también las que trae en su cartilla de papel): la próxima dosis se calcula sola y sale en «Hoy» cuando toca.")),
    tabla);
}

function dialogoDosis(a, k, corrige, alGuardar) {
  const pautas = k.pautas;
  if (!pautas.length) { avisa("No hay pautas para esta especie. Dirección las pone en Gestión.", true); return; }
  const sel = h("select", { name: "pauta_id", required: true }, pautas.map((p) => h("option", { value: String(p.id), selected: corrige ? p.id === corrige.pauta_id : false }, `${p.nombre} · ${p.tipo_texto.toLowerCase()}`)));
  const fechaDosis = campoFecha("fecha", corrige ? corrige.fecha : hoyISO(), { etiqueta: "Fecha de la dosis", hasta: hoyISO(), alCambiar: () => calcula() });
  const proxima = campoFecha("proxima", "", { etiqueta: "Próxima dosis", vacia: true, desde: Number(hoyISO().slice(0, 4)) - 1, hasta: Number(hoyISO().slice(0, 4)) + 5 });
  const sinProxima = h("input", { type: "checkbox", name: "sin_proxima" });
  const explica = h("p", { class: "tenue pequeno" });
  let tocada = false;
  const calcula = () => {
    const p = pautas.find((x) => String(x.id) === sel.value);
    if (!p) return;
    const base = valor(form, "fecha") || hoyISO();
    if (!tocada) proxima.poner(sumarDias(base, p.intervalo_dias));
    explica.textContent = `Según la pauta, la siguiente va a los ${p.intervalo_dias} días${p.intervalo_ejemplo ? " (intervalo de ejemplo: dirección lo ajusta en Gestión)" : ""}. Puedes cambiar la fecha.`;
  };
  proxima.addEventListener("change", () => { tocada = true; });
  sel.addEventListener("change", () => { tocada = false; calcula(); });
  sinProxima.addEventListener("change", () => { proxima.hidden = sinProxima.checked; });
  const form = h("form", { class: "form-dosis" },
    h("div", { class: "cabecera-dialogo" }, h("div", {}, h("span", { class: "tenue pequeno" }, corrige ? `Corregir la dosis del ${fecha(corrige.fecha)}` : "Apuntar en la cartilla"), h("h2", {}, a.nombre))),
    corrige ? h("p", { class: "tenue pequeno" }, "La dosis anterior no se borra: queda guardada y la cartilla usa esta.") : null,
    h("label", {}, "Vacuna o desparasitación", sel),
    h("div", { class: "fila" },
      h("div", { class: "campo" }, h("span", { class: "etiqueta-campo" }, "Fecha"), fechaDosis),
      h("div", { class: "campo" }, h("span", { class: "etiqueta-campo" }, "Próxima dosis"), proxima)),
    h("div", { class: "fila" },
      h("label", {}, "Producto (opcional)", h("input", { name: "producto", maxlength: 80, value: corrige ? corrige.producto || "" : "" })),
      h("label", {}, "Lote (opcional)", h("input", { name: "lote", maxlength: 40, value: corrige ? corrige.lote || "" : "" }))),
    h("label", { class: "casilla" }, sinProxima, "Sin próxima dosis (era la última)"),
    explica,
    h("label", {}, "Nota", h("input", { name: "nota", maxlength: 300, placeholder: "Opcional", value: corrige ? corrige.nota || "" : "" })),
    h("div", { class: "acciones" }, h("button", { type: "button", class: "secundario", onclick: cierraDialogo }, "Cancelar"), h("button", { type: "submit" }, "Guardar en la cartilla")));
  form.addEventListener("submit", intenta(async (ev) => {
    ev.preventDefault();
    const r = await api("POST", `/api/animales/${a.id}/dosis`, { pauta_id: Number(sel.value), fecha: valor(form, "fecha") || null,
      producto: valor(form, "producto") || null, lote: valor(form, "lote") || null, sin_proxima: sinProxima.checked,
      proxima: sinProxima.checked ? null : valor(form, "proxima") || null, nota: valor(form, "nota") || null, corrige_id: corrige ? corrige.id : null });
    const p = r.cartilla.proximas.find((x) => x.dosis_id === r.id);
    cierraDialogo(); avisa(p && p.proxima ? `Guardado. Próxima dosis: ${fecha(p.proxima)}.` : "Guardado en la cartilla."); alGuardar();
  }));
  abreDialogo(form);
  calcula();
}

function dialogoAnimal(c, r, alGuardar) {
  const a = r ? r.animal : {};
  const especies = estado.especies || {};
  const form = h("form", { class: "form-animal" },
    h("div", { class: "cabecera-dialogo" }, h("div", {}, h("span", { class: "tenue pequeno" }, r ? "Datos del animal" : `Nuevo animal de ${c.nombre}`), h("h2", {}, r ? a.nombre : "Alta de animal"))),
    h("div", { class: "fila" },
      h("label", {}, "Nombre", h("input", { name: "nombre", required: true, maxlength: 60, value: a.nombre || "" })),
      h("label", {}, "Especie", h("select", { name: "especie", required: true }, h("option", { value: "" }, "Elige"), Object.entries(especies).map(([k, v]) => h("option", { value: k, selected: k === a.especie }, v)))),
      h("label", {}, "Raza", h("input", { name: "raza", maxlength: 60, value: a.raza || "", placeholder: "Opcional (o «mestizo»)" }))),
    h("div", { class: "fila" },
      h("label", {}, "Sexo", h("select", { name: "sexo" }, h("option", { value: "" }, "Sin saber"), h("option", { value: "macho", selected: a.sexo === "macho" }, "Macho"), h("option", { value: "hembra", selected: a.sexo === "hembra" }, "Hembra"))),
      h("label", { class: "casilla" }, h("input", { type: "checkbox", name: "esterilizado", checked: !!a.esterilizado }), "Castrado o esterilizado"),
      h("div", { class: "campo" }, h("span", { class: "etiqueta-campo" }, "Nacimiento"), campoFecha("fecha_nacimiento", a.fecha_nacimiento || "", { etiqueta: "Fecha de nacimiento", vacia: true, desde: Number(hoyISO().slice(0, 4)) - 30, hasta: hoyISO() })),
      h("label", { class: "casilla" }, h("input", { type: "checkbox", name: "nacimiento_aprox", checked: !!a.nacimiento_aprox }), "Fecha aproximada")),
    h("div", { class: "fila" },
      h("label", {}, "Chip (15 cifras)", h("input", { name: "chip", inputmode: "numeric", maxlength: 30, value: chipLegible(a.chip), placeholder: "Opcional", autocomplete: "off" })),
      h("label", {}, "Color o capa", h("input", { name: "color", maxlength: 60, value: a.color || "" })),
      !r && esClinico() ? h("label", {}, "Peso hoy (kg)", h("input", { name: "peso_kg", inputmode: "decimal", autocomplete: "off", placeholder: "Opcional" })) : null),
    h("label", {}, "Alergias (salen como aviso en cada cita)", h("input", { name: "alergias", maxlength: 300, value: a.alergias || "", placeholder: "Medicamentos, alimentos… o «Ninguna conocida»" })),
    h("label", {}, "Notas", h("textarea", { name: "notas", rows: 2, maxlength: 1000 }, a.notas || "")),
    r ? h("label", {}, "Baja", h("select", { name: "baja" }, h("option", { value: "" }, "De alta"), Object.entries(estado.bajasAnimal || r.bajas).map(([k, v]) => h("option", { value: k, selected: k === a.baja }, v)))) : null,
    r ? h("p", { class: "tenue pequeno" }, "Un animal no se borra: si fallece, cambia de dueño o deja de venir, se da de baja y su historia se queda.") : null,
    h("div", { class: "acciones" }, h("button", { type: "button", class: "secundario", onclick: cierraDialogo }, "Cancelar"), h("button", { type: "submit" }, r ? "Guardar" : "Dar de alta")));
  form.addEventListener("submit", intenta(async (ev) => {
    ev.preventDefault();
    const datos = { nombre: valor(form, "nombre"), especie: valor(form, "especie"), sexo: valor(form, "sexo") || null,
      esterilizado: form.elements.esterilizado.checked, nacimiento_aprox: form.elements.nacimiento_aprox.checked };
    for (const k of ["raza", "fecha_nacimiento", "chip", "color", "alergias", "notas"]) datos[k] = valor(form, k) || null;
    if (!datos.especie) throw new Error("Elige la especie.");
    if (r) { datos.baja = valor(form, "baja") || null; datos.huella_vista = a.huella; }
    else if (form.elements.peso_kg) { const p = leeNumero(valor(form, "peso_kg"), "Peso"); if (p !== null) datos.peso_kg = p; }
    const res = r ? await api("PATCH", `/api/animales/${a.id}`, datos) : await api("POST", `/api/clientes/${c.id}/animales`, datos);
    const quedan = (res && res.citas_pendientes) || [];
    cierraDialogo();
    if (quedan.length) avisa(`Datos guardados. Ojo: ${datos.nombre} tiene ${plural(quedan.length, "cita pendiente", "citas pendientes")} (la primera, ${fechaCorta(quedan[0].inicio)}): anúlalas desde la agenda si ya no va a venir.`, true);
    else avisa(r ? "Datos guardados." : `${datos.nombre} dado de alta.`);
    alGuardar(res);
  }));
  abreDialogo(form);
  form.elements.nombre.focus();
}

// ---------- taller (T2, TA10): vehículos del cliente, ficha del vehículo, dueños y kilómetros ----------
// La ITV y la revisión se apuntan a mano: el programa no las calcula (no se ha leído la norma de la ITV).
function km(n) { return n === null || n === undefined ? "—" : `${String(n).replace(/\B(?=(\d{3})+(?!\d))/g, ".")} km`; }
function placa(v) { return v.matricula ? h("span", { class: "placa" }, v.matricula) : h("span", { class: "placa sin" }, "Sin matrícula"); }
const AVISO_FECHA = { pasada: ["Pasada", "mal"], pronto: ["Pronto", "aviso"], al_dia: ["", "gris"] };
// En la ficha: la fecha y, si ya ha pasado o cae en los próximos 30 días, una pastilla que lo dice.
function avisoFecha(iso, aviso) {
  if (!iso) return h("span", { class: "tenue" }, "Sin apuntar");
  const [t, clase] = AVISO_FECHA[aviso] || ["", "gris"];
  return [fecha(iso), t ? h("span", { class: `pastilla ${clase}` }, ` ${t}`) : null];
}
function resumenVehiculo(v) { return [v.version, v.combustible_texto, v.anio, v.color].filter(Boolean).join(" · "); }

function bloqueVehiculos(c) {
  const lista = h("div", { class: "lista-animales lista-vehiculos" }, h("p", { class: "cargando" }, "Cargando…"));
  const detalle = h("div", { class: "detalle-animal" });
  const nuevo = h("button", { type: "button", class: "pequeno", onclick: () => dialogoVehiculo(c, null, (r) => { estado.vehiculoElegido = r.id; carga(); }) }, "Nuevo vehículo");
  const carga = intenta(async () => {
    const r = await api("GET", `/api/clientes/${c.id}/vehiculos`);
    estado.combustibles = r.combustibles; estado.bajasVehiculo = r.bajas;
    if (!r.vehiculos.length) {
      lista.replaceChildren(h("div", { class: "vacio-grande" }, h("strong", {}, "Sin vehículos"),
        h("span", {}, "Da de alta su coche con la matrícula o el bastidor: tendrá su ficha con sus kilómetros, sus dueños y todas sus órdenes."),
        h("button", { type: "button", onclick: nuevo.onclick }, "Dar de alta el primero")));
      detalle.replaceChildren();
      return;
    }
    if (!r.vehiculos.some((v) => v.id === estado.vehiculoElegido)) estado.vehiculoElegido = (r.vehiculos.find((v) => !v.baja) || r.vehiculos[0]).id;
    lista.replaceChildren(...r.vehiculos.map((v) => {
      const urgente = v.itv_aviso === "pasada" ? ["ITV pasada", "mal"] : v.revision_aviso === "pasada" ? ["Revisión pasada", "mal"]
        : v.itv_aviso === "pronto" ? [`ITV el ${fecha(v.proxima_itv).slice(0, 5)}`, "aviso"] : v.revision_aviso === "pronto" ? [`Revisión el ${fecha(v.proxima_revision).slice(0, 5)}`, "aviso"] : null;
      return h("button", { type: "button", class: `tarjeta-animal tarjeta-vehiculo${v.id === estado.vehiculoElegido ? " elegido" : ""}${v.baja ? " de-baja" : ""}`, "aria-pressed": String(v.id === estado.vehiculoElegido),
        onclick: () => { estado.vehiculoElegido = v.id; carga(); } },
        placa(v),
        h("span", { class: "datos-animal" }, h("strong", {}, `${v.marca} ${v.modelo}`), h("span", { class: "tenue pequeno" }, resumenVehiculo(v) || (v.bastidor ? `Bastidor ${v.bastidor}` : "")),
          v.km ? h("span", { class: "tenue pequeno" }, `${km(v.km.km)} el ${fecha(v.km.fecha)}`) : null),
        v.baja ? h("span", { class: "pastilla gris" }, v.baja_texto) : urgente ? h("span", { class: `pastilla ${urgente[1]}` }, urgente[0]) : null);
    }));
    vistaVehiculo(c, estado.vehiculoElegido, detalle, carga);
  });
  carga();
  return h("div", { class: "bloque-animales" },
    h("div", { class: "tarjeta" }, h("div", { class: "cabecera-bloque" }, h("h2", {}, "Vehículos"), nuevo), lista), detalle);
}

async function vistaVehiculo(c, vehiculoId, caja, recargaLista) {
  const r = await api("GET", `/api/vehiculos/${vehiculoId}`);
  const v = r.vehiculo;
  const abierta = r.ordenes.find((o) => o.con_recepcion && !["entregado", "anulada"].includes(o.estado));
  const cabecera = h("div", { class: "tarjeta cabecera-animal cabecera-vehiculo" },
    placa(v),
    h("div", { class: "datos-cabecera" },
      h("h2", {}, `${v.marca} ${v.modelo}`, v.baja ? h("span", { class: "pastilla gris" }, ` ${v.baja_texto} desde el ${fecha(v.baja_fecha)}`) : null),
      h("p", { class: "tenue" }, resumenVehiculo(v) || "Sin versión, combustible ni año apuntados"),
      h("dl", { class: "datos-animal-lista" },
        [h("dt", {}, "Bastidor"), h("dd", { class: v.bastidor ? "cifra-chip" : "tenue" }, v.bastidor || "Sin apuntar")],
        [h("dt", {}, "Kilómetros"), h("dd", {}, v.km ? `${km(v.km.km)} (${fecha(v.km.fecha)})` : h("span", { class: "tenue" }, "Sin lectura"))],
        [h("dt", {}, "Próxima ITV"), h("dd", {}, avisoFecha(v.proxima_itv, v.itv_aviso))],
        [h("dt", {}, "Próxima revisión"), h("dd", {}, avisoFecha(v.proxima_revision, v.revision_aviso))],
        v.industrial ? [h("dt", {}, "Tipo"), h("dd", {}, "Vehículo industrial (garantía mínima de 15 días o 2.000 km, art. 16.2)")] : null,
        v.notas ? [h("dt", {}, "Notas"), h("dd", {}, v.notas)] : null),
      h("p", { class: "tenue pequeno" }, "La ITV y la revisión se apuntan a mano: el programa no las calcula.")),
    h("div", { class: "acciones-cabecera" },
      h("button", { type: "button", class: "secundario", onclick: () => dialogoVehiculo(c, r, recargaLista) }, "Cambiar datos"),
      tieneModulo("ordenes") && !v.baja && !abierta ? h("button", { type: "button", onclick: () => dialogoRecepcionNueva(v, recargaLista) }, "Recibir el coche") : null,
      abierta ? h("button", { type: "button", onclick: intenta(() => (abierta.estado === "recepcion" ? pantallaRecepcion : pantallaOrden)(abierta.id, recargaLista)) }, `Seguir con ${abierta.numero}`) : null,
      !v.baja ? h("button", { type: "button", class: "secundario", onclick: () => dialogoKm(v, null, recargaLista) }, "Apuntar kilómetros") : null,
      esGestion() && !v.baja ? h("button", { type: "button", class: "secundario", onclick: () => dialogoDueno(v, () => abreFicha(c.id)) }, "Cambiar de dueño") : null));
  const ordenes = h("div", { class: "tarjeta" }, h("h2", {}, "Órdenes de reparación"),
    r.ordenes.length ? h("ul", { class: "lista-visitas lista-ordenes" }, r.ordenes.map((o) => h("li", {},
      h("button", { type: "button", class: "enlace", onclick: intenta(() => (o.estado === "recepcion" && o.con_recepcion ? pantallaRecepcion : pantallaOrden)(o.id, recargaLista)) }, h("strong", {}, `${o.numero} · ${fecha(o.entrada.slice(0, 10))}`)),
      h("span", { class: "tenue pequeno" }, ` ${o.estado_texto}${o.km_entrada !== null ? ` · ${km(o.km_entrada)}` : ""}${o.motivo ? ` · ${o.motivo}` : ""}${o.de_otro_dueno ? ` · de ${o.cliente}` : ""}`),
      o.con_recepcion && !o.recepcion_firmada && o.estado !== "anulada" ? h("span", { class: "pastilla aviso" }, " Falta la firma") : null)))
      : h("p", { class: "tenue" }, tieneModulo("ordenes") && !v.baja ? "Todavía no ha entrado al taller. Con «Recibir el coche» se abre su primera orden." : "Todavía no tiene órdenes."));
  const kms = h("div", { class: "tarjeta" }, h("div", { class: "cabecera-bloque" }, h("h2", {}, "Kilómetros"),
      !v.baja ? h("button", { type: "button", class: "pequeno", onclick: () => dialogoKm(v, null, recargaLista) }, "Apuntar") : null),
    r.kms.length ? h("div", { class: "tabla-desliza" }, h("table", { class: "tabla-tickets" },
      h("thead", {}, h("tr", {}, h("th", {}, "Fecha"), h("th", { class: "num" }, "Kilómetros"), h("th", {}, "De dónde"), h("th", { class: "no-imprimir" }, h("span", { class: "solo-lector" }, "Acción")))),
      h("tbody", {}, [...r.kms].reverse().map((k) => h("tr", {},
        h("td", {}, fecha(k.fecha), k.corrige_id ? h("span", { class: "tenue pequeno" }, " (corregida)") : null, k.nota ? h("span", { class: "tenue pequeno nota-medida" }, k.nota) : null),
        h("td", { class: "num" }, km(k.km)),
        h("td", { class: "tenue pequeno" }, `${k.orden ? `Orden ${k.orden}` : r.origenes_km[k.origen]} · ${k.persona}`),
        h("td", { class: "no-imprimir" }, h("button", { type: "button", class: "secundario pequeno", onclick: () => dialogoKm(v, k, recargaLista) }, "Corregir")))))))
      : h("p", { class: "tenue" }, "Sin lecturas. Apunta los kilómetros cada vez que entre en el taller."));
  const duenos = h("div", { class: "tarjeta" }, h("h2", {}, "Dueños"),
    h("ol", { class: "lista-visitas" }, [...r.duenos].reverse().map((d) => h("li", {}, h("strong", {}, d.nombre),
      h("span", { class: "tenue pequeno" }, ` desde el ${fecha(d.desde)}${d.hasta ? ` hasta el ${fecha(d.hasta)}` : " · actual"}`)))),
    h("p", { class: "tenue pequeno" }, "Al cambiar de dueño, el coche se lleva su historia: kilómetros y órdenes."));
  caja.replaceChildren(cabecera, h("div", { class: "columnas modulos-ficha" }, ordenes, kms, duenos));
}

function dialogoVehiculo(c, r, alGuardar) {
  const v = r ? r.vehiculo : {};
  const combustibles = estado.combustibles || (r ? r.combustibles : {});
  const anioHoy = Number(hoyISO().slice(0, 4));
  const form = h("form", { class: "form-animal" },
    h("div", { class: "cabecera-dialogo" }, h("div", {}, h("span", { class: "tenue pequeno" }, r ? "Datos del vehículo" : `Nuevo vehículo de ${c.nombre}`), h("h2", {}, r ? `${v.marca} ${v.modelo}` : "Alta de vehículo"))),
    h("div", { class: "fila" },
      h("label", {}, "Matrícula", h("input", { name: "matricula", maxlength: 20, value: v.matricula || "", autocomplete: "off", autocapitalize: "characters", placeholder: "Por ejemplo: 0000 AEI" })),
      h("label", {}, "Bastidor", h("input", { name: "bastidor", maxlength: 30, value: v.bastidor || "", autocomplete: "off", autocapitalize: "characters", placeholder: "Opcional si hay matrícula" }))),
    h("p", { class: "tenue pequeno" }, "Con una de las dos basta. Se guardan en mayúsculas y sin espacios ni guiones; el programa no comprueba su formato."),
    h("div", { class: "fila" },
      h("label", {}, "Marca", h("input", { name: "marca", required: true, maxlength: 40, value: v.marca || "" })),
      h("label", {}, "Modelo", h("input", { name: "modelo", required: true, maxlength: 60, value: v.modelo || "" })),
      h("label", {}, "Versión o motor", h("input", { name: "version", maxlength: 60, value: v.version || "", placeholder: "Opcional" }))),
    h("div", { class: "fila" },
      h("label", {}, "Combustible", h("select", { name: "combustible" }, h("option", { value: "" }, "Sin decir"), Object.entries(combustibles).map(([k, t]) => h("option", { value: k, selected: k === v.combustible }, t)))),
      h("label", {}, "Año", h("input", { name: "anio", type: "number", min: 1900, max: anioHoy + 1, inputmode: "numeric", value: v.anio || "" })),
      h("label", {}, "Color", h("input", { name: "color", maxlength: 40, value: v.color || "" })),
      !r ? h("label", {}, "Kilómetros hoy", h("input", { name: "km", inputmode: "numeric", autocomplete: "off", placeholder: "Opcional" })) : null),
    h("div", { class: "fila" },
      h("div", { class: "campo" }, h("span", { class: "etiqueta-campo" }, "Próxima ITV"), campoFecha("proxima_itv", v.proxima_itv || "", { etiqueta: "Próxima ITV", vacia: true, desde: anioHoy - 2, hasta: `${anioHoy + 4}-12-31` })),
      h("div", { class: "campo" }, h("span", { class: "etiqueta-campo" }, "Próxima revisión"), campoFecha("proxima_revision", v.proxima_revision || "", { etiqueta: "Próxima revisión", vacia: true, desde: anioHoy - 2, hasta: `${anioHoy + 4}-12-31` }))),
    h("p", { class: "tenue pequeno" }, "Las fechas de la ITV y la revisión se apuntan a mano (las de la tarjeta de ITV o el libro de mantenimiento): el programa no las calcula."),
    h("label", {}, "Notas", h("textarea", { name: "notas", rows: 2, maxlength: 1000 }, v.notas || "")),
    h("label", { class: "casilla" }, h("input", { type: "checkbox", name: "industrial", checked: !!v.industrial }), "Vehículo industrial"),
    h("p", { class: "tenue pequeno" }, "La garantía mínima de la ley es de 15 días o 2.000 km en industriales y de 3 meses o 2.000 km en los demás (RD 1457/1986, art. 16.2). El RD no dice qué es un industrial: lo decides tú."),
    r ? h("label", {}, "Baja", h("select", { name: "baja" }, h("option", { value: "" }, "De alta"), Object.entries(estado.bajasVehiculo || r.bajas).map(([k, t]) => h("option", { value: k, selected: k === v.baja }, t)))) : null,
    r ? h("p", { class: "tenue pequeno" }, "Un vehículo no se borra: si se vende, va al desguace o deja de venir, se da de baja y su historia se queda.") : null,
    h("div", { class: "acciones" }, h("button", { type: "button", class: "secundario", onclick: cierraDialogo }, "Cancelar"), h("button", { type: "submit" }, r ? "Guardar" : "Dar de alta")));
  form.addEventListener("submit", intenta(async (ev) => {
    ev.preventDefault();
    const datos = { marca: valor(form, "marca"), modelo: valor(form, "modelo"), combustible: valor(form, "combustible") || null };
    for (const k of ["matricula", "bastidor", "version", "color", "notas", "proxima_itv", "proxima_revision"]) datos[k] = valor(form, k) || null;
    if (!datos.matricula && !datos.bastidor) throw new Error("Escribe la matrícula o el bastidor.");
    datos.anio = valor(form, "anio") ? Number(valor(form, "anio")) : null;
    datos.industrial = form.elements.industrial.checked;
    if (r) { datos.baja = valor(form, "baja") || null; datos.huella_vista = v.huella; }
    else if (valor(form, "km")) { const n = Number(valor(form, "km").replace(/[.\s]/g, "")); if (!Number.isInteger(n)) throw new Error("Kilómetros: escribe un número entero."); datos.km = n; }
    const res = r ? await api("PATCH", `/api/vehiculos/${v.id}`, datos) : await api("POST", `/api/clientes/${c.id}/vehiculos`, datos);
    cierraDialogo();
    avisa(r ? "Datos guardados." : `${datos.marca} ${datos.modelo} dado de alta.`);
    alGuardar(res);
  }));
  abreDialogo(form);
  form.elements.matricula.focus();
}

function dialogoKm(v, corrige, alGuardar) {
  const form = h("form", { class: "form-medicion" },
    h("div", { class: "cabecera-dialogo" }, h("div", {}, h("span", { class: "tenue pequeno" }, corrige ? `Corregir la lectura del ${fecha(corrige.fecha)}` : "Apuntar kilómetros"), h("h2", {}, v.descripcion))),
    corrige ? h("p", { class: "tenue pequeno" }, "La lectura anterior no se borra: queda guardada y la ficha usa esta.") : null,
    h("div", { class: "fila" },
      h("label", {}, "Kilómetros", h("input", { name: "km", inputmode: "numeric", autocomplete: "off", required: true, value: corrige ? String(corrige.km) : "", placeholder: "Los del cuadro" })),
      h("div", { class: "campo" }, h("span", { class: "etiqueta-campo" }, "Día"), campoFecha("fecha", corrige ? corrige.fecha : hoyISO(), { etiqueta: "Día de la lectura", hasta: hoyISO() }))),
    h("label", {}, "Nota", h("input", { name: "nota", maxlength: 300, placeholder: "Opcional (obligatoria si son menos que la anterior)" })),
    h("div", { class: "acciones" }, h("button", { type: "button", class: "secundario", onclick: cierraDialogo }, "Cancelar"), h("button", { type: "submit" }, "Guardar")));
  form.addEventListener("submit", intenta(async (ev) => {
    ev.preventDefault();
    const n = Number(valor(form, "km").replace(/[.\s]/g, ""));
    if (!Number.isInteger(n)) throw new Error("Kilómetros: escribe un número entero (por ejemplo, 125400).");
    await api("POST", `/api/vehiculos/${v.id}/km`, { km: n, fecha: valor(form, "fecha") || null, nota: valor(form, "nota") || null, corrige_id: corrige ? corrige.id : null });
    cierraDialogo(); avisa(corrige ? "Lectura corregida." : "Kilómetros apuntados."); alGuardar();
  }));
  abreDialogo(form);
  form.elements.km.focus();
}

function dialogoDueno(v, alGuardar) {
  const form = h("form", {},
    h("div", { class: "cabecera-dialogo" }, h("div", {}, h("span", { class: "tenue pequeno" }, "Cambiar de dueño"), h("h2", {}, v.descripcion))),
    h("p", { class: "tenue pequeno" }, `Ahora es de ${v.dueno.nombre}. El coche se lleva su historia (kilómetros y órdenes); el dueño anterior queda apuntado.`),
    selectorCliente(null),
    h("div", { class: "campo" }, h("span", { class: "etiqueta-campo" }, "Es suyo desde"), campoFecha("desde", hoyISO(), { etiqueta: "Desde", hasta: hoyISO() })),
    h("div", { class: "acciones" }, h("button", { type: "button", class: "secundario", onclick: cierraDialogo }, "Cancelar"), h("button", { type: "submit" }, "Cambiar de dueño")));
  form.addEventListener("submit", intenta(async (ev) => {
    ev.preventDefault();
    const cid = Number(valor(form, "cliente_id"));
    if (!cid) throw new Error("Elige el nuevo dueño.");
    const r = await api("POST", `/api/vehiculos/${v.id}/dueno`, { cliente_id: cid, desde: valor(form, "desde") || null });
    cierraDialogo(); avisa(`Ahora es de ${r.vehiculo.dueno.nombre}.`);
    estado.vehiculoElegido = v.id; estado.pestanaFicha = "sector"; abreFicha(cid);
  }));
  abreDialogo(form);
}

// ---------- taller: recepción del coche en la tablet (T3, TA2 y TA11) ----------
// Abrir la recepción abre la orden: kilómetros, combustible y a qué viene. Después, la inspección con la plantilla
// del taller, las fotos de lo que ya trae y la firma del cliente con el dedo. Firmada, ya no cambia.
const RESULTADO_CLASE = { bien: "bien", vigilar: "vigilar", cambiar: "cambiar" };
function nivelCombustible(valor, alElegir, soloVer = false) {
  const nombres = ["En reserva", "1/4", "1/2", "3/4", "Lleno"];
  const caja = h("div", { class: "nivel-combustible", role: "group", "aria-label": "Combustible o batería" });
  const pinta = (v) => caja.replaceChildren(...nombres.map((t, i) => h("button", { type: "button", class: `nivel${v !== null && v !== undefined && i <= v ? " lleno" : ""}${i === v ? " elegido" : ""}`, "aria-pressed": String(i === v), disabled: soloVer, title: t,
    onclick: () => { caja.valor = i; pinta(i); if (alElegir) alElegir(i); } }, h("span", {}, t))));
  caja.valor = valor; pinta(valor);
  return caja;
}

function dialogoRecepcionNueva(v, alAbrir) {
  const nivel = nivelCombustible(null);
  // T16 (F7 de la auditoría): si los kilómetros se acaban de apuntar hoy (al dar de alta el coche), vienen puestos.
  const ultimo = v.km ? `Última lectura: ${km(v.km.km)} el ${fecha(v.km.fecha)}` : "Sin lecturas anteriores";
  const form = h("form", { class: "form-recepcion" },
    h("div", { class: "cabecera-dialogo" }, h("div", {}, h("span", { class: "tenue pequeno" }, "Recibir el coche"), h("h2", {}, v.descripcion))),
    h("div", { class: "fila" },
      h("label", {}, "Kilómetros del cuadro", h("input", { name: "km", inputmode: "numeric", autocomplete: "off", required: true, placeholder: v.km ? String(v.km.km) : "", value: v.km && String(v.km.fecha).slice(0, 10) === hoyISO() ? String(v.km.km) : "" }), h("span", { class: "tenue pequeno" }, ultimo)),
      h("div", { class: "campo" }, h("span", { class: "etiqueta-campo" }, "Entrega prevista"), campoFecha("entrega", "", { etiqueta: "Entrega prevista", vacia: true, desde: Number(hoyISO().slice(0, 4)), hasta: `${Number(hoyISO().slice(0, 4)) + 1}-12-31` }))),
    h("div", { class: "campo" }, h("span", { class: "etiqueta-campo" }, "Combustible o batería"), nivel),
    h("label", {}, "A qué viene (lo que cuenta el cliente)", h("textarea", { name: "motivo", rows: 2, maxlength: 1000, required: true, placeholder: "Por ejemplo: ruido al frenar y revisión de los 120.000" })),
    h("label", {}, "Nota de los kilómetros", h("input", { name: "nota_km", maxlength: 300, placeholder: "Solo si son menos que la última lectura (cuadro cambiado…)" })),
    h("div", { class: "acciones" }, h("button", { type: "button", class: "secundario", onclick: cierraDialogo }, "Cancelar"), h("button", { type: "submit" }, "Abrir la orden y seguir")));
  form.addEventListener("submit", intenta(async (ev) => {
    ev.preventDefault();
    const n = Number(valor(form, "km").replace(/[.\s]/g, ""));
    if (!Number.isInteger(n)) throw new Error("Kilómetros: escribe un número entero (por ejemplo, 125400).");
    if (!valor(form, "motivo")) { form.elements.motivo.focus(); throw new Error("Escribe a qué viene el coche."); }
    const r = await api("POST", `/api/vehiculos/${v.id}/recepcion`, { km: n, combustible: nivel.valor ?? null, motivo: valor(form, "motivo"), entrega_prevista: valor(form, "entrega") || null, nota_km: valor(form, "nota_km") || null });
    avisa(`Orden ${r.orden.numero} abierta. Ahora, la inspección.`);
    if (alAbrir) alAbrir();
    pantallaRecepcion(r.id, alAbrir, r);
  }));
  abreDialogo(form);
  form.elements.km.focus();
}

async function pantallaRecepcion(ordenId, alCambiar, ya) {
  let r = ya || await api("GET", `/api/ordenes/${ordenId}/recepcion`);
  const recarga = async (nuevo) => { r = nuevo || await api("GET", `/api/ordenes/${ordenId}/recepcion`); pinta(); if (alCambiar) alCambiar(); };
  const caja = h("div", { class: "pantalla-recepcion" });
  const zona = lienzoFirma();
  const pinta = () => {
    const o = r.orden, rec = r.recepcion, firmada = rec.firmada, anulada = o.estado === "anulada", cerrada = firmada || anulada || o.estado === "entregado";
    const cab = h("div", { class: "cabecera-dialogo cabecera-recepcion" },
      placa(r.vehiculo),
      h("div", {}, h("span", { class: "tenue pequeno" }, `Orden ${o.numero} · ${o.estado_texto}${firmada ? ` · recepción firmada el ${fecha(rec.firmado_en.slice(0, 10))}` : ""}`),
        h("h2", {}, `${r.vehiculo.marca} ${r.vehiculo.modelo}`), h("span", { class: "tenue" }, nombreDeCliente(r.cliente))),
      h("div", { class: "cuenta-inspeccion", "aria-label": "Resumen de la inspección" },
        ["bien", "vigilar", "cambiar"].map((k) => h("span", { class: `pastilla ${RESULTADO_CLASE[k]}` }, `${r.cuenta[k]} ${r.resultados[k].toLowerCase()}`)),
        r.cuenta.sin_revisar ? h("span", { class: "pastilla gris" }, `${r.cuenta.sin_revisar} sin revisar`) : null));
    // 1. Datos de la entrada
    const nivel = nivelCombustible(o.combustible_cuartos, null, cerrada);
    const datos = h("form", { class: "tarjeta bloque-recepcion" },
      h("h3", {}, "1. Entrada"),
      h("div", { class: "fila" },
        h("label", {}, "Kilómetros", h("input", { name: "km", inputmode: "numeric", value: String(o.km_entrada), disabled: cerrada })),
        h("div", { class: "campo" }, h("span", { class: "etiqueta-campo" }, "Combustible o batería"), nivel)),
      h("label", {}, "A qué viene", h("textarea", { name: "motivo", rows: 2, maxlength: 1000, disabled: cerrada }, o.motivo || "")),
      h("div", { class: "fila" },
        h("label", {}, "Lo que deja en el coche", h("input", { name: "objetos", maxlength: 500, value: rec.objetos || "", disabled: cerrada, placeholder: "Silla infantil, gafas de sol, llave de la rueda…" })),
        h("label", {}, "Observaciones", h("input", { name: "observaciones", maxlength: 2000, value: rec.observaciones || "", disabled: cerrada, placeholder: "Opcional" }))),
      !cerrada ? h("div", { class: "acciones" }, h("button", { type: "submit", class: "secundario" }, "Guardar la entrada")) : null);
    datos.addEventListener("submit", intenta(async (ev) => {
      ev.preventDefault();
      const cambio = { combustible: nivel.valor ?? null, motivo: valor(datos, "motivo"), objetos: valor(datos, "objetos") || null, observaciones: valor(datos, "observaciones") || null };
      const n = Number(valor(datos, "km").replace(/[.\s]/g, ""));
      if (!Number.isInteger(n)) throw new Error("Kilómetros: escribe un número entero.");
      if (n !== o.km_entrada) cambio.km = n;
      await recarga(await api("PATCH", `/api/ordenes/${ordenId}/recepcion`, cambio)); avisa("Entrada guardada.");
    }));
    // 2. Inspección con la plantilla del taller
    const grupos = [];
    for (const p of r.puntos) { if (!grupos.length || grupos[grupos.length - 1][0] !== p.grupo) grupos.push([p.grupo, []]); grupos[grupos.length - 1][1].push(p); }
    const filaPunto = (p) => {
      const nota = h("input", { class: "nota-punto", maxlength: 300, value: p.nota || "", placeholder: "Nota", "aria-label": `Nota de ${p.nombre}`, disabled: cerrada });
      const marca = intenta(async (resultado) => recarga(await api("PUT", `/api/ordenes/${ordenId}/recepcion/puntos/${p.id}`, { resultado, nota: nota.value.trim() || null })));
      nota.addEventListener("change", () => marca(p.resultado));
      const botones = h("div", { class: "botones-punto", role: "group", "aria-label": p.nombre }, ["bien", "vigilar", "cambiar"].map((k) =>
        h("button", { type: "button", class: `${RESULTADO_CLASE[k]}`, "aria-pressed": String(p.resultado === k), disabled: cerrada,
          onclick: () => marca(p.resultado === k ? null : k) }, r.resultados[k])));
      const alPresupuesto = p.resultado === "cambiar" && !anulada
        ? (p.en_presupuesto ? h("span", { class: "pastilla conf" }, "En el presupuesto") : rec.al_presupuesto ? botonPresupuesto(p) : null)
        : null;
      return h("li", { class: `punto-inspeccion${p.resultado ? " " + RESULTADO_CLASE[p.resultado] : ""}` },
        h("span", { class: "nombre-punto" }, p.nombre), botones, nota, alPresupuesto);
    };
    const botonPresupuesto = (p) => {
      const sel = h("select", { "aria-label": `Servicio para ${p.nombre}` }, h("option", { value: "" }, "Sin servicio: por horas"),
        r.servicios.map((sv) => h("option", { value: sv.id }, r.sin_importes ? sv.nombre : `${sv.nombre} · ${euros(sv.precio_cent)}`)));
      const horas = h("input", { class: "corto", inputmode: "decimal", placeholder: "Horas", "aria-label": "Horas de mano de obra" });
      sel.addEventListener("change", () => { horas.hidden = !!sel.value; });
      const d = h("details", { class: "al-presupuesto" }, h("summary", {}, "Al presupuesto"),
        h("div", { class: "fila-compacta" }, sel, horas, h("button", { type: "button", class: "pequeno", onclick: intenta(async () => {
          const cuerpo = {};
          if (sel.value) cuerpo.servicio_id = Number(sel.value);
          else {
            const hh = Number(horas.value.replace(",", "."));
            if (!(hh > 0)) { horas.focus(); throw new Error("Elige un servicio o escribe las horas (por ejemplo, 1,5)."); }
            cuerpo.mano_obra_decimas = Math.round(hh * 10);
          }
          await recarga((await api("POST", `/api/ordenes/${ordenId}/recepcion/puntos/${p.id}/presupuesto`, cuerpo)));
          avisa(`«${p.nombre}» pasa al presupuesto.`);
        }) }, "Pasar")));
      return d;
    };
    // T16 (F8 de la auditoría): 23 de los 58 toques de la recepción eran marcar «bien» punto a punto. «El resto, bien»
    // marca solo los que siguen sin tocar; cada uno se puede cambiar después con su botón.
    const restoBien = () => {
      const sin = r.puntos.filter((p) => !p.resultado);
      if (cerrada || !sin.length) return null;
      return h("div", { class: "acciones" }, h("button", { type: "button", class: "secundario", onclick: intenta(async () => {
        let ultimo = null;
        for (const p of sin) ultimo = await api("PUT", `/api/ordenes/${ordenId}/recepcion/puntos/${p.id}`, { resultado: "bien", nota: p.nota || null });
        await recarga(ultimo);
        avisa(`${plural(sin.length, "punto marcado", "puntos marcados")} como «${r.resultados.bien}». Se puede cambiar cada uno.`);
      }) }, `El resto, ${r.resultados.bien.toLowerCase()} (${sin.length})`));
    };
    const inspeccion = h("div", { class: "tarjeta bloque-recepcion" }, h("h3", {}, "2. Inspección"),
      h("p", { class: "tenue pequeno" }, "Toca «bien», «vigilar» o «cambiar» en cada punto. Lo que quede sin tocar sale como «sin revisar». Lo que está en «cambiar» pasa al presupuesto con un toque."),
      restoBien(),
      grupos.map(([g, lista]) => h("section", { class: "grupo-inspeccion" }, h("h4", {}, g), h("ul", { class: "lista-puntos" }, lista.map(filaPunto)))));
    // 3. Fotos de lo que ya trae
    const entrada = h("input", { type: "file", class: "oculto-archivo", accept: "image/jpeg,image/png,image/webp", capture: "environment", "aria-label": "Hacer o elegir una foto" });
    // T16 (F16): el campo del navegador («Choose File», en su idioma) dentro de un botón con el estilo del programa.
    const elegida = h("span", { class: "tenue pequeno" }, "Sin foto elegida");
    entrada.addEventListener("change", () => { elegida.textContent = entrada.files[0] ? entrada.files[0].name : "Sin foto elegida"; });
    const botonFoto = h("label", { class: "boton secundario boton-archivo" }, "Hacer o elegir foto", entrada);
    const zonaFoto = h("input", { maxlength: 60, placeholder: "Dónde: puerta trasera izquierda, paragolpes…", "aria-label": "Zona de la foto" });
    const subir = intenta(async () => {
      const archivo = entrada.files[0];
      if (!archivo) throw new Error("Haz o elige una foto.");
      const contenido = await reducirImagen(archivo);
      await recarga(await api("POST", `/api/ordenes/${ordenId}/fotos`, { contenido_base64: contenido, zona: zonaFoto.value.trim() || null }));
      entrada.value = ""; zonaFoto.value = ""; avisa("Foto guardada.");
    });
    const fotos = h("div", { class: "tarjeta bloque-recepcion" }, h("h3", {}, "3. Fotos de cómo llega"),
      r.fotos.length ? h("div", { class: "fotos-recepcion" }, r.fotos.map((f, i) => h("figure", {},
        imagenProtegida(`/api/ordenes/${ordenId}/fotos/${f.id}`, `Foto ${i + 1}${f.zona ? ": " + f.zona : ""}`, "foto-recepcion"),
        h("figcaption", { class: "pequeno" }, `${i + 1}. ${f.zona || "Sin zona"}`),
        !cerrada ? h("button", { type: "button", class: "enlace pequeno", onclick: intenta(async () => {
          if (!(await confirma(`¿Quitar la foto ${i + 1}?`, [f.zona ? `${f.zona}.` : "Sin zona.", "Todavía no está firmada: no sale en el documento."], "Quitar la foto", true))) return;
          await recarga(await api("DELETE", `/api/ordenes/${ordenId}/fotos/${f.id}`));
        }) }, "Quitar") : null)))
        : h("p", { class: "tenue" }, cerrada ? "Entró sin fotos." : "Sin fotos. Haz una de cada golpe o arañazo que ya traiga: así nadie discute después."),
      !cerrada ? h("div", { class: "fila-compacta subir-foto" }, botonFoto, elegida, zonaFoto, h("button", { type: "button", class: "secundario", onclick: subir }, "Guardar la foto")) : null);
    // Para el presupuesto (T4 lo convierte en el presupuesto con su contenido legal)
    const trabajos = r.trabajos.length ? h("div", { class: "tarjeta bloque-recepcion" }, h("h3", {}, "Para el presupuesto"),
      h("ul", { class: "lista-visitas" }, r.trabajos.map((t) => h("li", { class: t.estado === "rechazado" ? "retirado" : null }, h("strong", {}, t.descripcion),
        h("span", { class: "tenue pequeno" }, ` ${t.mano_obra_decimas ? `${String(t.mano_obra_decimas / 10).replace(".", ",")} h · ` : ""}${r.sin_importes ? "" : `${euros(t.precio_cent)} · `}${t.estado}`)))),
      h("p", { class: "tenue pequeno" }, "Son propuestas: el presupuesto que firma el cliente se hace en «Presupuesto y depósito».")) : null;
    const presupuesto = anulada || r.sin_importes ? null : h("div", { class: "tarjeta bloque-recepcion" }, h("h3", {}, "5. Presupuesto y depósito"),
      h("p", { class: "tenue pequeno" }, "Presupuesto escrito (o renuncia firmada) y resguardo de depósito del coche, como pide el RD 1457/1986, art. 14."),
      h("div", { class: "acciones" }, h("button", { type: "button", class: "secundario", onclick: intenta(() => pantallaPresupuesto(ordenId, { vehiculo: r.vehiculo, cliente: r.cliente }, () => pantallaRecepcion(ordenId, alCambiar), alCambiar)) }, "Presupuesto y depósito")));
    // 4. Firma
    const noFirma = h("input", { type: "checkbox" });
    const motivo = h("input", { maxlength: 300, placeholder: "Por ejemplo: lo trae la grúa; el cliente firma al recogerlo" });
    const etiquetaMotivo = h("label", { hidden: true }, "Por qué no firma (sale en el documento)", motivo);
    noFirma.addEventListener("change", () => { etiquetaMotivo.hidden = !noFirma.checked; zona.hidden = noFirma.checked; });
    const firma = firmada
      ? h("div", { class: "tarjeta bloque-recepcion firmada" }, h("h3", {}, "4. Firma"),
        h("p", {}, rec.con_firma ? `✍ Firmada por el cliente el ${fecha(rec.firmado_en.slice(0, 10))} a las ${rec.firmado_en.slice(11, 16)}.` : `Sin firma del cliente: ${rec.sin_firma_motivo}.`),
        h("button", { type: "button", onclick: intenta(async () => verDocumentoRecepcion(await api("GET", `/api/ordenes/${ordenId}/recepcion/documento`), () => pantallaRecepcion(ordenId, alCambiar))) }, "Ver el documento firmado"))
      : cerrada ? null
        : h("div", { class: "tarjeta bloque-recepcion" }, h("h3", {}, "4. Firma del cliente"),
          h("p", { class: "tenue pequeno" }, `El cliente firma que el coche entra como dice esta pantalla. Se guardan la fecha, la hora, quién lo recibe (${estado.yo.nombre}) y la huella de cada foto. Después ya no se cambia.`),
          zona, h("div", { class: "fila-compacta" }, h("button", { type: "button", class: "enlace", onclick: () => zona.lienzo.borrar() }, "Borrar y repetir"),
            h("label", { class: "casilla" }, noFirma, "El cliente no está para firmar")), etiquetaMotivo,
          h("div", { class: "acciones" }, h("button", { type: "button", onclick: intenta(async () => {
            const cuerpo = { huella_vista: r.huella };
            if (noFirma.checked) {
              if (motivo.value.trim().length < 5) { motivo.focus(); throw new Error("Escribe por qué no firma el cliente."); }
              cuerpo.sin_firma_motivo = motivo.value.trim();
            } else {
              if (zona.lienzo.trazos < 5) throw new Error("Falta la firma del cliente.");
              cuerpo.firma_png_base64 = zona.lienzo.toDataURL("image/png");
            }
            if (r.cuenta.sin_revisar && !(await confirma(`¿Firmar con ${plural(r.cuenta.sin_revisar, "punto", "puntos")} sin revisar?`, ["Salen en el documento como «sin revisar».", "Después ya no se pueden marcar."], "Firmar igualmente"))) return;
            const doc = await api("POST", `/api/ordenes/${ordenId}/recepcion/firma`, cuerpo).catch((e) => { if (e.cambiado) pantallaRecepcion(ordenId, alCambiar); throw e; });
            avisa("Recepción firmada y guardada.");
            if (alCambiar) alCambiar();
            verDocumentoRecepcion(doc, () => pantallaRecepcion(ordenId, alCambiar));
          }) }, "Firmar la recepción")));
    caja.replaceChildren(...limpia([cab,
      anulada ? h("p", { class: "alerta" }, "Esta orden está anulada.") : null,
      datos, inspeccion, fotos, trabajos, firma, presupuesto,
      h("div", { class: "acciones no-imprimir" },
        esGestion() && o.estado === "recepcion" ? h("button", { type: "button", class: "secundario peligro-suave", onclick: () => dialogoAnularOrden(o, () => pantallaRecepcion(ordenId, alCambiar)) }, "Anular la orden") : null,
        h("button", { type: "button", class: "secundario", onclick: intenta(() => pantallaOrden(ordenId, alCambiar)) }, "Ver la orden"),
        h("span", { class: "hueco-acciones" }),
        h("button", { type: "button", class: "secundario", onclick: cierraDialogo }, cerrada ? "Cerrar" : "Seguir después"))]));
  };
  pinta();
  abreDialogo(caja);
}

function verDocumentoRecepcion(x, volver) {
  const centro = estado.cat.centro;
  abreDialogo(h("article", { class: "documento-factura documento-consentimiento documento-recepcion" },
    h("div", { class: "cabecera-doc" },
      h("div", { class: "emisor" }, h("strong", {}, centro.nombre), centro.nif ? h("span", {}, "NIF " + centro.nif) : null, centro.direccion ? h("span", {}, centro.direccion) : null),
      h("div", { class: "titulo-factura" }, h("span", { class: "tenue" }, "Recepción del vehículo"), h("strong", {}, `Orden ${x.numero}`), h("span", {}, fechaHora(x.firmado_en)))),
    h("div", { class: "texto-firmado" }, x.documento),
    x.firma ? h("div", { class: "bloque-firma" }, h("img", { class: "firma", src: x.firma, alt: "Firma del cliente" }),
      h("div", { class: "pie-firma" }, h("span", {}, `Firmado con el dedo en la tablet el ${fecha(x.firmado_en.slice(0, 10))} a las ${x.firmado_en.slice(11, 19)}`)))
      : h("p", { class: "alerta" }, `Sin firma del cliente: ${x.sin_firma_motivo}.`),
    h("p", { class: `huella ${x.integro ? "integra" : "rota"}` },
      x.integro ? "✓ Comprobado: el texto, la firma y las fotos son los mismos que el día de la recepción." : "⚠ Las huellas no cuadran: el documento, la firma o alguna foto han cambiado después de firmar.",
      h("span", { class: "codigo" }, ` Huella SHA-256 del texto: ${x.documento_sha256}`))),
  h("div", { class: "acciones no-imprimir" },
    volver ? h("button", { type: "button", class: "secundario", onclick: volver }, "Volver a la orden") : null,
    h("span", { class: "hueco-acciones" }),
    h("button", { type: "button", class: "secundario", onclick: () => window.print() }, "Imprimir o guardar como PDF"),
    h("button", { type: "button", onclick: cierraDialogo }, "Cerrar")));
}

function dialogoAnularOrden(o, volver) {
  const form = h("form", {},
    h("div", { class: "cabecera-dialogo" }, h("div", {}, h("span", { class: "tenue pequeno" }, "Anular la orden"), h("h2", {}, o.numero))),
    h("p", { class: "tenue pequeno" }, "La orden no se borra: queda anulada con el motivo y quién lo hizo. Los kilómetros apuntados se quedan en la ficha del coche."),
    h("label", {}, "Por qué se anula", h("input", { name: "nota", required: true, minlength: 5, maxlength: 300, placeholder: "Por ejemplo: abierta en el coche equivocado" })),
    h("div", { class: "acciones" }, h("button", { type: "button", class: "secundario", onclick: volver }, "Volver"), h("button", { type: "submit", class: "peligro" }, "Anular")));
  form.addEventListener("submit", intenta(async (ev) => {
    ev.preventDefault();
    await api("POST", `/api/ordenes/${o.id}/anular`, { nota: valor(form, "nota") });
    avisa(`Orden ${o.numero} anulada.`); volver();
  }));
  abreDialogo(form);
  form.elements.nota.focus();
}


// --- Taller (T4, TA6 y TA7): presupuesto escrito, renuncia y resguardo de depósito (RD 1457/1986, art. 14) ---
async function pantallaPresupuesto(ordenId, ctx, volver, alCambiar) {
  let r = await api("GET", `/api/ordenes/${ordenId}/presupuesto`);
  const caja = h("div", { class: "pantalla-recepcion pantalla-presupuesto" });
  const recarga = async (nuevo) => { r = nuevo || await api("GET", `/api/ordenes/${ordenId}/presupuesto`); pinta(); if (alCambiar) alCambiar(); };
  const nombreCliente = `${ctx.cliente.nombre} ${ctx.cliente.apellidos || ""}`.trim();
  const horasTexto = (d) => `${String(d / 10).replace(".", ",")} h`;
  const lineaTexto = (t) => t.tipo === "pieza" ? `${t.cantidad} × ${euros(t.precio_unit_cent)}` : (t.mano_obra_decimas ? horasTexto(t.mano_obra_decimas) : "Mano de obra");
  const firmante = (texto) => {
    const nombre = h("input", { maxlength: 120, value: nombreCliente, autocomplete: "off", "aria-label": "Quién firma" });
    const autorizado = h("input", { type: "checkbox" });
    const zona = lienzoFirma();
    const caja2 = h("div", { class: "firmante" }, h("p", { class: "tenue pequeno" }, texto),
      h("div", { class: "fila" }, h("label", {}, "Quién firma", nombre), h("label", { class: "casilla" }, autorizado, "Firma otra persona en nombre del cliente")),
      zona, h("button", { type: "button", class: "enlace", onclick: () => zona.lienzo.borrar() }, "Borrar y repetir"));
    return { caja: caja2, leer: () => {
      if (nombre.value.trim().length < 2) { nombre.focus(); throw new Error("Escribe quién firma."); }
      if (zona.lienzo.trazos < 5) throw new Error("Falta la firma.");
      return { firmante_nombre: nombre.value.trim(), autorizado: autorizado.checked, firma_png_base64: zona.lienzo.toDataURL("image/png") };
    } };
  };
  const firmaTaller = () => {
    const zona = lienzoFirma();
    return { caja: h("div", { class: "firmante" }, h("p", { class: "tenue pequeno" }, `Firma ${estado.yo.nombre} por el taller.`), zona,
      h("button", { type: "button", class: "enlace", onclick: () => zona.lienzo.borrar() }, "Borrar y repetir")),
    leer: () => { if (zona.lienzo.trazos < 5) throw new Error("Falta la firma del taller."); return zona.lienzo.toDataURL("image/png"); } };
  };
  const verDoc = (tipo, id) => intenta(async () => verDocumentoTaller(await api("GET", `/api/ordenes/${ordenId}/documentos/${tipo}${id ? `?id=${id}` : ""}`), () => pantallaPresupuesto(ordenId, ctx, volver, alCambiar)));
  const pinta = () => {
    const o = r.orden, aceptado = r.presupuestos.find((p) => p.estado === "aceptado");
    const presentado = r.presupuestos.find((p) => p.estado === "presentado" && !p.caducado);
    const puedeCambiar = esGestion() && !["entregado", "anulada"].includes(o.estado);
    const cab = h("div", { class: "cabecera-dialogo cabecera-recepcion" }, placa(ctx.vehiculo),
      h("div", {}, h("span", { class: "tenue pequeno" }, `Orden ${o.numero} · ${o.estado_texto}`), h("h2", {}, "Presupuesto y depósito"),
        h("span", { class: "tenue" }, `${ctx.vehiculo.marca} ${ctx.vehiculo.modelo} · ${nombreCliente}`)));
    const semaforo = h("div", { class: "tarjeta bloque-recepcion" },
      h("p", {}, h("span", { class: `pastilla ${r.puede_trabajar ? "conf" : "aviso"}` }, r.puede_trabajar ? "Se puede trabajar" : "Todavía no se trabaja"), " ", r.motivo_trabajar),
      h("p", {}, h("span", { class: `pastilla ${r.puede_entregar ? "conf" : "aviso"}` }, r.puede_entregar ? "Depósito acreditado" : "Sin resguardo"), " ", r.motivo_entregar));
    const faltan = r.faltan.length ? h("div", { class: "alerta" }, h("strong", {}, "Antes de presentar falta:"), h("ul", {}, r.faltan.map((x) => h("li", {}, x)))) : null;
    // 1. Trabajos
    const tipo = h("select", { "aria-label": "Tipo" }, h("option", { value: "mano_obra" }, "Mano de obra"), h("option", { value: "pieza" }, "Pieza"));
    const servicio = h("select", { "aria-label": "Servicio" }, h("option", { value: "" }, "Sin servicio: escribo qué y las horas"), r.servicios.map((sv) => h("option", { value: sv.id }, `${sv.nombre} · ${euros(sv.precio_cent)}`)));
    const producto = h("select", { "aria-label": "Pieza del almacén", hidden: true }, h("option", { value: "" }, "Pieza que no está en el almacén"), r.productos.map((pr) => h("option", { value: pr.id }, `${pr.nombre} · ${euros(pr.precio_cent)}`)));
    const descripcion = h("input", { maxlength: 300, placeholder: "Qué se hace o qué pieza", "aria-label": "Descripción" });
    const horas = h("input", { class: "corto", inputmode: "decimal", placeholder: "Horas", "aria-label": "Horas de mano de obra" });
    const cantidad = h("input", { class: "corto", inputmode: "numeric", value: "1", hidden: true, "aria-label": "Cantidad" });
    const precio = h("input", { class: "corto", inputmode: "decimal", placeholder: "Precio €", hidden: true, "aria-label": "Precio por unidad" });
    const ajusta = () => {
      const pieza = tipo.value === "pieza";
      servicio.hidden = pieza; producto.hidden = !pieza; cantidad.hidden = !pieza;
      horas.hidden = pieza || !!servicio.value; descripcion.hidden = pieza ? !!producto.value : !!servicio.value;
      precio.hidden = !pieza || !!producto.value;
    };
    [tipo, servicio, producto].forEach((x) => x.addEventListener("change", ajusta)); ajusta();
    const anadir = intenta(async () => {
      const cuerpo = { tipo: tipo.value };
      if (tipo.value === "mano_obra") {
        if (servicio.value) cuerpo.servicio_id = Number(servicio.value);
        else {
          cuerpo.descripcion = descripcion.value.trim();
          const hh = Number(horas.value.replace(",", "."));
          if (!(hh > 0)) { horas.focus(); throw new Error("Escribe las horas (por ejemplo, 1,5)."); }
          cuerpo.mano_obra_decimas = Math.round(hh * 10);
        }
      } else {
        cuerpo.cantidad = aEntero(cantidad.value);
        if (!(cuerpo.cantidad >= 1)) { cantidad.focus(); throw new Error("Cuántas piezas son: un número entero. Medio litro se apunta como 1, con su precio."); }
        if (producto.value) cuerpo.producto_id = Number(producto.value);
        else {
          cuerpo.descripcion = descripcion.value.trim();
          const c = aCent(precio.value);
          if (!Number.isInteger(c) || c < 0) { precio.focus(); throw new Error("Escribe el precio por unidad."); }
          cuerpo.precio_unit_cent = c;
        }
      }
      await recarga(await api("POST", `/api/ordenes/${ordenId}/trabajos`, cuerpo));
      descripcion.value = ""; horas.value = ""; precio.value = ""; cantidad.value = "1"; avisa("Añadido.");
    });

    const trabajos = h("div", { class: "tarjeta bloque-recepcion" }, h("h3", {}, "1. Trabajos y piezas"),
      r.trabajos.length ? h("ul", { class: "lista-visitas" }, r.trabajos.map((t) => h("li", { class: t.estado === "rechazado" ? "retirado" : null },
        h("strong", {}, `${t.tipo === "pieza" ? "Pieza: " : ""}${t.descripcion}`),
        h("span", { class: "tenue pequeno" }, ` ${lineaTexto(t)} · ${euros(t.precio_cent)} · ${ESTADO_TRABAJO_TALLER(t)}${t.viene_de_orden ? ` · rechazado en ${t.viene_de_orden}` : ""} `),
        t.estado === "propuesto" && puedeCambiar && !aceptado ? h("button", { type: "button", class: "enlace pequeno", onclick: intenta(async () => {
          if (!(await confirma(`¿Quitar «${t.descripcion}»?`, ["Queda como quitado: no sale en el próximo presupuesto.", "Un presupuesto ya presentado no cambia."], "Quitar", true))) return;
          await recarga(await api("DELETE", `/api/ordenes/${ordenId}/trabajos/${t.id}`));
        }) }, "Quitar") : null)))
        : h("p", { class: "tenue" }, "Sin trabajos. Añade la mano de obra y las piezas, o pásalos desde la inspección («Al presupuesto»)."),
      aceptado ? h("p", {}, h("strong", {}, `Aceptado: ${euros(aceptado.aceptado_cent ?? aceptado.total_cent)}`), h("span", { class: "tenue pequeno" }, aceptado.aceptado_cent !== null && aceptado.aceptado_cent < aceptado.total_cent ? ` IVA incluido, de ${euros(aceptado.total_cent)} presupuestados` : " IVA incluido"))
        : h("p", {}, h("strong", {}, `Propuesto: ${euros(r.total_propuesto_cent)}`), h("span", { class: "tenue pequeno" }, " IVA incluido")),
      puedeCambiar && !aceptado ? h("div", { class: "fila-compacta" }, tipo, servicio, producto, descripcion, horas, cantidad, precio, h("button", { type: "button", class: "secundario", onclick: anadir }, "Añadir")) : null);
    // Lo que el cliente rechazó en otras visitas de este coche (TA8): se le vuelve a ofrecer una vez.
    const antes = r.rechazados_antes.length && puedeCambiar && !aceptado ? h("div", { class: "tarjeta bloque-recepcion rechazados-antes" }, h("h3", {}, "Rechazado en otras visitas"),
      h("p", { class: "tenue pequeno" }, "No lo quiso la otra vez. Ofrécelo: si lo añades, va al próximo presupuesto con el precio de entonces."),
      h("ul", { class: "lista-visitas" }, r.rechazados_antes.map((t) => h("li", {},
        h("strong", {}, `${t.tipo === "pieza" ? "Pieza: " : ""}${t.descripcion}`),
        h("span", { class: "tenue pequeno" }, ` ${lineaTexto(t)} · ${euros(t.precio_cent)} · ${t.orden_numero}, ${fecha(t.orden_entrada.slice(0, 10))} `),
        h("button", { type: "button", class: "pequeno secundario", onclick: intenta(async () => {
          await recarga(await api("POST", `/api/ordenes/${ordenId}/trabajos/recuperar`, { trabajo_id: t.id }));
          avisa(`«${t.descripcion}» añadido al presupuesto.`);
        }) }, "Añadir otra vez"))))) : null;
    // 2. Presentar el presupuesto
    let presentar = null;
    if (puedeCambiar && !aceptado && !r.renuncia) {
      const domicilio = h("input", { maxlength: 300, value: r.domicilio_sugerido || "", placeholder: "Calle, número, código postal y población", "aria-label": "Domicilio del cliente" });
      const entrega = h("input", { class: "corto", inputmode: "numeric", value: "1", "aria-label": "Días hábiles hasta la entrega" });
      const validez = h("input", { class: "corto", inputmode: "numeric", value: String(r.validez_minima), "aria-label": "Validez en días hábiles" });
      const ft = firmaTaller();
      presentar = h("div", { class: "tarjeta bloque-recepcion" }, h("h3", {}, presentado ? "2. Presentar otro presupuesto (sustituye al actual)" : "2. Presentar el presupuesto"),
        h("p", { class: "tenue pequeno" }, `Lleva los trabajos propuestos, el NIF y el domicilio del taller, los datos del cliente y del coche, la entrega prevista y la validez. Vale como mínimo ${r.validez_minima} días hábiles (art. 14.1): de lunes a viernes, sin los festivos del taller.`),
        h("label", {}, "Domicilio del cliente", domicilio),
        h("div", { class: "fila" }, h("label", {}, "Entrega: días hábiles desde que acepta", entrega), h("label", {}, "Validez (días hábiles)", validez)),
        ft.caja,
        h("div", { class: "acciones" }, h("button", { type: "button", onclick: intenta(async () => {
          const cuerpo = { cliente_domicilio: domicilio.value.trim() || null, entrega_dias_habiles: Number(entrega.value), validez_dias_habiles: Number(validez.value), firma_taller_png_base64: ft.leer(), huella_vista: r.huella };
          if (!Number.isInteger(cuerpo.validez_dias_habiles) || cuerpo.validez_dias_habiles < r.validez_minima) { validez.focus(); throw new Error(`La validez es de ${r.validez_minima} días hábiles como mínimo (RD 1457/1986, art. 14.1).`); }
          let res;
          try { res = await api("POST", `/api/ordenes/${ordenId}/presupuestos`, cuerpo); } catch (e) { if (e.cambiado) { r = await api("GET", `/api/ordenes/${ordenId}/presupuesto`); pinta(); } throw e; }
          avisa(`Presupuesto ${res.documento.numero} presentado.`); r = res; pinta(); if (alCambiar) alCambiar();
          verDocumentoTaller(res.documento, () => pantallaPresupuesto(ordenId, ctx, volver, alCambiar));
        }) }, "Firmar por el taller y presentar")));
    }
    // 3. Presupuestos presentados y la firma del cliente
    const lista = r.presupuestos.length ? h("div", { class: "tarjeta bloque-recepcion" }, h("h3", {}, "3. Presupuestos"),
      h("ul", { class: "lista-visitas" }, r.presupuestos.map((p) => h("li", { class: ["rechazado", "sustituido"].includes(p.estado) || p.caducado ? "retirado" : null },
        h("button", { type: "button", class: "enlace", onclick: verDoc("presupuesto", p.id) }, h("strong", {}, p.numero)),
        h("span", { class: "tenue pequeno" }, ` · ${euros(p.total_cent)} · ${p.estado_texto}${p.estado === "presentado" ? ` · vale hasta el ${fecha(p.valido_hasta)}` : ""}${p.estado === "aceptado" ? ` · acepta ${p.firmante_nombre} · entrega prevista ${fecha(p.entrega_prevista)}` : ""}${p.nota_decision ? ` · ${p.nota_decision}` : ""}`)))),
      presentado && esGestion() ? (() => {
        const f = firmante(`El cliente acepta con su firma lo que marque del presupuesto ${presentado.numero}. Con ella se puede empezar la reparación de lo aceptado (art. 14.5); lo que no marque queda rechazado y se le ofrece en la próxima visita.`);
        const marcas = presentado.lineas.map((ln) => ({ ln, caja: h("input", { type: "checkbox", checked: true, "aria-label": `Acepta ${ln.descripcion}` }) }));
        const suma = h("strong", {});
        const cuenta = () => { const si = marcas.filter((m) => m.caja.checked); suma.textContent = `Acepta ${euros(si.reduce((a, m) => a + m.ln.precio_cent, 0))} de ${euros(presentado.total_cent)}`; };
        marcas.forEach((m) => m.caja.addEventListener("change", cuenta)); cuenta();
        const elige = h("div", { class: "bloque-recepcion" }, h("p", { class: "tenue pequeno" }, "Marca lo que acepta (aceptación por partes):"),
          h("ul", { class: "lista-acepta" }, marcas.map((m) => h("li", {}, h("label", { class: "acepta-linea" }, m.caja,
            h("span", {}, `${m.ln.tipo === "pieza" ? "Pieza: " : ""}${m.ln.descripcion}`), h("span", { class: "tenue pequeno" }, ` ${lineaTexto(m.ln)}`), h("span", { class: "importe" }, euros(m.ln.precio_cent)))))),
          h("p", {}, suma, h("span", { class: "tenue pequeno" }, " IVA incluido")));
        const nota = h("input", { maxlength: 300, placeholder: "Opcional: por qué no lo acepta", "aria-label": "Nota del rechazo" });
        return h("div", { class: "bloque-recepcion" }, h("h4", {}, "Firma del cliente"), elige, f.caja,
          h("div", { class: "acciones" },
            h("div", { class: "fila-compacta" }, nota, h("button", { type: "button", class: "secundario peligro-suave", onclick: intenta(async () => {
              if (!(await confirma(`¿El cliente no acepta ${presentado.numero}?`, ["Sus trabajos quedan rechazados.", "El coche se le devuelve como entró (art. 14.4)."], "No lo acepta", true))) return;
              await recarga(await api("POST", `/api/presupuestos-taller/${presentado.id}/rechazar`, { nota: nota.value.trim() || null }));
            }) }, "No lo acepta")),
            h("span", { class: "hueco-acciones" }),
            h("button", { type: "button", onclick: intenta(async () => {
              const elegidos = marcas.filter((m) => m.caja.checked).map((m) => m.ln.trabajo_id);
              if (!elegidos.length) throw new Error("No ha marcado nada: si no acepta ningún trabajo, toca «No lo acepta».");
              const res = await api("POST", `/api/presupuestos-taller/${presentado.id}/aceptar`, { ...f.leer(), trabajos: elegidos });
              avisa(`Presupuesto ${presentado.numero} aceptado${elegidos.length < marcas.length ? " en parte" : ""}.`); r = res; pinta(); if (alCambiar) alCambiar();
              verDocumentoTaller(res.documento, () => pantallaPresupuesto(ordenId, ctx, volver, alCambiar));
            }) }, "Acepta y firma")));
      })() : null) : null;
    // 4. Renuncia
    let renuncia = null;
    if (r.renuncia) {
      renuncia = h("div", { class: "tarjeta bloque-recepcion firmada" }, h("h3", {}, "Renuncia al presupuesto"),
        h("p", {}, `✍ Firmada por ${r.renuncia.firmante_nombre} el ${fechaHora(r.renuncia.firmado_en)}. Encarga: ${r.renuncia.encargo}`),
        h("button", { type: "button", class: "secundario", onclick: verDoc("renuncia") }, "Ver la renuncia firmada"));
    } else if (puedeCambiar && !aceptado && !presentado && !r.presupuestos.some((p) => p.estado === "presentado")) {
      const encargo = h("textarea", { rows: 2, maxlength: 1000, placeholder: "Lo que encarga el cliente, por ejemplo: cambiar las pastillas delanteras" });
      const f = firmante("El cliente tiene derecho a un presupuesto escrito. Si no lo quiere, firma aquí que renuncia (art. 14.5).");
      renuncia = h("details", { class: "tarjeta bloque-recepcion" }, h("summary", {}, "El cliente no quiere presupuesto"),
        h("label", {}, "Lo que encarga (sale en la renuncia)", encargo), f.caja,
        h("div", { class: "acciones" }, h("button", { type: "button", onclick: intenta(async () => {
          if (encargo.value.trim().length < 5) { encargo.focus(); throw new Error("Escribe lo que encarga el cliente."); }
          const res = await api("POST", `/api/ordenes/${ordenId}/renuncia`, { encargo: encargo.value.trim(), ...f.leer() });
          avisa("Renuncia firmada."); r = res; pinta(); if (alCambiar) alCambiar();
          verDocumentoTaller(res.documento, () => pantallaPresupuesto(ordenId, ctx, volver, alCambiar));
        }) }, "Firmar la renuncia")));
    }
    // 5. Resguardo de depósito
    const listaResguardos = r.resguardos.length ? h("ul", { class: "lista-visitas" }, r.resguardos.map((x) => h("li", {},
      h("button", { type: "button", class: "enlace", onclick: verDoc("resguardo", x.id) }, h("strong", {}, x.numero)),
      h("span", { class: "tenue pequeno" }, ` · ${r.finalidades[x.finalidad]} · emitido el ${fechaHora(x.emitido_en)} · entrega prevista ${fecha(x.entrega_prevista.slice(0, 10))}`)))) : null;
    let resguardo;
    if (aceptado) {
      resguardo = h("div", { class: "tarjeta bloque-recepcion firmada" }, h("h3", {}, "4. Resguardo de depósito"),
        h("p", {}, `El presupuesto ${aceptado.numero}, firmado por el taller y el cliente, hace de resguardo de depósito (art. 14.7).`), listaResguardos);
    } else {
      const finalidad = h("select", { "aria-label": "Para qué se queda el coche" }, h("option", { value: "presupuesto" }, "Para hacer el presupuesto"),
        r.renuncia ? h("option", { value: "reparacion", selected: true }, "Para la reparación") : null);
      const cuando = h("input", { type: "date", value: sumarDias(hoyISO(), 1), "aria-label": "Fecha prevista" });
      const domicilio = h("input", { maxlength: 300, value: r.domicilio_sugerido || "", placeholder: "Domicilio del cliente", "aria-label": "Domicilio del cliente" });
      const ft = firmaTaller();
      resguardo = h("div", { class: "tarjeta bloque-recepcion" }, h("h3", {}, "4. Resguardo de depósito"),
        h("p", { class: "tenue pequeno" }, "Si el coche se queda en el taller, el cliente se lleva el resguardo: lo enseña para recoger el presupuesto y el coche (art. 14.7). El presupuesto aceptado ya hace de resguardo."),
        listaResguardos,
        puedeCambiar ? [h("div", { class: "fila" }, h("label", {}, "El coche se queda", finalidad), h("label", {}, "Fecha prevista (del presupuesto o del coche)", cuando)),
          h("label", {}, "Domicilio del cliente", domicilio), ft.caja,
          h("div", { class: "acciones" }, h("button", { type: "button", class: "secundario", onclick: intenta(async () => {
            if (!cuando.value) { cuando.focus(); throw new Error("Escribe la fecha prevista."); }
            const res = await api("POST", `/api/ordenes/${ordenId}/resguardos`, { finalidad: finalidad.value, entrega_prevista: cuando.value, cliente_domicilio: domicilio.value.trim() || null, firma_taller_png_base64: ft.leer() });
            avisa(`Resguardo ${res.documento.numero} emitido.`); r = res; pinta(); if (alCambiar) alCambiar();
            verDocumentoTaller(res.documento, () => pantallaPresupuesto(ordenId, ctx, volver, alCambiar));
          }) }, "Firmar por el taller y emitir el resguardo"))] : null);
    }
    caja.replaceChildren(...limpia([cab, faltan, semaforo, trabajos, antes, presentar, lista, renuncia, resguardo,
      h("p", { class: "tenue pequeno" }, "Borrador sin revisión legal. Hecho siguiendo el RD 1457/1986, art. 14 (BOE). El coste del presupuesto (14.3) todavía no está; las averías ocultas (14.6) se apuntan en la orden."),
      h("div", { class: "acciones no-imprimir" }, volver ? h("button", { type: "button", class: "secundario", onclick: volver }, "Volver") : null,
        h("button", { type: "button", class: "secundario", onclick: intenta(() => pantallaOrden(ordenId, alCambiar)) }, "Ver la orden"),
        h("span", { class: "hueco-acciones" }), h("button", { type: "button", class: "secundario", onclick: cierraDialogo }, "Cerrar"))]));
  };
  pinta();
  abreDialogo(caja);
}

function verDocumentoTaller(x, volver) {
  const TITULO = { presupuesto: "Presupuesto", renuncia: "Renuncia al presupuesto", resguardo: "Resguardo de depósito", entrega: "Entrega del vehículo", procedencia: "Conformidad para una pieza que no es nueva" };
  const cuando = x.presentado_en || x.firmado_en || x.emitido_en;
  const firma = (src, pie) => h("div", { class: "bloque-firma" }, h("img", { class: "firma", src, alt: pie }), h("div", { class: "pie-firma" }, h("span", {}, pie)));
  abreDialogo(h("article", { class: "documento-factura documento-consentimiento documento-recepcion" },
    h("div", { class: "cabecera-doc" },
      h("div", { class: "titulo-factura" }, h("span", { class: "tenue" }, TITULO[x.tipo]), h("strong", {}, ["renuncia", "entrega", "procedencia"].includes(x.tipo) ? `Orden ${x.orden}` : x.numero), h("span", {}, fechaHora(cuando)))),
    h("div", { class: "texto-firmado" }, x.documento),
    x.firma_taller ? firma(x.firma_taller, "Firma del taller") : null,
    x.tipo === "renuncia" ? firma(x.firma_cliente, `Firma del cliente, ${fechaHora(x.firmado_en)}`) : null,
    x.tipo === "entrega" ? firma(x.firma_cliente, `Firma de quien lo recoge, ${fechaHora(x.firmado_en)}`) : null,
    x.tipo === "procedencia" ? firma(x.firma_cliente, `Conformidad del cliente, ${fechaHora(x.firmado_en)}`) : null,
    x.tipo === "presupuesto" && x.aceptacion ? [h("div", { class: "texto-firmado" }, x.aceptacion), firma(x.firma_cliente, `Firma de aceptación, ${fechaHora(x.aceptado_en)}`)] : null,
    h("p", { class: `huella ${x.integro ? "integra" : "rota"}` },
      x.integro ? "✓ Comprobado: el texto y las firmas son los mismos que cuando se firmaron." : "⚠ Las huellas no cuadran: el documento o alguna firma han cambiado después de firmar.",
      h("span", { class: "codigo" }, ` Huella SHA-256 del texto: ${x.documento_sha256}`))),
  h("div", { class: "acciones no-imprimir" },
    volver ? h("button", { type: "button", class: "secundario", onclick: volver }, "Volver") : null,
    h("span", { class: "hueco-acciones" }),
    h("button", { type: "button", class: "secundario", onclick: () => window.print() }, "Imprimir o guardar como PDF"),
    h("button", { type: "button", onclick: cierraDialogo }, "Cerrar")));
}

// --- Taller (T5, TA1 primera versión y TA8): la orden de reparación con sus estados y la entrega del coche ---
// Todo el equipo ve la orden y mueve el trabajo (esperando piezas, listo); recepción y el jefe de taller entregan el
// coche con el resguardo a la vista (RD 1457/1986, art. 14.7.2) o, si se ha perdido, con la identificación (14.7.3).
const CAMINO_ORDEN = [["recepcion", "Recepción"], ["esperando_aceptacion", "Esperando aceptación"], ["en_taller", "En el taller"], ["esperando_piezas", "Esperando piezas"], ["listo", "Listo"], ["entregado", "Entregado"]];
const CLASE_ESTADO_ORDEN = { recepcion: "gris", esperando_aceptacion: "aviso", en_taller: "conf", esperando_piezas: "en", listo: "ok", entregado: "gris", anulada: "mal" };
const ESTADO_TRABAJO_TALLER = (t) => t.estado === "aceptado" ? "Aceptado" : t.estado === "propuesto" ? "Propuesto" : t.rechazo === "cliente" ? "No lo quiso el cliente" : "Quitado";

async function pantallaOrden(ordenId, alCambiar, ya) {
  let r = ya || await api("GET", `/api/ordenes/${ordenId}`);
  const caja = h("div", { class: "pantalla-recepcion pantalla-orden" });
  const recarga = async (nuevo) => { r = nuevo || await api("GET", `/api/ordenes/${ordenId}`); pinta(); if (alCambiar) alCambiar(); };
  const vuelve = () => pantallaOrden(ordenId, alCambiar);
  recarga.vuelve = vuelve;  // para los diálogos que tapan la orden (anular un cobro)
  const pinta = () => {
    const o = r.orden, cerrada = ["entregado", "anulada"].includes(o.estado);
    const nombre = nombreDeCliente(r.cliente);
    const cab = h("div", { class: "cabecera-dialogo cabecera-recepcion" }, placa(r.vehiculo),
      h("div", {}, h("span", { class: "tenue pequeno" }, `Orden ${o.numero} · entró el ${fecha(o.entrada.slice(0, 10))}${o.km_entrada !== null ? ` con ${km(o.km_entrada)}` : ""}`),
        h("h2", {}, `${r.vehiculo.marca} ${r.vehiculo.modelo}`), h("span", { class: "tenue" }, `${nombre}${r.cliente && r.cliente.telefono ? ` · ${tel(r.cliente.telefono)}` : ""}`)),
      h("span", { class: `pastilla grande ${CLASE_ESTADO_ORDEN[o.estado]}` }, o.estado_texto));
    // Dónde está el coche: el camino de la orden con el paso de ahora marcado.
    const hecho = new Set(r.historia.map((x) => x.hasta).concat(["recepcion"]));
    const camino = o.estado === "anulada" ? h("p", { class: "alerta" }, `Orden anulada: ${(r.historia.at(-1) || {}).nota || ""}`)
      : h("ol", { class: "camino-orden", "aria-label": "Estados de la orden" }, CAMINO_ORDEN.map(([k, t]) => h("li", { class: k === o.estado ? "actual" : hecho.has(k) ? "hecho" : null, "aria-current": k === o.estado ? "step" : null }, t)));
    const motivo = o.motivo ? h("p", {}, h("strong", {}, "A qué viene: "), o.motivo, o.entrega_prevista ? h("span", { class: "tenue" }, ` · entrega prevista ${fecha(o.entrega_prevista.slice(0, 10))}`) : null) : null;
    // Los pasos que se pueden dar ahora
    const nota = h("input", { maxlength: 300, placeholder: "Nota (qué pieza se espera, qué falta…)", "aria-label": "Nota del cambio de estado" });
    const paso = (x) => h("button", { type: "button", class: x.hasta === "anulada" ? "secundario peligro-suave" : x.hasta === "listo" ? null : "secundario", hidden: x.hasta === "anulada" && !esGestion(), onclick: intenta(async () => {
      const texto = nota.value.trim();
      if (x.nota_obligatoria && texto.length < 3) { nota.focus(); throw new Error(`Escribe ${x.nota_de}.`); }
      if (x.hasta === "listo" && (r.sin_terminar || []).length && !(await confirma(`¿${r.vehiculo.matricula} está listo?`, [`${plural(r.sin_terminar.length, "trabajo aceptado sin terminar", "trabajos aceptados sin terminar")}: ${r.sin_terminar.join(", ")}.`, "Nadie lo ha dado por terminado en «Mi trabajo». Si ya está hecho, confírmalo."], "Sí, está listo"))) return vuelve();  // T16 (F6)
      if (x.hasta === "listo" && (r.sin_terminar || []).length) abreDialogo(caja);  // el aviso ocupó el diálogo
      if (x.hasta === "anulada" && !(await confirma(`¿Anular la orden ${o.numero}?`, ["No se borra: queda anulada con el motivo y quién lo hizo.", `Motivo: ${texto}`], "Anular", true))) return;
      await recarga(await api("POST", `/api/ordenes/${ordenId}/estado`, { hasta: x.hasta, nota: texto || null }));
      avisa(`${o.numero}: ${x.texto.toLowerCase()}.`);
    }) }, x.texto);
    const pasos = !cerrada && r.pasos.length ? h("div", { class: "tarjeta bloque-recepcion" }, h("h3", {}, "Mover la orden"),
      h("div", { class: "fila-compacta" }, nota, r.pasos.map(paso))) : null;
    // Trabajos
    const horasTexto = (d) => `${String(d / 10).replace(".", ",")} h`;
    const trabajos = h("div", { class: "tarjeta bloque-recepcion" }, h("h3", {}, "Trabajos"),
      r.trabajos.length ? h("ul", { class: "lista-visitas" }, r.trabajos.map((t) => h("li", { class: t.estado === "rechazado" ? "retirado" : null },
        h("strong", {}, `${t.tipo === "pieza" ? "Pieza: " : ""}${t.descripcion}`),
        h("span", { class: "tenue pequeno" }, r.sin_importes ? ` ${t.tipo === "pieza" ? `${t.cantidad} ud.` : t.mano_obra_decimas ? horasTexto(t.mano_obra_decimas) : "Mano de obra"} `
          : ` ${t.tipo === "pieza" ? `${t.cantidad} × ${euros(t.precio_unit_cent)}` : t.mano_obra_decimas ? horasTexto(t.mano_obra_decimas) : "Mano de obra"} · ${euros(t.precio_cent)} `),
        h("span", { class: `pastilla ${t.estado === "aceptado" ? "ok" : t.estado === "propuesto" ? "gris" : "mal"}` }, ESTADO_TRABAJO_TALLER(t)))))
        : h("p", { class: "tenue" }, "Todavía sin trabajos: se añaden en «Presupuesto y depósito»."),
      r.aceptado_cent ? h("p", {}, h("strong", {}, `Aceptado: ${euros(r.aceptado_cent)}`), h("span", { class: "tenue pequeno" }, " IVA incluido · solo se trabaja en lo aceptado (art. 14.5)")) : null,
      r.rechazados_antes ? h("p", { class: "tenue pequeno" }, `${plural(r.rechazados_antes, "trabajo rechazado", "trabajos rechazados")} en otras visitas de este coche: se ofrecen en «Presupuesto y depósito».`) : null);
    const semaforo = h("div", { class: "tarjeta bloque-recepcion" },
      h("p", {}, h("span", { class: `pastilla ${r.puede_trabajar ? "conf" : "aviso"}` }, r.puede_trabajar ? "Se puede trabajar" : "Todavía no se trabaja"), " ", r.motivo_trabajar),
      h("p", {}, h("span", { class: `pastilla ${r.deposito ? "conf" : "aviso"}` }, r.deposito ? "Depósito acreditado" : "Sin resguardo"), " ",
        r.deposito ? `${r.deposito.tipo === "presupuesto" ? "Presupuesto firmado" : "Resguardo"} ${r.deposito.numero} (art. 14.7).` : "Falta el resguardo de depósito (art. 14.7)."));
    // Recambios (T8): cada pieza con su pedido; pedir y recibir lo hacen recepción y el jefe de taller.
    const rc = r.recambios || { piezas: [] };
    const tras = (v) => { pantallaOrden(ordenId, alCambiar, v); if (alCambiar) alCambiar(); };
    const recambios = rc.piezas.length ? h("div", { class: "tarjeta bloque-recepcion bloque-recambios" }, h("h3", {}, "Recambios",
        rc.faltan ? h("span", { class: "cuenta" }, `${rc.faltan} por llegar`) : null),
      h("ul", { class: "lista-recambios" }, rc.piezas.map((x) => filaRecambio(x, r, vuelve, tras))),
      rc.con_costes && rc.margen_cent !== null ? h("p", {}, h("strong", {}, `Margen de las piezas recibidas: ${euros(rc.margen_cent)}`), h("span", { class: "tenue pequeno" }, ` sin IVA · coste ${euros(rc.coste_cent)}`)) : null,
      bloqueJustificacion(r.justificacion_recambios),
      h("p", { class: "tenue pequeno" }, "Se piden las piezas aceptadas (art. 14.5), con el coche en el taller. Cada pieza recibida guarda el proveedor y su factura.")) : null;
    // Quién lo lleva (T6): recepción y el jefe de taller eligen; un mecánico se lo queda si no lo lleva nadie o lo suelta.
    const yo = estado.yo.id, suyo = r.responsable && r.responsable.id === yo;
    const asigna = (persona_id, texto) => intenta(async () => { await recarga(await api("POST", `/api/ordenes/${ordenId}/responsable`, { persona_id })); avisa(texto); });
    let mando = null;
    if (!cerrada && esGestion()) {
      const sel = h("select", { class: "elige-responsable", "aria-label": "Quién lo lleva" }, h("option", { value: "" }, "Sin nadie"),
        r.pueden_llevarlo.map((p) => h("option", { value: p.id, selected: !!(r.responsable && r.responsable.id === p.id) }, p.nombre)));
      sel.addEventListener("change", () => asigna(sel.value ? Number(sel.value) : null, sel.value ? `${o.numero}: lo lleva ${sel.selectedOptions[0].textContent}.` : `${o.numero}: ya no lo lleva nadie.`)());
      mando = sel;
    } else if (!cerrada && !r.responsable && r.pueden_llevarlo.some((p) => p.id === yo)) {
      mando = h("button", { type: "button", onclick: asigna(yo, `${o.numero}: te lo quedas tú.`) }, "Me lo quedo");
    } else if (!cerrada && suyo) {
      mando = h("button", { type: "button", class: "secundario", onclick: asigna(null, `${o.numero}: lo has soltado.`) }, "Lo suelto");
    }
    const lleva = o.estado === "anulada" ? null : h("div", { class: "tarjeta bloque-recepcion" }, h("h3", {}, "Quién lo lleva"),
      h("div", { class: "fila-compacta" }, h("span", { class: `pastilla grande ${r.responsable ? "conf" : "aviso"}` }, r.responsable ? r.responsable.nombre : "Sin nadie"), mando),
      r.historia_responsable.length ? h("p", { class: "tenue pequeno" }, r.historia_responsable.map((x) => `${fechaHora(x.momento)}: ${x.persona || "sin nadie"} (lo cambió ${x.por})`).join(" · ")) : null);
    // Fotos (T6): las del trabajo se hacen con el coche en el taller, esperando piezas o listo, y no se quitan.
    const fotosDe = (fase) => r.fotos.filter((f) => f.fase === fase);
    const entradaFoto = h("input", { type: "file", accept: "image/jpeg,image/png,image/webp", capture: "environment", "aria-label": "Hacer o elegir una foto del trabajo" });
    const notaFoto = h("input", { maxlength: 300, placeholder: "Qué se ve: la fuga, la pieza gastada, la nueva puesta…", "aria-label": "Qué se ve en la foto" });
    const galeria = (lista, titulo) => lista.length ? h("div", {}, h("h4", {}, titulo), h("div", { class: "fotos-recepcion" }, lista.map((f) => h("figure", {},
      imagenProtegida(`/api/ordenes/${ordenId}/fotos/${f.id}`, f.nota || f.zona || "Foto de la orden", "foto-recepcion"),
      h("figcaption", { class: "pequeno" }, `${f.nota || f.zona || "Sin nota"} · ${f.persona}, ${fechaHora(f.momento)}`))))) : null;
    const fotosBloque = h("div", { class: "tarjeta bloque-recepcion" }, h("h3", {}, "Fotos"),
      galeria(fotosDe("taller"), "Del trabajo"), galeria(fotosDe("recepcion"), "De cómo llegó (recepción)"),
      !r.fotos.length ? h("p", { class: "tenue" }, "Sin fotos todavía.") : null,
      r.fotos_trabajo_ahora ? h("div", { class: "fila-compacta subir-foto" }, entradaFoto, notaFoto, h("button", { type: "button", class: "secundario", onclick: intenta(async () => {
        const archivo = entradaFoto.files[0];
        if (!archivo) throw new Error("Haz o elige una foto.");
        await recarga(await api("POST", `/api/ordenes/${ordenId}/fotos-trabajo`, { contenido_base64: await reducirImagen(archivo), nota: notaFoto.value.trim() || null }));
        avisa("Foto del trabajo guardada.");
      }) }, "Guardar la foto")) : null,
      r.fotos_trabajo_ahora ? h("p", { class: "tenue pequeno" }, "Las fotos del trabajo se quedan en la orden: no se quitan.") : null);
    // Entrega
    let entrega;
    if (r.entrega) {
      const e = r.entrega;
      entrega = h("div", { class: "tarjeta bloque-recepcion firmada" }, h("h3", {}, e.sin_reparar ? "Devuelto sin reparar" : "Entregado"),
        r.sin_importes ? h("p", {}, `Salió del taller el ${fechaHora(e.entregado_en)}.`) : h("p", {}, `✍ Lo recogió ${e.recoge_nombre}${e.recoge_autorizado ? " en nombre del cliente" : ""} el ${fechaHora(e.entregado_en)}. `,
          e.acredita === "documento" ? `Enseñó ${e.deposito_numero} (art. 14.7.2).` : `Sin resguardo; se identificó: ${e.identificacion} (art. 14.7.3).`),
        r.sin_importes ? null : h("button", { type: "button", class: "secundario", onclick: intenta(async () => verDocumentoTaller(await api("GET", `/api/ordenes/${ordenId}/entrega/documento`), vuelve)) }, "Ver la entrega firmada"));
    } else if (!cerrada) {
      entrega = h("div", { class: "tarjeta bloque-recepcion" }, h("h3", {}, "Entrega"),
        h("p", {}, h("span", { class: `pastilla ${r.puede_entregarse ? "ok" : "gris"}` }, r.puede_entregarse ? (r.sin_reparar ? "Se puede devolver" : "Se puede entregar") : "Todavía no"), " ", r.motivo_entrega),
        r.puede_entregarse && esGestion() ? h("div", { class: "acciones" }, h("button", { type: "button", onclick: intenta(async () => {
          // T16 (F3): sin factura o con algo por cobrar, primero se confirma (y el aviso sigue en la entrega).
          const falta = avisosEntrega(r);
          if (falta.length && !(await confirma(`¿Entregar ${r.vehiculo.matricula} así?`, falta, "Entregar igual"))) return vuelve();
          dialogoEntrega(r, (nuevo) => { recarga(nuevo); abreDialogo(caja); }, vuelve);
        }) }, r.sin_reparar ? "Devolver el coche sin reparar" : "Entregar el coche")) : null);
    }
    const historia = h("div", { class: "tarjeta bloque-recepcion" }, h("h3", {}, "Historia"),
      h("ol", { class: "historia-orden" }, h("li", {}, h("span", { class: "cuando" }, fechaHora(o.entrada)), h("span", {}, "Entra en recepción")),
        r.historia.map((x) => h("li", {}, h("span", { class: "cuando" }, fechaHora(x.momento)),
          h("span", {}, h("strong", {}, x.hasta_texto), ` · ${x.quien}`, x.nota ? h("span", { class: "tenue" }, ` · ${x.nota}`) : null)))));
    const ctx = { vehiculo: r.vehiculo, cliente: r.cliente };
    // T9: averías ocultas (art. 14.6), garantía y estancia
    const ocultas = bloqueOcultas(r, ordenId, recarga), garantiaB = bloqueGarantia(r, ordenId, recarga), estanciaB = bloqueEstancia(r, ordenId, recarga);
    // T11: piezas que no son nuevas (art. 9.1) y la factura (art. 15.1)
    const procedenciasB = bloqueProcedencias(r, ordenId, recarga), facturaB = bloqueFactura(r, ordenId, recarga);
    // T12: siniestro (aseguradora, perito, valoración y franquicia)
    const siniestroB = bloqueSiniestro(r, ordenId, recarga);
    caja.replaceChildren(...limpia([cab, camino, motivo, semaforo, garantiaB, lleva, pasos, trabajos, ocultas, recambios, procedenciasB, fotosBloque, estanciaB, siniestroB, facturaB, entrega, historia,
      h("p", { class: "tenue pequeno" }, "Borrador sin revisión legal. Hecho siguiendo el RD 1457/1986, arts. 9, 14, 15 y 16 (BOE). El desistimiento (14.9) todavía no está. La garantía y la estancia no bajan de la ley (arts. 15.2 y 16.2); el taller puede dar más."),
      h("div", { class: "acciones no-imprimir" },
        r.con_recepcion ? h("button", { type: "button", class: "secundario", onclick: intenta(() => pantallaRecepcion(ordenId, alCambiar)) }, r.recepcion_firmada ? "Recepción firmada" : "Seguir la recepción") : null,
        o.estado !== "anulada" && !r.sin_importes ? h("button", { type: "button", class: "secundario", onclick: intenta(() => pantallaPresupuesto(ordenId, ctx, vuelve, alCambiar)) }, "Presupuesto y depósito") : null,
        h("span", { class: "hueco-acciones" }),
        h("button", { type: "button", class: "secundario", onclick: cierraDialogo }, "Cerrar"))]));
  };
  pinta();
  abreDialogo(caja);
}

// --- Taller (T10, TA14): RD 1457/1986, art. 9.6, «justificación documental que acredite el origen y precio de los
// repuestos utilizados». Para enseñarla al cliente que la pida: proveedor y factura de cada pieza (el coste, solo al jefe).
function bloqueJustificacion(j) {
  if (!j || (!j.justificadas.length && !j.sin_justificar.length)) return null;
  return h("details", { class: "justificacion-recambios" }, h("summary", {}, `Justificación de los repuestos (art. 9.6)${j.sin_justificar.length ? ` · ${plural(j.sin_justificar.length, "sin justificar", "sin justificar")}` : ""}`),
    h("ul", {}, j.justificadas.map((x) => h("li", {}, `${x.cantidad} × ${x.descripcion}: ${x.proveedor}${x.proveedor_nif ? ` (${x.proveedor_nif})` : ""}${x.referencia ? `, ref. ${x.referencia}` : ""}, ${x.factura_numero ? `factura ${x.factura_numero} del ${fecha(x.factura_fecha)} · coste ${euros(x.coste_unit_cent)} sin IVA` : "con su factura apuntada (la enseña el jefe de taller)"}.`)),
      j.sin_justificar.map((x) => h("li", { class: "tenue" }, `${x.cantidad} × ${x.descripcion}: ${x.porque}`))),
    h("p", { class: "tenue pequeno" }, "Todos los talleres tienen que tener a disposición del público la justificación del origen y precio de los repuestos (RD 1457/1986, art. 9.6). Qué se enseña exactamente lo dirá el abogado."));
}

// --- Taller (T9, TA9): averías ocultas. RD 1457/1986, art. 14.6: se avisan al cliente «en el plazo máximo de cuarenta y
// ocho horas, con expresión de su importe», y «solamente previa conformidad expresa del mismo podrá realizarse la
// reparación». Cualquiera del equipo la apunta; recepción o el jefe de taller avisan y apuntan la respuesta.
const MEDIOS_AVISO = [["telefono", "Por teléfono"], ["en_persona", "En persona"], ["mensaje", "Por mensaje"], ["correo", "Por correo"]];
function cuentaAtras(x) {
  if (x.avisado_en) return h("span", { class: `pastilla ${x.fuera_de_plazo ? "mal" : "ok"}` }, x.fuera_de_plazo ? "Avisado fuera de las 48 horas" : "Avisado dentro de las 48 horas");
  const m = x.minutos_quedan;
  if (m < 0) return h("span", { class: "pastilla mal" }, `Pasadas las 48 horas desde ${fechaHora(x.detectada_en)}: avisa ya`);
  return h("span", { class: `pastilla ${m < 8 * 60 ? "aviso" : "conf"}` }, `Quedan ${Math.floor(m / 60)} h ${String(m % 60).padStart(2, "0")} min para avisar`);
}
function bloqueOcultas(r, ordenId, recarga) {
  const o = r.orden, lista = r.ocultas || [];
  const abierta = ["en_taller", "esperando_piezas"].includes(o.estado);
  if (!lista.length && !(abierta && r.puede_trabajar)) return null;
  const medio = (nombre) => h("select", { name: nombre, "aria-label": "Cómo" }, MEDIOS_AVISO.map(([v, t]) => h("option", { value: v }, t)));
  const fila = (x) => {
    const acciones = [];
    if (x.estado === "detectada" && esGestion()) {
      const f = h("form", { class: "fila-compacta" }, medio("medio"), h("input", { name: "nota", maxlength: 300, placeholder: "Nota (opcional)", "aria-label": "Nota del aviso" }), h("button", { type: "submit" }, "Apuntar que se le ha avisado"));
      f.addEventListener("submit", intenta(async (ev) => { ev.preventDefault(); await recarga(await api("POST", `/api/taller/ocultas/${x.id}/aviso`, { medio: f.elements.medio.value, nota: f.elements.nota.value.trim() || null })); avisa("Aviso apuntado."); }));
      acciones.push(h("p", { class: "pequeno" }, "Lo que se le dice: ", h("em", {}, x.aviso_texto)), f);
    }
    if (x.estado === "avisada" && esGestion()) {
      const zona = lienzoFirma();
      const f = h("form", { class: "formulario" }, h("div", { class: "fila-compacta" },
        h("label", {}, "Quién responde", h("input", { name: "quien", required: true, maxlength: 120, value: nombreDeCliente(r.cliente) })),
        h("label", {}, "Cómo", medio("medio")), h("input", { name: "nota", maxlength: 300, placeholder: "Nota (opcional)", "aria-label": "Nota de la respuesta" })),
        h("details", {}, h("summary", {}, "Si está delante, que firme (opcional)"), zona, h("button", { type: "button", class: "enlace", onclick: () => zona.lienzo.borrar() }, "Borrar y repetir")),
        h("div", { class: "acciones" }, h("button", { type: "button", class: "secundario", onclick: () => responde(false) }, "No la acepta"), h("button", { type: "button", onclick: () => responde(true) }, "Da su conformidad")));
      const responde = intenta(async (acepta) => {
        const quien = f.elements.quien.value.trim();
        if (quien.length < 2) throw new Error("Escribe quién responde: la conformidad tiene que ser expresa (art. 14.6).");
        await recarga(await api("POST", `/api/taller/ocultas/${x.id}/respuesta`, { acepta, quien, medio: f.elements.medio.value, nota: f.elements.nota.value.trim() || null, firma_base64: zona.lienzo.trazos >= 5 ? zona.lienzo.toDataURL("image/png") : null }));
        avisa(acepta ? "Conformidad apuntada: ya es un trabajo aceptado." : "Apuntado: no la acepta y no se repara.");
      });
      acciones.push(f);
    }
    return h("li", { class: x.estado === "rechazada" ? "retirado" : null },
      h("strong", {}, `${x.tipo === "pieza" ? "Pieza: " : ""}${x.descripcion}`), h("span", { class: "tenue pequeno" }, ` · ${euros(x.importe_cent)} IVA incluido · la vio ${x.detectada_quien_taller} el ${fechaHora(x.detectada_en)} `),
      h("span", { class: `pastilla ${x.estado === "aceptada" ? "ok" : x.estado === "rechazada" ? "mal" : "aviso"}` }, x.estado_texto), " ", cuentaAtras(x),
      x.avisado_en ? h("p", { class: "tenue pequeno" }, `Avisado ${x.aviso_medio_texto} por ${x.avisado_quien_taller} el ${fechaHora(x.avisado_en)}.`,
        x.respuesta_en ? ` ${x.estado === "aceptada" ? "Conformidad" : "No la acepta"}: ${x.respuesta_quien}, ${x.respuesta_medio_texto}, el ${fechaHora(x.respuesta_en)}${x.con_firma ? " (firmado)" : ""}${x.respuesta_nota ? ` · ${x.respuesta_nota}` : ""}.` : "") : null,
      acciones);
  };
  let nueva = null;
  if (abierta && r.puede_trabajar) {
    const f = h("form", { class: "fila-compacta" },
      h("select", { name: "tipo", "aria-label": "Mano de obra o pieza" }, h("option", { value: "mano_obra" }, "Mano de obra"), h("option", { value: "pieza" }, "Pieza")),
      h("input", { name: "descripcion", required: true, maxlength: 300, placeholder: "Qué ha aparecido (junta con fuga, rótula con holgura…)", "aria-label": "Qué ha aparecido" }),
      h("input", { name: "importe", required: true, inputmode: "decimal", placeholder: "Importe con IVA", "aria-label": "Importe con IVA" }),
      h("button", { type: "submit", class: "secundario" }, "Apuntar avería oculta"));
    f.addEventListener("submit", intenta(async (ev) => {
      ev.preventDefault();
      const importe = aCent(f.elements.importe.value);
      if (Number.isNaN(importe)) throw new Error("Escribe el importe: hay que decírselo al cliente (art. 14.6).");
      await recarga(await api("POST", `/api/ordenes/${ordenId}/ocultas`, { tipo: f.elements.tipo.value, descripcion: f.elements.descripcion.value.trim(), importe_cent: importe }));
      avisa("Avería oculta apuntada: corre la cuenta atrás de 48 horas para avisar al cliente.");
    }));
    nueva = h("details", { class: "nueva-oculta" }, h("summary", {}, "Apuntar una avería oculta"), f);
  }
  return h("div", { class: "tarjeta bloque-recepcion bloque-ocultas" }, h("h3", {}, "Averías ocultas",
      lista.filter((x) => x.estado === "detectada").length ? h("span", { class: "cuenta" }, `${lista.filter((x) => x.estado === "detectada").length} sin avisar`) : null),
    lista.length ? h("ul", { class: "lista-visitas" }, lista.map(fila)) : null, nueva,
    (r.ocultas_para_factura || []).length ? h("div", { class: "alerta" }, h("p", {}, h("strong", {}, "Irá en la factura (art. 16.6)"), ": lo que el cliente no acepta y que necesita reparación; si no consta, el taller responde de lo que falle por no repararlo."),
      h("ul", {}, r.ocultas_para_factura.map((x) => h("li", {}, x.texto)))) : null,
    h("p", { class: "tenue pequeno" }, "Lo que aparece durante la reparación se avisa al cliente en 48 horas como mucho, con su importe, y solo se repara con su conformidad expresa (RD 1457/1986, art. 14.6). El programa no envía nada: apunta quién avisó, cómo y cuándo."));
}

// --- Taller (T9 y T10, TA13 y TA16): garantía y estancia. RD 1457/1986, art. 16.2: al menos tres meses o 2.000 km
// (quince días o 2.000 km en industriales), y la pieza con más garantía manda para ella; art. 15.2: estancia pasados
// tres días hábiles desde el aviso, con el coche bajo custodia del taller. El taller puede dar más; nunca se cobra sola.
function bloqueGarantia(r, ordenId, recarga) {
  const previas = r.en_garantia || [], g = r.garantia;
  const partes = [];
  if (g) partes.push(h("p", {}, h("span", { class: "pastilla conf" }, "Con garantía"), ` Desde la entrega del ${fecha(g.desde)}: ${[g.hasta_dia ? `hasta el ${fecha(g.hasta_dia)}` : null, g.hasta_km !== null ? `hasta ${km(g.hasta_km)}` : null].filter(Boolean).join(" o ")} (lo primero que llegue; ${g.base === "ley" ? "la de la ley, art. 16.2" : g.base === "taller" ? "la del taller" : "plazo del taller"}). Vale si nadie más lo toca o lo repara (art. 16.2).`));
  const pg = r.piezas_garantia || {};
  for (const p of Object.values(pg)) partes.push(h("p", { class: "tenue pequeno" }, `Pieza con más garantía (art. 16.2): ${p.descripcion}, ${[p.meses ? plural(p.meses, "mes", "meses") : null, p.km ? km(p.km) : null].filter(Boolean).join(" o ")}${p.nota ? ` · ${p.nota}` : ""}.`));
  const piezasSin = !r.entrega && esGestion() ? r.trabajos.filter((t) => t.tipo === "pieza" && t.estado === "aceptado" && !pg[String(t.id)]) : [];
  if (piezasSin.length) {
    const pl = r.plazo_garantia || {};
    const f = h("form", { class: "fila-compacta" }, h("select", { name: "trabajo", "aria-label": "Pieza" }, piezasSin.map((t) => h("option", { value: t.id }, t.descripcion))),
      h("input", { name: "meses", inputmode: "numeric", placeholder: "Meses", "aria-label": "Meses de garantía de la pieza" }),
      h("input", { name: "km", inputmode: "numeric", placeholder: "Kilómetros", "aria-label": "Kilómetros de garantía de la pieza" }),
      h("input", { name: "nota", maxlength: 300, placeholder: "De dónde sale (fabricante, proveedor)", "aria-label": "Nota" }),
      h("button", { type: "submit", class: "secundario" }, "Apuntar la garantía de la pieza"));
    const n = (v) => { if (v.trim() === "") return null; const x = aEntero(v); if (Number.isNaN(x)) throw new Error("Meses y kilómetros: escribe números enteros."); return x; };
    f.addEventListener("submit", intenta(async (ev) => { ev.preventDefault(); await recarga(await api("POST", `/api/ordenes/${ordenId}/trabajos/${f.elements.trabajo.value}/garantia-pieza`, { meses: n(f.elements.meses.value), km: n(f.elements.km.value), nota: f.elements.nota.value.trim() || null })); avisa("Garantía de la pieza apuntada."); }));
    partes.push(h("details", {}, h("summary", {}, "¿Una pieza tiene más garantía que la reparación?"), h("p", { class: "tenue pequeno" }, `Esta reparación tendrá ${[pl.meses ? plural(pl.meses, "mes", "meses") : pl.dias ? plural(pl.dias, "día", "días") : null, pl.km ? km(pl.km) : null].filter(Boolean).join(" o ")} (${pl.de === "ley" ? "la de la ley" : "la del taller"}). Si la pieza tiene más, para ella vale la suya (art. 16.2). Se apunta antes de entregar y no cambia.`), f));
  }
  for (const x of previas) {
    const quedan = [x.dias_quedan !== null ? plural(x.dias_quedan, "día", "días") : null, x.km_quedan !== null ? km(x.km_quedan) : null].filter(Boolean).join(" o ");
    const f = h("form", { class: "fila-compacta" }, h("input", { name: "descripcion", required: true, maxlength: 280, placeholder: "Qué se hace en garantía", "aria-label": "Qué se hace en garantía" }),
      h("input", { name: "motivo", required: true, maxlength: 300, placeholder: "Motivo: qué falló de lo reparado", "aria-label": "Motivo de la garantía" }),
      h("button", { type: "submit", class: "secundario" }, "Añadir a 0 € en garantía"));
    f.addEventListener("submit", intenta(async (ev) => { ev.preventDefault(); await recarga(await api("POST", `/api/ordenes/${ordenId}/garantia`, { de_orden_id: x.orden_id, descripcion: f.elements.descripcion.value.trim(), motivo: f.elements.motivo.value.trim() })); avisa("Trabajo en garantía añadido a 0 €."); }));
    partes.push(h("div", { class: "alerta" }, h("p", {}, h("strong", {}, `Vuelve en garantía de ${x.numero}`), ` (entregado el ${fecha(x.desde)}; quedan ${quedan}${x.solo_piezas ? "; solo piezas con más garantía" : ""}): ${x.trabajos.join(", ")}. Si otro taller lo ha tocado o reparado, no vale (art. 16.2).`),
      esGestion() && ["recepcion", "esperando_aceptacion"].includes(r.orden.estado) && !r.trabajos.some((t) => t.estado === "aceptado") ? f : null));
  }
  const tg = r.trabajos_garantia || {};
  if (Object.keys(tg).length) partes.push(h("p", { class: "tenue pequeno" }, Object.values(tg).map((t) => `En garantía de ${t.de_orden}: ${t.motivo}`).join(" · ")));
  return partes.length ? h("div", { class: "tarjeta bloque-recepcion bloque-garantia" }, h("h3", {}, "Garantía"), partes) : null;
}

function bloqueEstancia(r, ordenId, recarga) {
  const e = r.estancia, o = r.orden;
  if (!e || ["anulada"].includes(o.estado)) return null;
  const motivo = o.estado === "esperando_aceptacion" ? "decidir" : (r.puede_entregarse && o.estado !== "entregado") ? "recoger" : null;
  let f = null;
  if (motivo && esGestion()) {
    f = h("form", { class: "fila-compacta" }, h("select", { name: "medio", "aria-label": "Cómo se le avisó" }, MEDIOS_AVISO.map(([v, t]) => h("option", { value: v }, t))),
      h("input", { name: "nota", maxlength: 300, placeholder: "Nota (opcional)", "aria-label": "Nota del aviso" }),
      h("label", { class: "casilla" }, h("input", { type: "checkbox", name: "custodia", checked: true }), "El coche se queda en el taller, bajo su custodia"),
      h("button", { type: "submit", class: "secundario" }, motivo === "decidir" ? "Apuntar: avisado para que decida" : "Apuntar: avisado para que lo recoja"));
    f.addEventListener("submit", intenta(async (ev) => { ev.preventDefault(); await recarga(await api("POST", `/api/ordenes/${ordenId}/avisos`, { motivo, medio: f.elements.medio.value, nota: f.elements.nota.value.trim() || null, bajo_custodia: f.elements.custodia.checked })); avisa("Aviso apuntado."); }));
  }
  if (!e.tramos.length && !f) return null;
  return h("div", { class: "tarjeta bloque-recepcion bloque-estancia" }, h("h3", {}, "Avisos y estancia"),
    e.tramos.length ? h("ul", { class: "lista-visitas" }, e.tramos.map((t) => h("li", {}, h("strong", {}, `Avisado para ${t.motivo_texto}`), ` ${t.medio_texto} por ${t.quien} el ${fechaHora(t.avisado_en)}. `,
      !t.bajo_custodia ? `El coche no queda bajo custodia del taller: no hay estancia (art. 15.2).` : `Sin estancia hasta el ${fecha(t.libre_hasta)} (${plural(e.dias_habiles, "día hábil", "días hábiles")}, art. 15.2); ${t.terminado_en ? "terminó" : "van"} ${plural(t.dias, "día", "días")} de estancia${t.propuesta_cent !== null ? `: se propone ${euros(t.propuesta_cent)}` : e.con_precio ? "" : " (sin precio por día apuntado: Gestión › Garantía y estancia)"}.`))) : null,
    f, e.propuesta_cent ? h("p", {}, h("span", { class: "pastilla aviso" }, `Propuesta: ${euros(e.propuesta_cent)}`), " La estancia nunca se cobra sola: decide quien cobra.") : null,
    h("p", { class: "tenue pequeno" }, "El programa no envía nada: apunta cuándo y cómo se avisó. La estancia solo corre pasados tres días hábiles desde el aviso (o los que espere el taller, si son más) y con el coche bajo custodia del taller (RD 1457/1986, art. 15.2). El precio por día lo pone el taller; la estancia nunca se cobra sola."));
}

// --- Taller (T11, TA12): la factura de la orden. RD 1457/1986, art. 15.1: «factura escrita, firmada y sellada,
// debidamente desglosada», con «cualquier tipo de cargos devengados, las operaciones realizadas, piezas o elementos
// utilizados y horas de trabajo empleadas, señalando para cada concepto su importe»; art. 9.5: las piezas sustituidas se
// entregan «salvo manifestación expresa» del cliente; art. 16.6: lo no aceptado de las averías ocultas consta en ella.
const PIEZAS_SUSTITUIDAS = [["entregadas", "Se le entregan", "Se le presentan y se las lleva (art. 9.5)."], ["no_las_quiere", "No las quiere", "Se le presentan y dice expresamente que no las quiere (art. 9.5)."]];
function bloqueFactura(r, ordenId, recarga) {
  const fx = r.factura, o = r.orden;
  if (!fx || o.estado === "anulada" || (r.entrega && r.entrega.sin_reparar)) return null;
  const hechas = fx.facturas.filter((f) => f.rectificada_por).map((f) => h("li", { class: "tenue pequeno" }, `${f.codigo} del ${fecha(f.fecha)} · ${euros(f.total_cent)} · rectificada por ${f.rectificada_por}${f.cobrado_cent ? ` · se cobraron ${euros(f.cobrado_cent)} con ella: cuentan en la que la sustituye` : ""}`));
  const ver = (id) => intenta(async () => muestraFactura(await api("GET", `/api/facturas/${id}`), () => recarga()));
  if (fx.vigente) {
    const vs = fx.vigentes && fx.vigentes.length ? fx.vigentes : [fx.vigente];
    const PARA = { aseguradora: "A la aseguradora", cliente: "Al cliente" };
    return h("div", { class: "tarjeta bloque-recepcion bloque-factura firmada" }, h("h3", {}, vs.length > 1 ? "Facturas" : "Factura"),
      vs.map((v) => h("div", { class: "factura-vigente" }, h("p", {}, v.para && vs.length > 1 ? h("strong", {}, `${PARA[v.para]}: `) : null, h("span", { class: "pastilla conf" }, `${TIPO_FACTURA_CORTO[v.tipo]} ${v.codigo}`), ` del ${fecha(v.fecha)} · ${euros(v.total_cent)} IVA incluido. `,
        h("button", { type: "button", class: "secundario", onclick: ver(v.id) }, "Ver la factura")), cobroFacturaTaller(v, ordenId, recarga))),
      vs.length > 1 ? h("p", { class: "tenue pequeno" }, "Siniestro con dos facturas: para volver a facturar se rectifican las dos.") : null,
      hechas.length ? h("ul", {}, hechas) : null,
      h("p", { class: "tenue pequeno" }, "Para cambiarla se rectifica (Ver la factura › Rectificar) y se emite otra. Lo cobrado entra en la caja del día."));
  }
  const b = fx.borrador;
  const filas = b.lineas.map((x) => h("tr", {}, h("td", {}, x.texto), h("td", { class: "num" }, x.grupo === "pieza" ? `${x.cantidad} × ${euros(x.precio_unit_cent)}` : ""), h("td", { class: "num" }, euros(x.total_cent))));
  const subtotales = h("ul", { class: "subtotales-factura" }, b.subtotales.map((g) => h("li", {}, h("strong", {}, g.titulo), g.horas_decimas ? ` (${String(g.horas_decimas / 10).replace(".", ",")} h)` : "", `: ${euros(g.total_cent)}`)));
  const tabla = b.lineas.length ? h("table", { class: "lineas-factura" }, h("thead", {}, h("tr", {}, h("th", {}, "Concepto"), h("th", { class: "num" }, "Cant."), h("th", { class: "num" }, "Importe"))), h("tbody", {}, filas)) : null;
  const avisos = [
    ...(b.siniestro ? b.siniestro.textos.map((x) => h("li", {}, x)) : []),
    ...b.ocultas_no_aceptadas.map((x) => h("li", {}, x.texto)),
    ...b.procedencias.map((x) => h("li", {}, `Pieza que no es nueva: ${x.texto}`)),
  ];
  const cabecera = [h("h3", {}, "Factura"),
    h("p", {}, h("span", { class: `pastilla ${b.puede ? "ok" : "gris"}` }, b.puede ? "Se puede facturar" : "Todavía no"), " ", b.motivo),
    b.faltan.length > 1 ? h("ul", { class: "tenue pequeno" }, b.faltan.slice(1).map((x) => h("li", {}, x))) : null,
    tabla, b.lineas.length ? subtotales : null,
    avisos.length ? h("div", { class: "alerta" }, h("p", {}, h("strong", {}, "Irá también en la factura")), h("ul", {}, avisos)) : null,
    hechas.length ? h("ul", {}, hechas) : null];
  if (!b.puede || !esGestion()) return h("div", { class: "tarjeta bloque-recepcion bloque-factura" }, ...cabecera,
    h("p", { class: "tenue pequeno" }, "Solo lo aceptado (arts. 14.5 y 14.6), cada concepto con su importe y las horas de cada operación (RD 1457/1986, art. 15.1). La emiten recepción o el jefe de taller."));
  // El formulario: piezas sustituidas (9.5), otros cargos, tipo de factura y la firma del taller (15.1).
  const opciones = h("div", { class: "opciones-entrega", role: "radiogroup", "aria-label": "Piezas sustituidas" },
    (b.hay_piezas ? PIEZAS_SUSTITUIDAS : [["no_hay", "No se ha sustituido ninguna pieza", "La factura no lleva piezas."]]).map(([v, t, d], i) =>
      h("label", { class: "opcion-entrega" }, h("input", { type: "radio", name: "piezas", value: v, checked: i === 0 }), h("span", {}, h("strong", {}, t), h("span", { class: "tenue pequeno" }, d)))));
  const quien = h("input", { maxlength: 120, value: nombreDeCliente(r.cliente), "aria-label": "Quién dice que no las quiere" });
  const etiquetaQuien = h("label", { hidden: true }, "Quién dice que no las quiere", quien);
  opciones.addEventListener("change", () => { etiquetaQuien.hidden = opciones.querySelector("input:checked").value !== "no_las_quiere"; });
  const estancia = b.estancia_propuesta_cent ? h("label", { class: "casilla" }, h("input", { type: "checkbox", name: "estancia" }), `Cobrar la estancia: ${plural(b.estancia_dias, "día", "días")} pasado el plazo, ${euros(b.estancia_propuesta_cent)} (art. 15.2; nunca va sola)`) : null;
  const cargos = h("div", { class: "cargos-factura" });
  const otroCargo = () => cargos.append(h("div", { class: "fila-compacta cargo" },
    h("input", { name: "concepto", maxlength: 200, placeholder: "Concepto (por ejemplo, gestión de residuos)", "aria-label": "Concepto del cargo" }),
    h("input", { name: "importe", inputmode: "decimal", placeholder: "Importe con IVA", "aria-label": "Importe del cargo con IVA" })));
  const tipo = h("select", { "aria-label": "Tipo de factura" }, h("option", { value: "simplificada" }, "Simplificada"), h("option", { value: "completa" }, "Completa, con los datos del cliente"));
  const d = b.destinatario;
  const dn = h("input", { maxlength: 120, value: d.nombre, "aria-label": "Nombre o razón social" }), dnif = h("input", { maxlength: 20, value: d.nif, "aria-label": "NIF" }), ddir = h("input", { maxlength: 200, value: d.direccion, "aria-label": "Dirección" });
  const datos = h("div", { class: "fila", hidden: true }, h("label", {}, "Nombre o razón social", dn), h("label", {}, "NIF", dnif), h("label", {}, "Dirección", ddir));
  tipo.addEventListener("change", () => { datos.hidden = tipo.value !== "completa"; });
  const zona = lienzoFirma();
  const emitir = intenta(async () => {
    const piezas = opciones.querySelector("input:checked").value;
    if (piezas === "no_las_quiere" && quien.value.trim().length < 2) { quien.focus(); throw new Error("Apunta quién dice que no quiere las piezas (art. 9.5)."); }
    const lista = [];
    if (estancia && estancia.querySelector("input").checked) lista.push({ tipo: "estancia" });
    for (const fila of cargos.querySelectorAll(".cargo")) {
      const concepto = fila.querySelector("[name=concepto]").value.trim(), texto = fila.querySelector("[name=importe]").value.trim();
      if (!concepto && !texto) continue;
      const importe = aCent(texto);
      if (concepto.length < 3 || Number.isNaN(importe) || importe <= 0) throw new Error("Cada cargo lleva su concepto y su importe (art. 15.1).");
      lista.push({ tipo: "otro", descripcion: concepto, importe_cent: importe });
    }
    if (zona.lienzo.trazos < 5) throw new Error("Falta la firma del taller: la factura va firmada (art. 15.1).");
    const cuerpo = { firma_taller_png_base64: zona.lienzo.toDataURL("image/png"), piezas_sustituidas: piezas, piezas_quien: piezas === "no_las_quiere" ? quien.value.trim() : null, tipo: tipo.value, cargos: lista };
    if (tipo.value === "completa") cuerpo.destinatario = { nombre: dn.value.trim(), nif: dnif.value.trim(), direccion: ddir.value.trim() };
    const f = await api("POST", `/api/ordenes/${ordenId}/factura`, cuerpo);
    avisa(f.otras && f.otras.length ? `Facturas ${[f.codigo, ...f.otras].join(" y ")} emitidas.` : `Factura ${f.codigo} emitida.`);
    await recarga();
    muestraFactura(f, () => recarga());
  });
  return h("div", { class: "tarjeta bloque-recepcion bloque-factura" }, ...cabecera,
    h("h4", {}, "Piezas sustituidas"), opciones, etiquetaQuien,
    h("h4", {}, "Otros cargos"), estancia, cargos, h("button", { type: "button", class: "enlace", onclick: otroCargo }, "Añadir otro cargo"),
    h("h4", {}, "Factura"), h("div", { class: "fila-compacta" }, tipo), datos,
    h("p", { class: "tenue pequeno" }, `Firma por el taller (${estado.yo.nombre}). El sello se pone en el papel.`), zona, h("button", { type: "button", class: "enlace", onclick: () => zona.lienzo.borrar() }, "Borrar y repetir"),
    b.siniestro ? h("p", { class: "alerta" }, b.siniestro.forma === "dos_facturas" && b.siniestro.reparto.aseguradora_cent
      ? `Siniestro: se emiten dos facturas, una completa a ${b.siniestro.siniestro.aseguradora} por ${euros(b.siniestro.reparto.aseguradora_cent)} y otra al cliente por ${euros(b.siniestro.reparto.cliente_cent)} más los otros cargos. Entre las dos, lo aceptado (art. 16.7).`
      : `Siniestro: una factura al cliente por todo, con lo que paga ${b.siniestro.siniestro.aseguradora} apuntado (${euros(b.siniestro.reparto.aseguradora_cent)}).`) : null,
    h("div", { class: "acciones" }, h("button", { type: "button", onclick: emitir }, b.siniestro && b.siniestro.forma === "dos_facturas" && b.siniestro.reparto.aseguradora_cent ? "Emitir las facturas del siniestro" : `Emitir la factura · ${euros(b.total_cent)} + cargos`)),
    h("p", { class: "tenue pequeno" }, "Misma serie y numeración que el resto de facturas. Solo lo aceptado (arts. 14.5 y 14.6), cada concepto con su importe y las horas de cada operación (RD 1457/1986, art. 15.1). Emitida, no cambia: se rectifica."));
}

// --- Taller (T13): cobro de la factura del taller. Entra en la caja del día; nunca más de lo que falta.
// Ley 7/2012, art. 7.Uno: una operación de 1.000 € o más no admite efectivo, ni en parte. Lo comprueba el servidor
// (limite_efectivo.py); aquí solo se deja de ofrecer.
const LIMITE_EFECTIVO = 100000;
const FORMAS_COBRO = [["efectivo", "Efectivo"], ["tarjeta", "Tarjeta"], ["bizum", "Bizum"], ["transferencia", "Transferencia"]];
function cobroFacturaTaller(v, ordenId, recarga) {
  const cobrado = (v.cobros || []).map((c) => h("li", { class: "tenue pequeno" }, `${fecha(c.momento.slice(0, 10))} ${c.momento.slice(11, 16)} · ${euros(c.importe_cent)} ${FORMAS_COBRO.find((f) => f[0] === c.forma)[1].toLowerCase()} · ${c.persona}${c.de_factura ? ` · con la ${c.de_factura}` : ""}`,
    c.anulado ? [" ", h("span", { class: "pastilla gris" }, "Anulado"), ` por ${c.anulado_por}: ${c.anulado_motivo}`]
      : esGestion() && !v.rectificada_por ? [" ", h("button", { type: "button", class: "enlace pequeno", onclick: () => dialogoAnularCobroTaller(v, c, recarga) }, "Anular el cobro")] : null));
  const estadoCobro = v.pendiente_cent > 0
    ? h("span", { class: `pastilla ${v.cobrado_cent ? "aviso" : "gris"}` }, v.cobrado_cent ? `Faltan ${euros(v.pendiente_cent)}` : "Sin cobrar")
    : h("span", { class: "pastilla ok" }, h("span", { "aria-hidden": "true" }, "✓ "), "Cobrada");
  if (v.a_devolver_cent) cobrado.push(h("li", { class: "alerta" }, `Pagó ${euros(v.a_devolver_cent)} de más con la factura anterior: hay que devolvérselo (RD 1457/1986, art. 16.7). El programa no apunta esa devolución en la caja.`));
  if (v.pendiente_cent <= 0 || !esGestion()) return h("div", { class: "cobro-factura" }, h("p", {}, estadoCobro), cobrado.length ? h("ul", {}, cobrado) : null);
  const importe = h("input", { inputmode: "decimal", value: (v.pendiente_cent / 100).toFixed(2).replace(".", ","), "aria-label": `Importe que se cobra de ${v.codigo}` });
  const forma = h("select", { "aria-label": `Forma de pago de ${v.codigo}` }, FORMAS_COBRO.filter(([k]) => k !== "efectivo" || v.total_cent < LIMITE_EFECTIVO).map(([k, t]) => h("option", { value: k }, t)));
  const cobrar = intenta(async () => {
    const cent = aCent(importe.value.trim());
    if (Number.isNaN(cent) || cent <= 0) { importe.focus(); throw new Error("Escribe cuánto se cobra."); }
    if (cent > v.pendiente_cent) { importe.focus(); throw new Error(`De esta factura faltan ${euros(v.pendiente_cent)}: no se cobra más.`); }
    try {
      await api("POST", `/api/ordenes/${ordenId}/facturas/${v.id}/cobro`, { pagos: [{ forma: forma.value, importe_cent: cent }], ya_vista: v.cobrado_cent });
    } catch (e) { if (e.cambiado) await recarga(); throw e; }  // que se vea el pago que ha apuntado el otro
    avisa(cent === v.pendiente_cent ? `Factura ${v.codigo} cobrada.` : `Cobrados ${euros(cent)} de ${v.codigo}: faltan ${euros(v.pendiente_cent - cent)}.`);
    await recarga();
  });
  return h("div", { class: "cobro-factura" }, h("p", {}, estadoCobro), cobrado.length ? h("ul", {}, cobrado) : null,
    h("div", { class: "fila-compacta" }, importe, forma, h("button", { type: "button", onclick: cobrar }, "Cobrar")));
}

function dialogoAnularCobroTaller(v, c, recarga) {
  const form = h("form", {}, h("h2", {}, `Anular el cobro de ${euros(c.importe_cent)}`),
    h("p", { class: "tenue" }, `De la factura ${c.de_factura || v.codigo}, apuntado el ${fechaHora(c.momento)} por ${c.persona}. No se borra: queda anulado con el motivo y deja de contar en la factura y en la caja de ese día. Con la caja de ese día cerrada, no se puede.`),
    h("label", {}, "Motivo", h("input", { name: "motivo", required: true, minlength: 5, maxlength: 300, placeholder: "Por ejemplo: pagó con tarjeta, no en efectivo" })),
    h("div", { class: "acciones" }, h("button", { type: "button", class: "secundario", onclick: intenta(recarga.vuelve) }, "Volver"), h("button", { type: "submit", class: "peligro" }, "Anular el cobro")));
  form.addEventListener("submit", intenta(async (ev) => {
    ev.preventDefault();
    await api("POST", `/api/cobros-taller/${c.id}/anular`, { motivo: valor(form, "motivo") });
    await recarga();
    await recarga.vuelve();
    avisa(`Cobro de ${euros(c.importe_cent)} anulado.`);
  }));
  abreDialogo(form);
}

// --- Taller (T11): piezas que no son nuevas. RD 1457/1986, art. 9.1: reacondicionadas (a), usadas reconstruidas por
// talleres especialistas (b) y usadas o no específicas (c), solo «previa conformidad escrita del cliente».
const PROCEDENCIAS_PIEZA = [["reacondicionada", "Reacondicionada (art. 9.1.a)"], ["reconstruida", "Usada, reconstruida por taller especialista (art. 9.1.b)"], ["usada", "Usada (art. 9.1.c)"], ["no_especifica", "No específica del modelo (art. 9.1.c)"]];
const MOTIVOS_PIEZA = [["urgencia", "Urgencia justificada"], ["descatalogada", "Modelo que ya no se fabrica"], ["otra", "Otra razón que acepta el cliente"]];
function bloqueProcedencias(r, ordenId, recarga) {
  const pr = r.procedencias || {};
  const abiertas = !r.entrega && !(r.factura && r.factura.vigente) && !["entregado", "anulada"].includes(r.orden.estado);
  const piezas = r.trabajos.filter((t) => t.tipo === "pieza" && t.estado !== "rechazado");
  const sin = abiertas && esGestion() ? piezas.filter((t) => !pr[String(t.id)]) : [];
  const hechas = Object.values(pr);
  if (!hechas.length && !sin.length) return null;
  const partes = hechas.map((p) => h("p", {}, h("span", { class: "pastilla aviso" }, "No es nueva"), ` ${p.texto} `,
    h("button", { type: "button", class: "enlace", onclick: intenta(async () => verDocumentoTaller(await api("GET", `/api/ordenes/${ordenId}/trabajos/${p.trabajo_id}/procedencia/documento`), () => pantallaOrden(ordenId))) }, "Ver la conformidad firmada")));
  if (sin.length) {
    const zona = lienzoFirma();
    const f = h("form", { class: "formulario" },
      h("div", { class: "fila" }, h("label", {}, "Pieza", h("select", { name: "trabajo" }, sin.map((t) => h("option", { value: t.id }, t.descripcion)))),
        h("label", {}, "Qué es", h("select", { name: "procedencia" }, PROCEDENCIAS_PIEZA.map(([v, t]) => h("option", { value: v }, t)))),
        h("label", { class: "solo-c" }, "Por qué (art. 9.1.c)", h("select", { name: "motivo" }, MOTIVOS_PIEZA.map(([v, t]) => h("option", { value: v }, t))))),
      h("div", { class: "fila" }, h("label", {}, "De dónde viene", h("input", { name: "origen", required: true, maxlength: 300, placeholder: "Fabricante, servicio autorizado, desguace…" })),
        h("label", {}, "Su garantía", h("input", { name: "garantia", maxlength: 300, placeholder: "Obligatoria si es reacondicionada (9.1.a)" })),
        h("label", {}, "N.º de Registro Especial (si lo tiene)", h("input", { name: "registro", maxlength: 60 }))),
      h("label", { class: "casilla" }, h("input", { type: "checkbox", name: "seguridad" }), "Es de frenado, suspensión o dirección"),
      h("label", {}, "Quién da la conformidad", h("input", { name: "firmante", required: true, maxlength: 120, value: nombreDeCliente(r.cliente) })),
      h("p", { class: "tenue pequeno" }, "El cliente firma con el dedo. En las usadas y no específicas, el taller se responsabiliza por escrito de que están en buen estado o se adaptan con garantía (art. 9.1.b y 9.1.c)."),
      zona, h("button", { type: "button", class: "enlace", onclick: () => zona.lienzo.borrar() }, "Borrar y repetir"),
      h("div", { class: "acciones" }, h("button", { type: "submit" }, "Guardar la conformidad firmada")));
    const solo = f.querySelector(".solo-c");
    const cambia = () => { solo.hidden = !["usada", "no_especifica"].includes(f.elements.procedencia.value); };
    f.elements.procedencia.addEventListener("change", cambia); cambia();
    f.addEventListener("submit", intenta(async (ev) => {
      ev.preventDefault();
      if (zona.lienzo.trazos < 5) throw new Error("Falta la firma del cliente: la conformidad es por escrito (art. 9.1).");
      const proc = f.elements.procedencia.value;
      await recarga(await api("POST", `/api/ordenes/${ordenId}/trabajos/${f.elements.trabajo.value}/procedencia`, {
        procedencia: proc, motivo: ["usada", "no_especifica"].includes(proc) ? f.elements.motivo.value : null, afecta_seguridad: f.elements.seguridad.checked,
        origen: f.elements.origen.value.trim(), garantia: f.elements.garantia.value.trim() || null, registro_especial: f.elements.registro.value.trim() || null,
        firmante_nombre: f.elements.firmante.value.trim(), firma_png_base64: zona.lienzo.toDataURL("image/png") }));
      avisa("Conformidad guardada: la pieza irá así en la factura.");
    }));
    partes.push(h("details", {}, h("summary", {}, "¿Se monta una pieza que no es nueva?"), f));
  }
  return h("div", { class: "tarjeta bloque-recepcion bloque-procedencia" }, h("h3", {}, "Piezas que no son nuevas"), partes,
    h("p", { class: "tenue pequeno" }, "Las piezas tienen que ser nuevas y adecuadas al modelo; las reacondicionadas, usadas o no específicas, solo con la conformidad escrita del cliente (RD 1457/1986, art. 9.1). Una usada por «otra razón» nunca en frenado, suspensión ni dirección."));
}

async function vistaAjustesTaller() {
  const a = await api("GET", "/api/taller/ajustes");
  const n = (nombre, etiqueta, valorIni, ayuda, ley) => h("label", {}, etiqueta, h("input", { name: nombre, inputmode: "numeric", value: valorIni ?? "", placeholder: `Vacío: la ley (${ley})` }), h("span", { class: "tenue pequeno" }, ayuda));
  const f = h("form", { class: "formulario" },
    h("h3", {}, "Garantía de las reparaciones"),
    h("p", { class: "tenue pequeno" }, a.garantia_de === "ley" ? `Hoy das la de la ley: ${a.ley.meses} meses o ${km(a.ley.km)} (${a.ley.dias_industrial} días o ${km(a.ley.km)} en industriales).` : "Hoy das la tuya; a los industriales también."),
    n("garantia_meses", "Meses", a.garantia_meses, "Desde el día de la entrega. Al menos 3.", `${a.ley.meses}`), n("garantia_km", "Kilómetros", a.garantia_km, "Desde los kilómetros con que entró. Al menos 2.000. Vence con lo primero que llegue.", km(a.ley.km)),
    h("h3", {}, "Estancia"),
    n("estancia_dias_habiles", "Días hábiles sin contar estancia", a.estancia_dias_habiles, "Desde que se avisa al cliente para que decida o recoja. Al menos 3.", `${a.ley.estancia_dias_habiles}`),
    h("label", {}, "Precio por día de estancia", h("input", { name: "precio", inputmode: "decimal", value: a.estancia_precio_dia_cent === null ? "" : String(a.estancia_precio_dia_cent / 100).replace(".", ","), placeholder: "Sin apuntar" }), h("span", { class: "tenue pequeno" }, "Solo se propone; nunca se cobra sola.")),
    h("p", { class: "alerta" }, a.norma),
    h("div", { class: "acciones" }, h("button", { type: "submit" }, "Guardar")));
  const num = (v) => { if (v.trim() === "") return null; const x = aEntero(v); if (Number.isNaN(x)) throw new Error("Meses, kilómetros y días: escribe números enteros."); return x; };
  f.addEventListener("submit", intenta(async (ev) => {
    ev.preventDefault();
    const precio = f.elements.precio.value.trim() === "" ? null : aCent(f.elements.precio.value);
    if (Number.isNaN(precio)) throw new Error("El precio por día no es un número.");
    await api("PUT", "/api/taller/ajustes", { garantia_meses: num(f.elements.garantia_meses.value), garantia_km: num(f.elements.garantia_km.value), estancia_dias_habiles: num(f.elements.estancia_dias_habiles.value), estancia_precio_dia_cent: precio });
    avisa("Plazos del taller guardados. Las garantías ya dadas no cambian.");
  }));
  return h("div", { class: "tarjeta" }, h("h2", {}, "Garantía y estancia"), f);
}

// --- Taller (T12, TA3): siniestros. El RD 1457/1986 no habla de aseguradoras ni de peritos: el taller apunta a mano
// la aseguradora, el número, el perito y su valoración con la franquicia. El reparto es código fijo y, entre la
// aseguradora y el cliente, nunca pasa de lo aceptado (art. 16.7). Cómo se factura lo dice el asesor fiscal (Gestión).
function bloqueSiniestro(r, ordenId, recarga) {
  const o = r.orden, x = r.siniestro;
  if (x && x.solo_datos) {  // el mecánico: que es un siniestro y quién es el perito, sin importes
    const d = x.siniestro;
    return h("div", { class: "tarjeta bloque-recepcion bloque-siniestro" }, h("h3", {}, "Siniestro"),
      h("p", {}, `${d.aseguradora} · nº ${d.numero}`, d.perito_nombre ? ` · perito ${d.perito_nombre}${d.perito_empresa ? ` (${d.perito_empresa})` : ""}${d.perito_telefono ? ` · ${d.perito_telefono}` : ""}` : ""));
  }
  const abierta = !["entregado", "anulada"].includes(o.estado);
  if (!x) {
    if (!abierta || !esGestion() || (r.factura && r.factura.vigente)) return null;
    const f = h("form", { class: "formulario" });
    const cargar = intenta(async () => {
      const lista = (await api("GET", "/api/taller/aseguradoras")).filter((a) => a.activa);
      if (!lista.length) { f.replaceChildren(h("p", { class: "tenue" }, "Da de alta la aseguradora en Gestión › Siniestros.")); return; }
      f.replaceChildren(
        h("div", { class: "fila" }, h("label", {}, "Aseguradora", h("select", { name: "aseguradora" }, lista.map((a) => h("option", { value: a.id }, a.nombre)))),
          h("label", {}, "Nº de siniestro", h("input", { name: "numero", required: true, maxlength: 40 })),
          h("label", {}, "Póliza", h("input", { name: "poliza", maxlength: 40 })),
          h("label", {}, "Día del siniestro", h("input", { name: "dia", type: "date" }))),
        h("div", { class: "fila" }, h("label", {}, "Perito", h("input", { name: "perito", maxlength: 120 })),
          h("label", {}, "Empresa del perito", h("input", { name: "empresa", maxlength: 120 })),
          h("label", {}, "Teléfono del perito", h("input", { name: "telefono", maxlength: 30, inputmode: "tel" })),
          h("label", {}, "Correo del perito", h("input", { name: "correo", maxlength: 200, type: "email" }))),
        h("p", { class: "tenue pequeno" }, "Los datos se apuntan a mano; no cambian. El programa no se conecta con la aseguradora ni con el perito."),
        h("div", { class: "acciones" }, h("button", { type: "submit" }, "Apuntar el siniestro")));
    });
    f.addEventListener("submit", intenta(async (ev) => {
      ev.preventDefault();
      const e = f.elements, v = (n) => e[n].value.trim() || null;
      await recarga(await api("POST", `/api/ordenes/${ordenId}/siniestro`, { aseguradora_id: Number(e.aseguradora.value), numero: e.numero.value.trim(), poliza: v("poliza"), fecha_siniestro: v("dia"), perito_nombre: v("perito"), perito_empresa: v("empresa"), perito_telefono: v("telefono"), perito_email: v("correo") }));
      avisa("Siniestro apuntado.");
    }));
    const det = h("details", {}, h("summary", {}, "¿Lo paga un seguro? Apuntar el siniestro"), f);
    det.addEventListener("toggle", () => { if (det.open && !f.childElementCount) cargar(); });
    return h("div", { class: "tarjeta bloque-recepcion bloque-siniestro" }, h("h3", {}, "Siniestro"), det);
  }
  const s = x.siniestro, rep = x.reparto;
  const partes = [h("h3", {}, "Siniestro"),
    h("p", {}, h("strong", {}, s.aseguradora), ` · nº ${s.numero}${s.poliza ? ` · póliza ${s.poliza}` : ""}${s.fecha_siniestro ? ` · del ${fecha(s.fecha_siniestro)}` : ""}`),
    s.perito_nombre ? h("p", { class: "tenue" }, `Perito: ${s.perito_nombre}${s.perito_empresa ? ` (${s.perito_empresa})` : ""}${s.perito_telefono ? ` · ${s.perito_telefono}` : ""}${s.perito_email ? ` · ${s.perito_email}` : ""}`) : null];
  if (rep) {
    partes.push(h("dl", { class: "reparto-siniestro" },
      h("dt", {}, "Reparación aceptada"), h("dd", {}, euros(rep.reparacion_cent)),
      h("dt", {}, `Valoración del perito (${x.valoracion.perito_nombre}, ${fecha(x.valoracion.fecha)})`), h("dd", {}, euros(rep.valoracion_cent)),
      h("dt", {}, "Paga la aseguradora"), h("dd", {}, h("strong", {}, euros(rep.aseguradora_cent))),
      h("dt", {}, "Franquicia del cliente"), h("dd", {}, euros(rep.franquicia_cent)),
      rep.no_cubierto_cent ? h("dt", {}, "No lo cubre la valoración (lo aceptó el cliente)") : null, rep.no_cubierto_cent ? h("dd", {}, euros(rep.no_cubierto_cent)) : null,
      h("dt", {}, "A cargo del cliente"), h("dd", {}, h("strong", {}, euros(rep.cliente_cent)))),
    rep.sobra_valoracion_cent ? h("p", { class: "alerta" }, `La valoración pasa de lo aceptado en ${euros(rep.sobra_valoracion_cent)}: no se factura (art. 16.7).`) : null);
  } else partes.push(h("p", {}, h("span", { class: "pastilla aviso" }, "Falta la valoración"), " Apunta lo que da el perito y la franquicia."));
  if (x.valoraciones.length > 1) partes.push(h("details", {}, h("summary", {}, `Valoraciones anteriores (${x.valoraciones.length - 1})`),
    h("ul", {}, x.valoraciones.slice(1).map((v) => h("li", { class: "tenue pequeno" }, `${euros(v.importe_cent)}, franquicia ${euros(v.franquicia_cent)} · ${v.perito_nombre}, ${fecha(v.fecha)}${v.referencia ? ` · ref. ${v.referencia}` : ""} · apuntó ${v.quien}${v.nota ? ` · ${v.nota}` : ""}`)))));
  if (x.se_puede_valorar && esGestion()) {
    const f = h("form", { class: "fila-compacta" },
      h("input", { name: "importe", required: true, inputmode: "decimal", placeholder: "Valoración con IVA", "aria-label": "Valoración del perito con IVA" }),
      h("input", { name: "franquicia", required: true, inputmode: "decimal", placeholder: "Franquicia", "aria-label": "Franquicia del cliente" }),
      h("input", { name: "perito", maxlength: 120, value: s.perito_nombre || "", placeholder: "Perito", "aria-label": "Perito" }),
      h("input", { name: "ref", maxlength: 60, placeholder: "Referencia del informe", "aria-label": "Referencia del informe" }),
      h("button", { type: "submit", class: "secundario" }, rep ? "Apuntar otra valoración" : "Apuntar la valoración"));
    f.addEventListener("submit", intenta(async (ev) => {
      ev.preventDefault();
      const importe = aCent(f.elements.importe.value), franquicia = aCent(f.elements.franquicia.value || "0");
      if (Number.isNaN(importe) || importe <= 0 || Number.isNaN(franquicia) || franquicia < 0) throw new Error("La valoración y la franquicia son importes en euros.");
      await recarga(await api("POST", `/api/ordenes/${ordenId}/siniestro/valoracion`, { importe_cent: importe, franquicia_cent: franquicia, perito_nombre: f.elements.perito.value.trim() || null, referencia: f.elements.ref.value.trim() || null }));
      avisa("Valoración apuntada.");
    }));
    partes.push(f, h("p", { class: "tenue pequeno" }, "Si el perito amplía o corrige, se apunta otra y manda la última. Las anteriores no se borran."));
  }
  partes.push(h("p", { class: `pequeno ${x.forma === "sin_decidir" ? "alerta" : "tenue"}` }, `Cómo se factura: ${x.forma_texto}.`));
  return h("div", { class: "tarjeta bloque-recepcion bloque-siniestro" }, partes);
}

async function vistaSiniestros(recarga) {
  const [a, lista] = await Promise.all([api("GET", "/api/taller/siniestros/ajuste"), api("GET", "/api/taller/aseguradoras")]);
  const dir = esDireccion();
  const forma = h("form", { class: "formulario" },
    h("h3", {}, "Cómo se factura un siniestro"),
    h("p", { class: a.forma === "sin_decidir" ? "alerta" : "tenue" }, `Ahora: ${a.forma_texto}.`, a.quien_lo_dijo ? ` Lo dijo ${a.quien_lo_dijo} (apuntado el ${fechaHora(a.cambiado)}).` : ""),
    h("p", { class: "tenue pequeno" }, a.aviso),
    dir ? h("div", { class: "opciones-entrega", role: "radiogroup", "aria-label": "Forma" }, Object.entries(a.formas).map(([v, t]) =>
      h("label", { class: "opcion-entrega" }, h("input", { type: "radio", name: "forma", value: v, checked: v === a.forma }), h("span", {}, t)))) : null,
    dir ? h("label", {}, "Quién lo ha dicho", h("input", { name: "quien", maxlength: 200, placeholder: "Por ejemplo: asesor fiscal, por correo del 20/01" })) : null,
    dir ? h("div", { class: "acciones" }, h("button", { type: "submit" }, "Guardar")) : h("p", { class: "tenue pequeno" }, "Lo cambia dirección."),
    a.historia.length ? h("details", {}, h("summary", {}, "Cambios anteriores"), h("ul", {}, a.historia.map((x) => h("li", { class: "tenue pequeno" }, `${fechaHora(x.momento)} · ${a.formas[x.hasta]} · lo dijo ${x.quien_lo_dijo} · apuntó ${x.quien}`)))) : null);
  forma.addEventListener("submit", intenta(async (ev) => {
    ev.preventDefault();
    const elegida = forma.querySelector("input[name=forma]:checked").value;
    await api("PUT", "/api/taller/siniestros/ajuste", { forma: elegida, quien_lo_dijo: forma.elements.quien.value.trim() });
    avisa("Guardado. Las facturas ya emitidas no cambian.");
    await recarga();
  }));
  const alta = h("form", { class: "formulario" }, h("h3", {}, "Nueva aseguradora"),
    h("div", { class: "fila" }, h("label", {}, "Nombre", h("input", { name: "nombre", required: true, maxlength: 120 })), h("label", {}, "NIF", h("input", { name: "nif", maxlength: 20 })), h("label", {}, "Dirección", h("input", { name: "direccion", maxlength: 200 }))),
    h("div", { class: "fila" }, h("label", {}, "Teléfono", h("input", { name: "telefono", maxlength: 30, inputmode: "tel" })), h("label", {}, "Correo", h("input", { name: "email", maxlength: 200, type: "email" }))),
    h("p", { class: "tenue pequeno" }, "El NIF y la dirección hacen falta si se le factura su parte (dos facturas)."),
    h("div", { class: "acciones" }, h("button", { type: "submit", class: "secundario" }, "Dar de alta")));
  alta.addEventListener("submit", intenta(async (ev) => {
    ev.preventDefault();
    const v = (n) => alta.elements[n].value.trim() || null;
    await api("POST", "/api/taller/aseguradoras", { nombre: alta.elements.nombre.value.trim(), nif: v("nif"), direccion: v("direccion"), telefono: v("telefono"), email: v("email") });
    avisa("Aseguradora dada de alta.");
    await recarga();
  }));
  const tabla = lista.length ? h("table", { class: "tabla-tickets" }, h("thead", {}, h("tr", {}, h("th", {}, "Aseguradora"), h("th", {}, "NIF"), h("th", {}, "Contacto"), h("th", { class: "num" }, "Siniestros"), h("th", {}, ""))),
    h("tbody", {}, lista.map((x) => h("tr", { class: x.activa ? null : "retirado" }, h("td", {}, x.nombre), h("td", {}, x.nif || h("span", { class: "tenue" }, "sin NIF")), h("td", {}, [x.telefono, x.email].filter(Boolean).join(" · ")), h("td", { class: "num" }, String(x.siniestros)),
      h("td", {}, dir ? h("button", { type: "button", class: "enlace", onclick: intenta(async () => { await api("POST", `/api/taller/aseguradoras/${x.id}/activa`, { activa: !x.activa }); await recarga(); }) }, x.activa ? "Dar de baja" : "Volver a dar de alta") : null))))) : h("p", { class: "tenue" }, "Todavía no hay aseguradoras.");
  return h("div", {}, h("div", { class: "tarjeta" }, h("h2", {}, "Siniestros"), forma), h("div", { class: "tarjeta" }, h("h2", {}, "Aseguradoras"), h("div", { class: "tabla-desliza" }, tabla), alta));
}

// --- Taller (T8, TA14): recambios. Pedir la pieza desde la orden, la entrada con la factura y el margen ---
// Se pide una pieza aceptada (o con la renuncia firmada, art. 14.5) con el coche en el taller o esperando piezas. Al
// pedir se puede dejar el coche «esperando piezas»; al llegar la última, vuelve solo al taller. El coste va sin IVA
// (la base de la factura del proveedor). Costes y márgenes, solo el jefe de taller.
function textoOrigen(x) {
  const p = x.pedido;
  if (x.origen === "proveedor") return `Recibida el ${fecha(p.recibido_en.slice(0, 10))} de ${p.proveedor}${p.factura_numero ? ` · factura ${p.factura_numero} del ${fecha(p.factura_fecha)}` : ""}`;
  if (x.origen === "pedida") return `Pedida a ${p.proveedor} el ${fecha(p.pedido_en.slice(0, 10))}${p.referencia ? ` · ref. ${p.referencia}` : ""}${p.llegada_prevista ? ` · llega el ${fecha(p.llegada_prevista)}` : ""}`;
  if (x.origen === "almacen") return "Del almacén";
  return x.puede_pedir ? "Sin pedir" : x.motivo_pedir;
}
function filaRecambio(x, r, vuelve, recarga) {
  const p = x.pedido;
  const clase = { proveedor: "ok", pedida: x.con_retraso ? "mal" : "conf", almacen: "gris", sin_pedir: "aviso" }[x.origen];
  const etiqueta = { proveedor: "Recibida", pedida: x.con_retraso ? "Con retraso" : "Pedida", almacen: "Almacén", sin_pedir: "Sin pedir" }[x.origen];
  const m = x.margen;
  return h("li", { class: "fila-recambio" },
    h("div", { class: "quien" }, h("strong", {}, `${x.cantidad} × ${x.descripcion}`), h("span", { class: "tenue pequeno" }, textoOrigen(x)),
      x.anulados.length ? h("span", { class: "tenue pequeno" }, x.anulados.map((a) => `Anulado el pedido a ${a.proveedor}: ${a.nota_anulacion}`).join(" · ")) : null),
    h("span", { class: `pastilla ${clase}` }, etiqueta),
    m ? h("span", { class: "margen-pieza", title: `Venta sin IVA ${euros(m.venta_base_cent)} · coste ${euros(m.coste_cent)}` }, h("strong", {}, euros(m.margen_cent)), h("span", { class: "tenue pequeno" }, m.margen_bp !== null ? ` margen ${porcentaje(m.margen_bp)}` : " margen")) : null,
    esGestion() ? h("span", { class: "botones-trabajo" },
      x.puede_pedir ? h("button", { type: "button", onclick: intenta(() => dialogoPedir(x, r, vuelve, recarga)) }, "Pedir") : null,
      p && p.estado === "pedido" ? [h("button", { type: "button", onclick: () => dialogoRecibir(x, vuelve, recarga) }, "Ha llegado"),
        h("button", { type: "button", class: "enlace pequeno", onclick: () => dialogoAnularPedido(x, vuelve, recarga) }, "Anular el pedido")] : null) : null);
}
async function dialogoPedir(x, r, vuelve, recarga) {
  const lista = (await api("GET", "/api/taller/proveedores")).filter((p) => p.activo);
  const proveedor = h("select", {}, h("option", { value: "" }, lista.length ? "Elige el proveedor" : "No hay proveedores: escribe uno nuevo"),
    lista.map((p) => h("option", { value: p.id }, p.nombre)));
  const nuevo = h("input", { maxlength: 120, placeholder: "O escribe uno nuevo (se da de alta)" });
  const referencia = h("input", { maxlength: 60, placeholder: "La referencia del proveedor (opcional)" });
  const llega = h("input", { type: "date", min: hoyISO(), value: sumarDias(hoyISO(), 1) });
  const espera = h("input", { type: "checkbox", checked: r.orden.estado === "en_taller" });
  const form = h("form", {}, h("h2", {}, `Pedir: ${x.cantidad} × ${x.descripcion}`),
    h("p", { class: "tenue" }, `Orden ${r.orden.numero} · ${r.vehiculo.matricula || r.vehiculo.marca}`),
    h("label", {}, "Proveedor", proveedor), h("label", {}, "Proveedor nuevo", nuevo),
    h("label", {}, "Referencia", referencia), h("label", {}, "Llega el", llega),
    r.orden.estado === "en_taller" ? h("label", { class: "casilla" }, espera, "El coche espera esta pieza: pasa a «esperando piezas» (y se paran sus relojes)") : null,
    h("div", { class: "acciones" }, h("button", { type: "button", class: "secundario", onclick: vuelve }, "Volver"), h("button", { type: "submit" }, "Pedir")));
  form.addEventListener("submit", intenta(async (ev) => {
    ev.preventDefault();
    let id = Number(proveedor.value);
    if (nuevo.value.trim()) id = (await api("POST", "/api/taller/proveedores", { nombre: nuevo.value.trim() })).id;
    if (!id) throw new Error("Elige el proveedor o escribe uno nuevo.");
    const v = await api("POST", `/api/taller/piezas/${x.trabajo_id}/pedir`, { proveedor_id: id, referencia: referencia.value.trim() || null, llegada_prevista: llega.value || null, esperar: espera.checked && r.orden.estado === "en_taller" });
    avisa(`Pedida: ${x.descripcion}.`);
    recarga(v);
  }));
  abreDialogo(form);
}
function dialogoRecibir(x, vuelve, recarga) {
  const p = x.pedido;
  const numero = h("input", { maxlength: 60, required: true, placeholder: "Número de la factura o del albarán" });
  const dia = h("input", { type: "date", required: true, value: hoyISO(), max: hoyISO(), min: p.pedido_en.slice(0, 10) });
  const coste = h("input", { inputmode: "decimal", required: true, placeholder: "Por ejemplo: 12,40" });
  const form = h("form", {}, h("h2", {}, `Ha llegado: ${x.cantidad} × ${x.descripcion}`),
    h("p", { class: "tenue" }, `Pedida a ${p.proveedor} el ${fecha(p.pedido_en.slice(0, 10))}${p.referencia ? ` · ref. ${p.referencia}` : ""}`),
    h("label", {}, "Factura del proveedor", numero), h("label", {}, "Fecha de la factura", dia),
    h("label", {}, "Coste por unidad, sin IVA (la base de la factura)", coste),
    h("p", { class: "tenue pequeno" }, "Queda apuntado con tu nombre y no se cambia: es lo que justifica de dónde salió la pieza y a qué precio."),
    h("div", { class: "acciones" }, h("button", { type: "button", class: "secundario", onclick: vuelve }, "Volver"), h("button", { type: "submit" }, "Dar entrada")));
  form.addEventListener("submit", intenta(async (ev) => {
    ev.preventDefault();
    const c = aCent(coste.value);
    if (!Number.isFinite(c) || c < 0) { coste.focus(); throw new Error("Escribe el coste por unidad sin IVA (por ejemplo, 12,40)."); }
    const v = await api("POST", `/api/taller/pedidos/${p.id}/recibir`, { factura_numero: numero.value.trim(), factura_fecha: dia.value, coste_unit_cent: c });
    avisa(`Entrada de ${x.descripcion}.`);
    recarga(v);
  }));
  abreDialogo(form);
}
function dialogoAnularPedido(x, vuelve, recarga) {
  const nota = h("input", { maxlength: 300, required: true, minlength: 3, placeholder: "Por ejemplo: el proveedor no la tiene" });
  const form = h("form", {}, h("h2", {}, `Anular el pedido de ${x.descripcion}`),
    h("p", {}, `A ${x.pedido.proveedor}, el ${fecha(x.pedido.pedido_en.slice(0, 10))}. No se borra: queda anulado con el motivo y se puede pedir a otro.`),
    h("label", {}, "Por qué", nota),
    h("div", { class: "acciones" }, h("button", { type: "button", class: "secundario", onclick: vuelve }, "Volver"), h("button", { type: "submit", class: "peligro" }, "Anular el pedido")));
  form.addEventListener("submit", intenta(async (ev) => {
    ev.preventDefault();
    const v = await api("POST", `/api/taller/pedidos/${x.pedido.id}/anular`, { nota: nota.value.trim() });
    avisa("Pedido anulado.");
    recarga(v);
  }));
  abreDialogo(form);
}

async function pintaRecambios() {
  const hoy = hoyISO();
  const periodos = { mes: ["Este mes", `${hoy.slice(0, 8)}01`], treinta: ["Últimos 30 días", sumarDias(hoy, -30)] };
  estado.periodoRecambios ||= "mes";
  const consulta = () => `/api/taller/recambios?desde=${periodos[estado.periodoRecambios][1]}&hasta=${hoy}`;
  let r = await api("GET", consulta());
  const cuerpo = h("div", { class: "recambios-taller" });
  const recarga = async () => { if (estado.vista !== "taller" || estado.subTaller !== "recambios") return; r = await api("GET", consulta()); dibuja(); };
  const chips = h("div", { class: "chips", role: "group", "aria-label": "Periodo" });
  const abre = (oid) => intenta(() => pantallaOrden(oid, () => recarga()));
  const coche = (x) => [placa({ matricula: x.matricula }), h("div", { class: "quien" }, h("strong", {}, `${x.cantidad} × ${x.descripcion}`),
    h("span", { class: "tenue pequeno" }, `${x.coche} · ${x.numero} · ${x.estado_orden_texto}`))];
  const dibuja = () => {
    chips.replaceChildren(...(r.con_costes ? Object.entries(periodos).map(([k, [texto]]) => h("button", { type: "button", class: `chip${estado.periodoRecambios === k ? " activa" : ""}`, "aria-pressed": String(estado.periodoRecambios === k), onclick: () => { estado.periodoRecambios = k; recarga().catch((e) => avisa(e.message, true)); } }, texto)) : []));
    const t = r.total;
    const cifra = (titulo, valor, detalle, clase = "") => h("div", { class: `tarjeta cifra-horas ${clase}` }, h("span", { class: "tenue pequeno" }, titulo), h("strong", { class: "cifra" }, valor), h("span", { class: "tenue pequeno" }, detalle));
    cuerpo.replaceChildren(...limpia([
      h("div", { class: "cifras-horas" },
        cifra("Por llegar", String(r.pendientes.length), r.con_retraso ? `${r.con_retraso} con el día pasado` : "Ninguna con retraso", r.con_retraso ? "mal" : ""),
        cifra("Por pedir", String(r.por_pedir.length), "Aceptadas, con el coche en el taller"),
        r.con_costes ? cifra("Margen de lo recibido", euros(t.margen_cent), `${plural(t.piezas, "pieza", "piezas")} · ${t.margen_bp !== null ? porcentaje(t.margen_bp) : "—"} sobre la venta sin IVA`, "ok") : null,
        r.con_costes ? cifra("Coste de lo recibido", euros(t.coste_cent), `Venta sin IVA ${euros(t.venta_base_cent)}`) : null),
      h("section", { class: "tarjeta" }, h("h2", {}, "Por llegar", h("span", { class: "cuenta" }, String(r.pendientes.length))),
        r.pendientes.length ? h("ul", { class: "lista-marcha" }, r.pendientes.map((x) => h("li", {}, coche(x),
          h("span", { class: "tenue pequeno" }, `${x.proveedor}${x.referencia ? ` · ref. ${x.referencia}` : ""} · pedida ${x.dias_esperando === 0 ? "hoy" : x.dias_esperando === 1 ? "ayer" : `hace ${x.dias_esperando} días`}`),
          h("span", { class: `pastilla ${x.con_retraso ? "mal" : "conf"}` }, x.llegada_prevista ? `${x.con_retraso ? "Tenía que llegar" : "Llega"} el ${fecha(x.llegada_prevista)}` : "Sin día"),
          h("button", { type: "button", class: "enlace pequeno", onclick: abre(x.orden_id) }, "Ver la orden"))))
          : h("p", { class: "tenue" }, "No falta por llegar ninguna pieza.")),
      h("section", { class: "tarjeta" }, h("h2", {}, "Por pedir", h("span", { class: "cuenta" }, String(r.por_pedir.length))),
        r.por_pedir.length ? h("ul", { class: "lista-marcha" }, r.por_pedir.map((x) => h("li", {}, coche(x),
          h("button", { type: "button", class: "enlace pequeno", onclick: abre(x.orden_id) }, "Pedir desde la orden"))))
          : h("p", { class: "tenue" }, "No hay piezas aceptadas sin pedir.")),
      r.con_costes ? h("section", { class: "tarjeta" }, h("h2", {}, "Recibido y margen por pieza", h("span", { class: "cuenta" }, String(r.recibidas.length))),
        r.recibidas.length ? h("div", { class: "tabla-scroll" }, h("table", { class: "tabla-horas" },
          h("thead", {}, h("tr", {}, h("th", {}, "Pieza"), h("th", {}, "Proveedor y factura"), h("th", {}, "Coste sin IVA"), h("th", {}, "Venta sin IVA"), h("th", {}, "Margen"))),
          h("tbody", {}, r.recibidas.map((x) => h("tr", {},
            h("td", {}, h("strong", {}, `${x.cantidad} × ${x.descripcion}`), h("span", { class: "tenue pequeno" }, ` ${x.numero} · ${x.matricula || ""}`)),
            h("td", {}, `${x.proveedor} · ${x.factura_numero} del ${fecha(x.factura_fecha)}`),
            h("td", {}, euros(x.margen.coste_cent)), h("td", {}, euros(x.margen.venta_base_cent)),
            h("td", {}, h("span", { class: `pastilla ${x.margen.margen_cent < 0 ? "mal" : "ok"}` }, `${euros(x.margen.margen_cent)}${x.margen.margen_bp !== null ? ` · ${porcentaje(x.margen.margen_bp)}` : ""}`)))))))
          : h("p", { class: "tenue" }, "Ninguna pieza recibida en este periodo.")) : null,
      r.con_costes && r.por_proveedor.length ? h("section", { class: "tarjeta" }, h("h2", {}, "Por proveedor"),
        h("div", { class: "tabla-scroll" }, h("table", { class: "tabla-horas" },
          h("thead", {}, h("tr", {}, h("th", {}, "Proveedor"), h("th", {}, "Piezas"), h("th", {}, "Coste"), h("th", {}, "Margen"), h("th", {}, "Días de entrega"))),
          h("tbody", {}, r.por_proveedor.map((p) => h("tr", {}, h("td", {}, h("strong", {}, p.proveedor)), h("td", {}, String(p.piezas)),
            h("td", {}, euros(p.coste_cent)), h("td", {}, `${euros(p.margen_cent)}${p.margen_bp !== null ? ` · ${porcentaje(p.margen_bp)}` : ""}`),
            h("td", {}, String(p.dias_medios).replace(".", ",")))))))) : null,
      h("section", { class: "tarjeta" }, h("h2", {}, "Proveedores", h("span", { class: "cuenta" }, String(r.proveedores.filter((p) => p.activo).length))),
        h("ul", { class: "lista-marcha" }, r.proveedores.map((p) => h("li", { class: p.activo ? null : "retirado" },
          h("div", { class: "quien" }, h("strong", {}, p.nombre), h("span", { class: "tenue pequeno" }, [p.nif, p.telefono, p.email].filter(Boolean).join(" · ") || "Sin datos de contacto")),
          p.pendientes ? h("span", { class: "pastilla conf" }, `${p.pendientes} por llegar`) : null,
          !p.activo ? h("span", { class: "pastilla gris" }, "De baja") : null,
          esDireccion() ? h("button", { type: "button", class: "enlace pequeno", onclick: intenta(async () => { r.proveedores = await api("POST", `/api/taller/proveedores/${p.id}/activo`, { activo: !p.activo }); dibuja(); }) }, p.activo ? "Dar de baja" : "Dar de alta") : null))),
        formularioProveedor(async (lista) => { r.proveedores = lista; dibuja(); }))]));
  };
  dibuja();
  pinta(h("div", { class: "cabecera-vista" }, h("div", {}, h("h1", {}, "Taller"), h("p", { class: "tenue" }, r.con_costes ? `Recambios ${rangoFechas(r.desde, r.hasta)}` : "Recambios")), chips),
    barraTaller(), cuerpo,
    h("p", { class: "tenue pequeno" }, "Margen: venta sin IVA (el precio del presupuesto con el IVA desglosado) menos el coste sin IVA de la factura del proveedor. Las piezas del almacén salen del stock. Borrador sin revisión legal ni fiscal."));
  refrescoTaller("recambios", recarga, 60000);
}
function formularioProveedor(alCrear) {
  const nombre = h("input", { maxlength: 120, required: true, minlength: 2, placeholder: "Nombre del proveedor", "aria-label": "Nombre del proveedor" });
  const nif = h("input", { maxlength: 20, placeholder: "NIF (opcional)", "aria-label": "NIF del proveedor" });
  const tel = h("input", { maxlength: 30, placeholder: "Teléfono (opcional)", inputmode: "tel", "aria-label": "Teléfono del proveedor" });
  const form = h("form", { class: "fila-compacta alta-proveedor" }, nombre, nif, tel, h("button", { type: "submit", class: "secundario" }, "Añadir proveedor"));
  form.addEventListener("submit", intenta(async (ev) => {
    ev.preventDefault();
    const r = await api("POST", "/api/taller/proveedores", { nombre: nombre.value.trim(), nif: nif.value.trim() || null, telefono: tel.value.trim() || null });
    avisa(`Proveedor añadido: ${nombre.value.trim()}.`);
    await alCrear(r.proveedores);
  }));
  return form;
}

// Lo que falta antes de entregar (T16, F3): la factura sin emitir y lo que queda por cobrar de cada factura vigente.
function avisosEntrega(r) {
  if (r.sin_reparar || !r.factura) return [];
  const vs = (r.factura.vigentes || []).filter((f) => f.tipo !== "rectificativa");
  if (!vs.length) return ["Todavía no tiene factura: se emite en la orden, en «Factura» (art. 15.1)."];
  return vs.filter((f) => f.pendiente_cent > 0).map((f) => f.para === "aseguradora"
    ? `La aseguradora tiene por pagar ${euros(f.pendiente_cent)} de la factura ${f.codigo} (no se le pide al cliente).`
    : `Falta por cobrar ${euros(f.pendiente_cent)} de la factura ${f.codigo}.`);
}

function dialogoEntrega(r, alEntregar, volver) {
  const o = r.orden, dep = r.deposito;
  const nombreCliente = nombreDeCliente(r.cliente);
  const tipoDoc = dep.tipo === "presupuesto" ? "el presupuesto firmado" : "el resguardo de depósito";
  const elige = (valor, texto, detalle, marcado) => h("label", { class: "opcion-entrega" }, h("input", { type: "radio", name: "acredita", value: valor, checked: marcado }), h("span", {}, h("strong", {}, texto), h("span", { class: "tenue pequeno" }, detalle)));
  const identificacion = h("input", { maxlength: 300, placeholder: "Por ejemplo: enseña su documento y coincide con la ficha (sin apuntar el número)", "aria-label": "Cómo se identifica" });
  const etiquetaId = h("label", { hidden: true }, "Cómo se identifica (sale en la entrega)", identificacion);
  const nombre = h("input", { maxlength: 120, value: nombreCliente, autocomplete: "off", "aria-label": "Quién lo recoge" });
  const autorizado = h("input", { type: "checkbox" });
  const zona = lienzoFirma();
  // T16 (F3 de la auditoría): se entregaba un coche sin factura y sin cobrar sin decir nada. No se bloquea (puede haber
  // un acuerdo con el cliente), pero se avisa aquí y se pide confirmación al entregar.
  const faltaEntrega = avisosEntrega(r);
  const opciones = h("div", { class: "opciones-entrega", role: "radiogroup", "aria-label": "Cómo acredita el depósito" },
    elige("documento", `Enseña ${tipoDoc} ${dep.numero}`, "Art. 14.7.2: hace falta para retirar el vehículo.", true),
    elige("identificacion", "Lo ha perdido y se identifica", "Art. 14.7.3: a plena satisfacción del taller. Se apunta cómo.", false));
  opciones.addEventListener("change", () => { etiquetaId.hidden = opciones.querySelector("input:checked").value !== "identificacion"; });
  const caja = h("div", { class: "pantalla-recepcion" },
    h("div", { class: "cabecera-dialogo cabecera-recepcion" }, placa(r.vehiculo),
      h("div", {}, h("span", { class: "tenue pequeno" }, `Orden ${o.numero}`), h("h2", {}, r.sin_reparar ? "Devolver el coche sin reparar" : "Entregar el coche"), h("span", { class: "tenue" }, `${r.vehiculo.marca} ${r.vehiculo.modelo} · ${nombreCliente}`))),
    r.sin_reparar ? h("p", { class: "alerta" }, "No aceptó el presupuesto: el coche se devuelve como entró (art. 14.4).")
      : h("p", {}, h("strong", {}, `Trabajos aceptados: ${euros(r.aceptado_cent)}`), h("span", { class: "tenue pequeno" }, " IVA incluido. La factura se emite en la orden (art. 15.1).")),
    faltaEntrega.length ? h("div", { class: "alerta aviso-entrega" }, h("strong", {}, "Antes de entregar"), h("ul", {}, faltaEntrega.map((x) => h("li", {}, x))),
      h("span", { class: "tenue pequeno" }, "Se puede entregar igual: lo decide el taller, y ya lo has confirmado.")) : null,
    h("div", { class: "tarjeta bloque-recepcion" }, h("h3", {}, "1. Resguardo"), opciones, etiquetaId),
    h("div", { class: "tarjeta bloque-recepcion" }, h("h3", {}, "2. Quién lo recoge"),
      h("div", { class: "fila" }, h("label", {}, "Nombre", nombre), h("label", { class: "casilla" }, autorizado, "Lo recoge otra persona en nombre del cliente")),
      h("p", { class: "tenue pequeno" }, `Firma con el dedo que se lleva el coche. Se guardan la fecha, la hora y quién lo entrega (${estado.yo.nombre}).`),
      zona, h("button", { type: "button", class: "enlace", onclick: () => zona.lienzo.borrar() }, "Borrar y repetir")),
    h("div", { class: "acciones" }, h("button", { type: "button", class: "secundario", onclick: volver }, "Volver a la orden"), h("span", { class: "hueco-acciones" }),
      h("button", { type: "button", onclick: intenta(async () => {
        const acredita = opciones.querySelector("input:checked").value;
        if (acredita === "identificacion" && identificacion.value.trim().length < 5) { identificacion.focus(); throw new Error("Apunta cómo se identifica quien lo recoge (art. 14.7.3)."); }
        if (nombre.value.trim().length < 2) { nombre.focus(); throw new Error("Escribe quién recoge el coche."); }
        if (zona.lienzo.trazos < 5) throw new Error("Falta la firma de quien lo recoge.");
        const res = await api("POST", `/api/ordenes/${o.id}/entrega`, { acredita, identificacion: acredita === "identificacion" ? identificacion.value.trim() : null, recoge_nombre: nombre.value.trim(), autorizado: autorizado.checked, firma_png_base64: zona.lienzo.toDataURL("image/png") });
        avisa(`${o.numero}: coche ${r.sin_reparar ? "devuelto" : "entregado"}.`);
        verDocumentoTaller(res.documento, () => alEntregar(res));
      }) }, r.sin_reparar ? "Devolver y firmar" : "Entregar y firmar")));
  abreDialogo(caja);
}

// --- Taller (T6, TA1 completo): el tablero con todos los coches por estado ---
// Columnas de la orden; en cada coche, quién lo lleva, cuánto lleva en ese estado, la última foto y sus avisos
// (retraso frente a la entrega prevista, art. 14.2.f y 14.7.1.e; presupuesto que vence, 14.1; sin resguardo, 14.7).
// Se refresca solo cada minuto. «Pantalla grande» convierte el aparato en la tele del taller (sin nombres, importes
// ni fotos) y para salir hay que volver a entrar con el PIN.
const ICONO_COLUMNA = { recepcion: "gris", esperando_aceptacion: "aviso", en_taller: "conf", esperando_piezas: "en", listo: "ok", entregado: "gris" };
function tiempoEnEstado(horas) {
  if (horas < 1) return "ahora mismo";
  if (horas < 24) return `hace ${plural(horas, "hora", "horas")}`;
  const dias = Math.floor(horas / 24);
  return `hace ${plural(dias, "día", "días")}`;
}

async function pintaTaller() {
  // T7: el mecánico entra en «Mi trabajo»; el jefe de taller tiene además «Horas».
  estado.subTaller ||= estado.yo.rol === "profesional" ? "mecanico" : "tablero";
  if ((estado.subTaller === "horas" && !esDireccion()) || (estado.subTaller === "mecanico" && estado.yo.rol === "recepcion") || (estado.subTaller === "recambios" && !esGestion())) estado.subTaller = "tablero";
  if (estado.subTaller === "mecanico") return pintaMecanico();
  if (estado.subTaller === "recambios") return pintaRecambios();
  if (estado.subTaller === "horas") return pintaHoras();
  const f = estado.filtroTaller || (estado.filtroTaller = { responsable: "", texto: "", retraso: false });
  const consulta = () => `/api/taller/tablero?responsable=${encodeURIComponent(f.responsable)}&texto=${encodeURIComponent(f.texto)}&retraso=${f.retraso}`;
  let r = await api("GET", consulta());
  const tablero = h("div", { class: "tablero-taller" });
  const resumen = h("p", { class: "tenue" });
  const chips = h("div", { class: "chips", role: "group", "aria-label": "Quién lo lleva" });
  const recarga = async () => { if (estado.vista !== "taller" || estado.subTaller !== "tablero") return; r = await api("GET", consulta()); dibuja(); };
  const abre = (t) => intenta(() => (t.estado === "recepcion" ? pantallaRecepcion : pantallaOrden)(t.id, recarga));
  const tarjeta = (t) => h("li", {}, h("button", { type: "button", class: `coche-tablero${t.retraso_dias ? " con-retraso" : ""}`, onclick: abre(t), "aria-label": `${t.matricula || "Sin matrícula"}, ${t.coche}, ${t.responsable || "sin nadie"}` },
    t.foto ? imagenProtegida(`/api/ordenes/${t.id}/fotos/${t.foto.id}`, `Foto ${t.foto.fase === "taller" ? "del trabajo" : "de la recepción"} de ${t.matricula || t.coche}`, "miniatura-coche") : null,
    h("span", { class: "datos-coche" },
      h("span", { class: "fila-placa" }, placa({ matricula: t.matricula }), h("span", { class: "tenue pequeno" }, t.numero)),
      h("strong", {}, t.coche),
      h("span", { class: "tenue pequeno" }, t.cliente),
      t.espera ? h("span", { class: "pequeno" }, `Espera: ${t.espera}`) : null,
      h("span", { class: "pie-coche" },
        h("span", { class: `pastilla ${t.responsable ? "conf" : "gris"}` }, t.responsable || "Sin nadie"),
        h("span", { class: "tenue pequeno" }, tiempoEnEstado(t.horas_en_estado)),
        t.fotos ? h("span", { class: "tenue pequeno", title: "Fotos de la orden" }, `📷 ${t.fotos}`) : null),
      t.avisos.length ? h("span", { class: "avisos-coche" }, t.avisos.map((a) => h("span", { class: `pastilla ${a.clase}`, title: a.detalle }, a.texto))) : null)));
  const dibuja = () => {
    const mios = r.responsables.find((p) => p.id === estado.yo.id);
    const chip = (valor, texto, cuenta) => h("button", { type: "button", class: `chip${f.responsable === valor ? " activa" : ""}`, "aria-pressed": String(f.responsable === valor), onclick: () => { f.responsable = valor; recarga(); } }, texto, cuenta !== undefined ? h("span", { class: "cuenta" }, String(cuenta)) : null);
    chips.replaceChildren(...limpia([chip("", "Todos"), mios ? chip("yo", "Los míos", mios.coches) : null,
      r.responsables.filter((p) => p.id !== estado.yo.id).map((p) => chip(String(p.id), p.activa ? p.nombre : `${p.nombre} (ya no está)`, p.coches)),
      chip("sin", "Sin nadie", r.sin_responsable)]));
    resumen.textContent = `${plural(r.total, "coche en el taller", "coches en el taller")}${r.con_retraso ? ` · ${r.con_retraso} con retraso` : ""} · entregados de los últimos ${r.dias_entregados} días`;
    tablero.replaceChildren(...r.columnas.map((c) => h("section", { class: `columna-tablero ${ICONO_COLUMNA[c.estado]}`, "aria-label": c.texto },
      h("h2", {}, c.texto, h("span", { class: "cuenta" }, String(c.coches.length))),
      c.coches.length ? h("ul", {}, c.coches.map(tarjeta)) : h("p", { class: "tenue pequeno vacio-columna" }, f.responsable || f.texto || f.retraso ? "Nada con este filtro." : "Ninguno."))));
  };
  const buscar = h("input", { type: "search", value: f.texto, maxlength: 60, placeholder: "Matrícula, orden, coche o cliente", "aria-label": "Buscar en el tablero" });
  let espera;
  buscar.addEventListener("input", () => { clearTimeout(espera); espera = setTimeout(() => { f.texto = buscar.value.trim(); recarga().catch((e) => avisa(e.message, true)); }, 250); });
  const retraso = h("input", { type: "checkbox", checked: f.retraso });
  retraso.addEventListener("change", () => { f.retraso = retraso.checked; recarga().catch((e) => avisa(e.message, true)); });
  const pantalla = esGestion() ? h("button", { type: "button", class: "secundario", onclick: intenta(async () => {
    if (!(await confirma("¿Usar este aparato como pantalla grande del taller?", ["Se cierra tu sesión. La pantalla enseña matrícula, coche, estado, quién lo lleva y los avisos: sin nombres de clientes, sin importes y sin fotos.", "La matrícula sale: ponla donde no la vean los clientes que esperan.", "Para salir, hay que volver a entrar con un PIN."], "Usar como pantalla grande"))) return;
    const res = await api("POST", "/api/taller/pantalla");
    estado.token = res.token; estado.pantalla = true;
    try { sessionStorage.setItem("centros_token", res.token); sessionStorage.setItem("centros_pantalla", "1"); } catch { /* nada */ }
    pintaPantalla();
  }) }, "Pantalla grande") : null;
  dibuja();
  pinta(h("div", { class: "cabecera-vista" }, h("div", {}, h("h1", {}, "Taller"), resumen),
    h("div", { class: "acciones" }, pantalla)),
  barraTaller(),
  h("div", { class: "filtros-agenda filtros-taller" }, chips, buscar, h("label", { class: "casilla" }, retraso, "Solo con retraso")),
  tablero,
  h("p", { class: "tenue pequeno" }, "Retraso: la fecha prevista de entrega del presupuesto aceptado (RD 1457/1986, art. 14.2.f) o del resguardo (art. 14.7.1.e) ya ha pasado. Borrador sin revisión legal."));
  estado.relojesId.push(setInterval(() => { if (!document.getElementById("dialogo").open) recarga().catch(() => {}); }, 60000));
}

// --- Taller (T7, TA15): el tablero del mecánico y las horas a la vista del jefe de taller ---
// Cada uno empieza, para y termina sus trabajos de mano de obra (un reloj por persona: empezar otro para el que tenía).
// Se empieza con el coche en el taller y el trabajo aceptado (RD 1457/1986, art. 14.5). Sin nombres de clientes ni
// importes: no hacen falta para trabajar. «Horas» (jefe de taller): trabajadas, previstas (lo que se cobra) y reales
// por mecánico, lo que se pierde en cada trabajo terminado y quién está con qué ahora mismo.
function minutosTexto(m) {
  if (m === null || m === undefined) return "—";
  const signo = m < 0 ? "−" : "", n = Math.abs(m), horas = Math.floor(n / 60), min = n % 60;
  return horas ? `${signo}${horas} h${min ? ` ${String(min).padStart(2, "0")} min` : ""}` : `${signo}${min} min`;
}
function pastillaDiferencia(d) {
  if (d === null || d === undefined) return h("span", { class: "pastilla gris", title: "Este trabajo no tiene horas previstas: se cobra a precio cerrado" }, "Sin horas previstas");
  if (d > 0) return h("span", { class: "pastilla mal" }, `Se pierden ${minutosTexto(d)}`);
  if (d < 0) return h("span", { class: "pastilla ok" }, `${minutosTexto(-d)} por debajo`);
  return h("span", { class: "pastilla ok" }, "Lo previsto");
}
function barraTaller() {
  const opciones = [["tablero", "Tablero"]];
  if (estado.yo.rol !== "recepcion") opciones.push(["mecanico", "Mi trabajo"]);
  if (esGestion()) opciones.push(["recambios", "Recambios"]);
  if (esDireccion()) opciones.push(["horas", "Horas"]);
  return h("div", { class: "pestanas pestanas-taller", role: "tablist", "aria-label": "Vista del taller" }, opciones.map(([clave, texto]) =>
    h("button", { type: "button", role: "tab", class: estado.subTaller === clave ? "activa" : "", "aria-selected": String(estado.subTaller === clave), onclick: () => {
      for (const t of estado.relojesId) clearInterval(t);
      estado.relojesId = [];
      estado.subTaller = clave;
      pintaTaller().catch((e) => avisa(e.message, true));
    } }, texto)));
}
function refrescoTaller(sub, fn, cada = 30000) {
  estado.relojesId.push(setInterval(() => { if (estado.vista === "taller" && estado.subTaller === sub && !document.getElementById("dialogo").open) fn().catch(() => {}); }, cada));
}

async function pintaMecanico() {
  let r = await api("GET", "/api/taller/mecanico");
  const cuerpo = h("div", { class: "tablero-mecanico" });
  const recarga = async (nuevo) => { r = nuevo || await api("GET", "/api/taller/mecanico"); dibuja(); };
  const empieza = (t) => intenta(async () => { await recarga(await api("POST", `/api/taller/trabajos/${t.id}/empezar`)); avisa(`En marcha: ${t.descripcion}.`); });
  const para = intenta(async () => { await recarga(await api("POST", "/api/taller/parar", {})); avisa("Reloj parado."); });
  const termina = (t) => intenta(async () => {
    if (!(await confirma(`¿Terminar «${t.descripcion}»?`, ["Se para el reloj y el trabajo ya no se vuelve a empezar.", `Previsto ${minutosTexto(t.previstas_min)}; real ${minutosTexto(t.reales_min)}.`], "Terminar"))) return;
    await recarga(await api("POST", `/api/taller/trabajos/${t.id}/terminar`));
    avisa(`Terminado: ${t.descripcion}.`);
  });
  const filaTrabajo = (t) => {
    const mio = t.en_marcha.some((x) => x.persona_id === estado.yo.id);
    const otros = t.en_marcha.filter((x) => x.persona_id !== estado.yo.id);
    return h("li", { class: `trabajo-mecanico${mio ? " en-marcha" : ""}` },
      h("div", { class: "quien" }, h("strong", {}, t.descripcion),
        h("span", { class: "tenue pequeno" }, `Previsto ${minutosTexto(t.previstas_min)} · real ${minutosTexto(t.reales_min)}${t.quienes.length ? ` · ${t.quienes.join(", ")}` : ""}`)),
      h("span", { class: "estado-trabajo" },
        t.terminado_en ? h("span", { class: "pastilla ok" }, "Terminado") : null,
        otros.map((x) => h("span", { class: "pastilla conf" }, `${x.persona} con él`)),
        t.reales_min || t.terminado_en ? pastillaDiferencia(t.diferencia_min) : null),
      h("span", { class: "botones-trabajo" },
        t.terminado_en ? null
          : mio ? [h("button", { type: "button", class: "secundario", onclick: para }, "Parar"), h("button", { type: "button", onclick: termina(t) }, "Terminar")]
          : t.puede_empezar ? [h("button", { type: "button", onclick: empieza(t) }, "Empezar"), t.reales_min ? h("button", { type: "button", class: "secundario", onclick: termina(t) }, "Terminar") : null]
          : h("span", { class: "tenue pequeno" }, "Se empieza con el coche en el taller")));
  };
  const tarjetaCoche = (o) => h("li", { class: "tarjeta coche-mecanico" },
    h("div", { class: "cabecera-coche" }, placa({ matricula: o.matricula }),
      h("div", { class: "quien" }, h("strong", {}, o.coche), h("span", { class: "tenue pequeno" }, `${o.numero}${o.motivo ? ` · ${o.motivo}` : ""}`)),
      h("span", { class: `pastilla ${CLASE_ESTADO_ORDEN[o.estado]}` }, (CAMINO_ORDEN.find((x) => x[0] === o.estado) || [o.estado, o.estado])[1]),
      h("button", { type: "button", class: "enlace pequeno", onclick: intenta(() => pantallaOrden(o.id, () => recarga())) }, "Ver la orden")),
    h("ul", { class: "trabajos-mecanico" }, o.trabajos.map(filaTrabajo)));
  const dibuja = () => {
    const m = r.en_marcha;
    const ahora = m ? h("section", { class: "tarjeta reloj-mecanico", "aria-live": "polite" },
      h("span", { class: "tenue pequeno" }, "En marcha"),
      h("div", { class: "cabecera-coche" }, placa({ matricula: m.matricula }), h("div", { class: "quien" }, h("strong", {}, m.descripcion), h("span", { class: "tenue pequeno" }, `${m.coche} · ${m.numero}`))),
      h("p", { class: "cifras-reloj" }, h("strong", { class: "cifra" }, minutosTexto(m.minutos)), h("span", { class: "tenue" }, ` desde las ${m.desde.slice(11, 16)} · en total ${minutosTexto(m.reales_min)} de ${minutosTexto(m.previstas_min)} previstos`)),
      m.diferencia_min > 0 ? h("p", { class: "alerta" }, `Ya pasa ${minutosTexto(m.diferencia_min)} de lo previsto. Si hay algo más que hacer, díselo al jefe de taller: puede ser una avería oculta (art. 14.6).`) : null,
      h("div", { class: "acciones" }, h("button", { type: "button", class: "secundario", onclick: para }, "Parar"), h("button", { type: "button", onclick: termina({ id: m.trabajo_id, descripcion: m.descripcion, previstas_min: m.previstas_min, reales_min: m.reales_min }) }, "Terminar")))
      : h("section", { class: "tarjeta reloj-mecanico parado" }, h("strong", {}, "Nada en marcha"), h("span", { class: "tenue pequeno" }, "Pulsa «Empezar» en el trabajo que vas a hacer. Si empiezas otro, el anterior se para solo."));
    cuerpo.replaceChildren(...limpia([ahora,
      h("h2", {}, "Mis coches", h("span", { class: "cuenta" }, String(r.mios.length))),
      r.mios.length ? h("ul", { class: "lista-coches-mecanico" }, r.mios.map(tarjetaCoche)) : h("p", { class: "tenue" }, "No llevas ningún coche. Quédate uno de los que no lleva nadie."),
      h("h2", {}, "Sin nadie", h("span", { class: "cuenta" }, String(r.sin_nadie.length))),
      r.sin_nadie.length ? [h("p", { class: "tenue pequeno" }, "Al empezar un trabajo de uno de estos, te quedas el coche (queda apuntado)."), h("ul", { class: "lista-coches-mecanico" }, r.sin_nadie.map(tarjetaCoche))] : h("p", { class: "tenue" }, "Todos los coches del taller tienen a alguien.")]));
  };
  dibuja();
  pinta(h("div", { class: "cabecera-vista" }, h("div", {}, h("h1", {}, "Taller"), h("p", { class: "tenue" }, `${r.persona.nombre} · hoy ${minutosTexto(r.hoy_min)} en coches`))),
    barraTaller(), cuerpo,
    h("p", { class: "tenue pequeno" }, "El tiempo de cada trabajo va de «Empezar» a «Parar». No es el registro de jornada. Borrador sin revisión legal ni laboral."));
  refrescoTaller("mecanico", () => recarga());
}

function dialogoParar(m, alParar) {
  const nota = h("input", { maxlength: 300, required: true, minlength: 3, placeholder: "Por ejemplo: se olvidó de parar al irse a comer" });
  const hora = h("input", { type: "time", value: m.desde.slice(11, 16) });
  const corregir = h("input", { type: "checkbox" });
  const etiquetaHora = h("label", { hidden: true }, "Hora a la que paró de verdad", hora);
  corregir.addEventListener("change", () => { etiquetaHora.hidden = !corregir.checked; });
  const form = h("form", {}, h("h2", {}, `Parar el reloj de ${m.persona}`),
    h("p", {}, `${m.descripcion} · ${m.matricula || "sin matrícula"} · desde las ${m.desde.slice(11, 16)} (${minutosTexto(m.minutos)}).`),
    h("label", {}, "Por qué (queda apuntado con tu nombre)", nota),
    h("label", { class: "casilla" }, corregir, "Se olvidó de pararlo: poner la hora buena"), etiquetaHora,
    h("div", { class: "acciones" }, h("button", { type: "button", class: "secundario", onclick: cierraDialogo }, "Cancelar"), h("button", { type: "submit" }, "Parar")));
  form.addEventListener("submit", intenta(async (ev) => {
    ev.preventDefault();
    const datos = { persona_id: m.persona_id, nota: nota.value.trim() };
    if (corregir.checked) datos.fin = `${m.desde.slice(0, 10)}T${hora.value}:00`;
    await api("POST", "/api/taller/parar", datos);
    cierraDialogo();
    avisa(`Parado el reloj de ${m.persona}.`);
    alParar();
  }));
  abreDialogo(form);
}

async function pintaHoras() {
  const hoy = hoyISO(), d = new Date(`${hoy}T12:00`);
  const lunes = new Date(d); lunes.setDate(d.getDate() - ((d.getDay() + 6) % 7));
  const iso = (x) => `${x.getFullYear()}-${String(x.getMonth() + 1).padStart(2, "0")}-${String(x.getDate()).padStart(2, "0")}`;
  const periodos = { hoy: ["Hoy", hoy], semana: ["Esta semana", iso(lunes)], mes: ["Este mes", `${hoy.slice(0, 8)}01`] };
  estado.periodoHoras ||= "semana";
  let r = await api("GET", `/api/taller/horas?desde=${periodos[estado.periodoHoras][1]}&hasta=${hoy}`);
  const cuerpo = h("div", { class: "horas-taller" });
  const recarga = async () => { r = await api("GET", `/api/taller/horas?desde=${periodos[estado.periodoHoras][1]}&hasta=${hoy}`); dibuja(); };
  const chips = h("div", { class: "chips", role: "group", "aria-label": "Periodo" });
  const titulo = h("p", { class: "tenue" });
  const dibuja = () => {
    titulo.textContent = `Horas ${rangoFechas(r.desde, r.hasta)}`;
    chips.replaceChildren(...Object.entries(periodos).map(([k, [texto]]) => h("button", { type: "button", class: `chip${estado.periodoHoras === k ? " activa" : ""}`, "aria-pressed": String(estado.periodoHoras === k), onclick: () => { estado.periodoHoras = k; recarga().catch((e) => avisa(e.message, true)); } }, texto)));
    const t = r.total, perdido = t.reales_min - t.previstas_min;
    const cifra = (titulo, valor, detalle, clase = "") => h("div", { class: `tarjeta cifra-horas ${clase}` }, h("span", { class: "tenue pequeno" }, titulo), h("strong", { class: "cifra" }, valor), h("span", { class: "tenue pequeno" }, detalle));
    cuerpo.replaceChildren(
      h("div", { class: "cifras-horas" },
        cifra("Horas en coches", minutosTexto(t.trabajadas_min), "De empezar a parar, todo el equipo"),
        cifra("Previstas de lo terminado", minutosTexto(t.previstas_min), "Lo que se cobra por esos trabajos"),
        cifra("Reales de lo terminado", minutosTexto(t.reales_min), "Lo que de verdad costaron"),
        cifra(perdido > 0 ? "Se pierde" : "Se gana", minutosTexto(Math.abs(perdido)), "Reales menos previstas", perdido > 0 ? "mal" : "ok")),
      h("section", { class: "tarjeta" }, h("h2", {}, "Ahora mismo", h("span", { class: "cuenta" }, String(r.en_marcha.length))),
        r.en_marcha.length ? h("ul", { class: "lista-marcha" }, r.en_marcha.map((m) => h("li", {},
          placa({ matricula: m.matricula }),
          h("div", { class: "quien" }, h("strong", {}, m.persona), h("span", { class: "tenue pequeno" }, `${m.descripcion} · ${m.numero} · desde las ${m.desde.slice(11, 16)} (${minutosTexto(m.minutos)})`)),
          h("span", { class: "tenue pequeno" }, `${minutosTexto(m.reales_min)} de ${minutosTexto(m.previstas_min)}`),
          m.pasado ? h("span", { class: "pastilla mal" }, "Ya pasa de lo previsto") : h("span", { class: "pastilla conf" }, "En marcha"),
          h("button", { type: "button", class: "enlace pequeno", onclick: () => dialogoParar(m, () => recarga()) }, "Parar o corregir"))))
          : h("p", { class: "tenue" }, "Nadie tiene un trabajo en marcha.")),
      h("section", { class: "tarjeta" }, h("h2", {}, "Por mecánico"),
        h("div", { class: "tabla-scroll" }, h("table", { class: "tabla-horas" },
          h("thead", {}, h("tr", {}, h("th", {}, "Quién"), h("th", {}, "En coches"), h("th", {}, "Trabajos terminados"), h("th", {}, "Previstas"), h("th", {}, "Reales"), h("th", {}, "Diferencia"))),
          h("tbody", {}, r.personas.map((p) => h("tr", {},
            h("td", {}, h("strong", {}, p.nombre), h("span", { class: "tenue pequeno" }, ` ${nombreRol(p.rol)}`)),
            h("td", {}, minutosTexto(p.trabajadas_min)), h("td", {}, String(p.trabajos)),
            h("td", {}, minutosTexto(p.previstas_min)), h("td", {}, minutosTexto(p.reales_min)),
            h("td", {}, p.trabajos ? pastillaDiferencia(p.diferencia_min) : h("span", { class: "tenue" }, "—"))))))),
        h("p", { class: "tenue pequeno" }, "Si varios hacen un trabajo, sus horas previstas se reparten según el tiempo de cada uno. «En coches» cuenta todo lo que hizo en el periodo, terminado o no.")),
      h("section", { class: "tarjeta" }, h("h2", {}, "Trabajos terminados", h("span", { class: "cuenta" }, String(r.terminados.length))),
        r.terminados.length ? h("ul", { class: "lista-terminados" }, r.terminados.map((x) => h("li", {},
          placa({ matricula: x.matricula }),
          h("div", { class: "quien" }, h("strong", {}, x.descripcion), h("span", { class: "tenue pequeno" }, `${x.numero} · ${x.quienes.join(", ") || "sin tiempo apuntado"} · terminado el ${fecha(x.terminado_en.slice(0, 10))}`)),
          h("span", { class: "tenue pequeno" }, `${minutosTexto(x.reales_min)} de ${minutosTexto(x.previstas_min)}`),
          x.sin_tiempo ? h("span", { class: "pastilla aviso", title: "Se terminó sin empezar el reloj" }, "Sin tiempo apuntado") : pastillaDiferencia(x.diferencia_min),
          h("button", { type: "button", class: "enlace pequeno", onclick: intenta(() => pantallaOrden(x.orden_id, () => recarga())) }, "Ver la orden"))))
          : h("p", { class: "tenue" }, "Ningún trabajo terminado en este periodo.")));
  };
  dibuja();
  pinta(h("div", { class: "cabecera-vista" }, h("div", {}, h("h1", {}, "Taller"), titulo), chips),
    barraTaller(), cuerpo,
    h("p", { class: "tenue pequeno" }, "Previstas: las horas de cada trabajo en el presupuesto aceptado, que es lo que se cobra. Reales: de «Empezar» a «Parar». No es el registro de jornada. Cómo se usan estos datos con el equipo lo dice el asesor laboral. Borrador sin revisión legal."));
  refrescoTaller("horas", recarga, 60000);
}

// La pantalla grande del taller: solo el tablero, en letra grande, sin nombres, importes ni fotos. Se refresca cada
// 30 segundos. La sesión solo puede leer esto (lo comprueba el servidor).
async function pintaPantalla() {
  estado.pantalla = true;
  for (const t of estado.relojesId) clearInterval(t);
  estado.relojesId = [];
  document.getElementById("cabecera").hidden = true;
  document.body.classList.add("modo-pantalla");
  const caja = h("div", { class: "pantalla-taller" });
  const dibuja = (r) => {
    const reloj = new Date().toLocaleTimeString("es-ES", { hour: "2-digit", minute: "2-digit" });
    caja.replaceChildren(
      h("header", { class: "cabecera-pantalla" }, h("h1", {}, r.centro), h("span", {}, `${plural(r.total, "coche", "coches")} en el taller${r.con_retraso ? ` · ${r.con_retraso} con retraso` : ""}`), h("strong", { class: "reloj" }, reloj)),
      h("div", { class: "tablero-taller grande" }, r.columnas.map((c) => h("section", { class: `columna-tablero ${ICONO_COLUMNA[c.estado]}` },
        h("h2", {}, c.texto, h("span", { class: "cuenta" }, String(c.coches.length))),
        h("ul", {}, c.coches.map((t) => h("li", { class: `coche-tablero${t.retraso_dias ? " con-retraso" : ""}` },
          h("span", { class: "datos-coche" }, placa({ matricula: t.matricula }), h("strong", {}, t.coche),
            h("span", { class: "pie-coche" }, h("span", { class: `pastilla ${t.responsable ? "conf" : "gris"}` }, t.responsable || "Sin nadie"), h("span", { class: "tenue" }, tiempoEnEstado(t.horas_en_estado))),
            t.espera ? h("span", {}, `Espera: ${t.espera}`) : null,
            t.avisos.length ? h("span", { class: "avisos-coche" }, t.avisos.map((a) => h("span", { class: `pastilla ${a.clase}` }, a.texto))) : null))))))),
      h("button", { type: "button", class: "enlace salir-pantalla", onclick: () => { document.body.classList.remove("modo-pantalla"); estado.pantalla = false; salirSesion(true); } }, "Salir de la pantalla grande (pide un PIN)"));
  };
  const carga = async () => {
    try { dibuja(await api("GET", "/api/taller/pantalla")); } catch (e) { if (estado.token) avisa(e.message, true); }
  };
  pinta(caja);
  await carga();
  estado.relojesId.push(setInterval(carga, 30000));
}

// Gestión › Inspección (jefe de taller): los puntos de la plantilla. Cambiarla no cambia las recepciones hechas.
async function vistaInspeccion() {
  const r = await api("GET", "/api/recepcion/plantilla?todos=true");
  const caja = h("div", { class: "tarjeta" });
  const pinta2 = (lista) => {
    const grupos = [...new Set(lista.map((p) => p.grupo))];
    const nueva = h("form", { class: "fila" },
      h("label", {}, "Grupo", h("input", { name: "grupo", required: true, maxlength: 40, list: "grupos-inspeccion", placeholder: "Frenos, Luces…" }), h("datalist", { id: "grupos-inspeccion" }, grupos.map((g) => h("option", { value: g })))),
      h("label", {}, "Punto", h("input", { name: "nombre", required: true, maxlength: 80 })),
      h("div", { class: "acciones" }, h("button", { type: "submit" }, "Añadir")));
    nueva.addEventListener("submit", intenta(async (ev) => {
      ev.preventDefault();
      const res = await api("POST", "/api/recepcion/plantilla", { grupo: valor(nueva, "grupo"), nombre: valor(nueva, "nombre") });
      avisa("Punto añadido."); pinta2(res.puntos);
    }));
    caja.replaceChildren(...limpia([h("h2", {}, "Inspección de la recepción"),
      h("p", { class: "tenue" }, "Los puntos que se revisan al recibir cada coche. Cambiarlos no cambia las recepciones ya hechas."),
      r.nota ? h("p", { class: "tenue pequeno" }, r.nota) : null,
      grupos.map((g) => h("section", { class: "grupo-inspeccion" }, h("h3", {}, g),
        h("table", { class: "tabla-tickets tabla-gestion" }, h("tbody", {}, lista.filter((p) => p.grupo === g).map((p) => {
          const nombre = h("input", { value: p.nombre, maxlength: 80, "aria-label": `Nombre del punto ${p.nombre}` });
          return h("tr", { class: p.activo ? null : "retirado" },
            h("td", {}, h("div", { class: "acciones-fila" }, nombre, h("button", { type: "button", class: "secundario pequeno", onclick: intenta(async () => {
              const res = await api("PATCH", `/api/recepcion/plantilla/${p.id}`, { nombre: nombre.value }); avisa("Guardado."); pinta2(res.puntos);
            }) }, "Guardar"), p.ejemplo ? h("span", { class: "pastilla aviso" }, "Ejemplo") : null)),
            h("td", {}, h("button", { type: "button", class: "secundario pequeno", onclick: intenta(async () => {
              const res = await api("PATCH", `/api/recepcion/plantilla/${p.id}`, { activo: !p.activo }); pinta2(res.puntos);
            }) }, p.activo ? "Retirar" : "Volver a usar")));
        }))))),
      h("h3", {}, "Añadir un punto"), nueva]));
  };
  pinta2(r.puntos);
  return caja;
}

// Gestión › Vacunas y desparasitaciones (solo dirección): las pautas de la cartilla con su intervalo. Las del perfil
// son ejemplos y lo dicen; al cambiar el intervalo pasa a ser el de la clínica.
async function vistaPautas() {
  const r = await api("GET", "/api/pautas?todas=true");
  const caja = h("div", { class: "tarjeta" });
  const pinta2 = (lista) => {
    const fila = (p) => {
      const dias = h("input", { type: "number", min: 7, max: 1825, value: String(p.intervalo_dias), "aria-label": `Cada cuántos días: ${p.nombre}`, class: "corto" });
      return h("tr", { class: p.activa ? null : "retirado" },
        h("td", {}, h("strong", {}, p.nombre), h("span", { class: "tenue pequeno" }, ` ${p.tipo_texto.toLowerCase()}`)),
        h("td", { class: "pequeno" }, p.especies.length ? p.especies.map((e) => r.especies[e]).join(", ") : "Todas"),
        h("td", {}, h("div", { class: "acciones-fila" }, dias, h("span", { class: "pequeno" }, "días"),
          h("button", { type: "button", class: "secundario pequeno", onclick: intenta(async () => {
            const res = await api("PATCH", `/api/pautas/${p.id}`, { intervalo_dias: Number(dias.value) });
            avisa(`${p.nombre}: cada ${dias.value} días.`); pinta2(res.pautas);
          }) }, "Guardar")),
          p.intervalo_ejemplo ? h("span", { class: "pastilla aviso" }, "Ejemplo: revísalo") : null),
        h("td", {}, h("button", { type: "button", class: "secundario pequeno", onclick: intenta(async () => {
          const res = await api("PATCH", `/api/pautas/${p.id}`, { activa: !p.activa }); pinta2(res.pautas);
        }) }, p.activa ? "Retirar" : "Volver a usar")));
    };
    const nueva = h("form", { class: "fila" },
      h("label", {}, "Nombre", h("input", { name: "nombre", required: true, maxlength: 80 })),
      h("label", {}, "Tipo", h("select", { name: "tipo" }, Object.entries(r.tipos).map(([k, v]) => h("option", { value: k }, v)))),
      h("label", {}, "Cada cuántos días", h("input", { name: "dias", type: "number", min: 7, max: 1825, required: true })),
      h("button", { type: "submit", class: "secundario" }, "Añadir"));
    nueva.addEventListener("submit", intenta(async (ev) => {
      ev.preventDefault();
      const res = await api("POST", "/api/pautas", { nombre: valor(nueva, "nombre"), tipo: valor(nueva, "tipo"), especies: [], intervalo_dias: Number(valor(nueva, "dias")) });
      avisa("Pauta añadida (para todas las especies)."); pinta2(res.pautas);
    }));
    caja.replaceChildren(h("h2", {}, "Pautas de la cartilla"),
      h("p", { class: "tenue" }, "Al apuntar una dosis, la próxima fecha sale de aquí (el veterinario la puede cambiar en cada dosis)."),
      r.nota ? h("p", { class: "alerta suave" }, r.nota) : null,
      h("div", { class: "tabla-desliza" }, h("table", { class: "tabla-tickets" }, h("thead", {}, h("tr", {}, h("th", {}, "Qué"), h("th", {}, "Especies"), h("th", {}, "Cada cuánto"), h("th", {}, ""))), h("tbody", {}, lista.map(fila)))),
      h("h3", {}, "Añadir otra"), nueva);
  };
  pinta2(r.pautas);
  return caja;
}

// «Hoy»: lo que toca este mes a cada animal (y lo vencido), con un solo WhatsApp ya escrito para su dueño. Arriba,
// lo que hay que hacer (sin cita y sin avisar); lo que ya tiene cita o está avisado, plegado debajo.
function tarjetaVacunasMes(lista, alAvisar) {
  if (!lista) return null;
  const pend = lista.filter((v) => v.pendiente), hechos = lista.filter((v) => !v.pendiente);
  const avisar = (v) => Promise.all(v.dosis.map((d) => api("POST", `/api/dosis/${d.dosis_id}/avisado`))).then(alAvisar, (e) => avisa(e.message, true));
  const fila = (v) => h("li", { class: `vacuna-mes ${v.estado}` },
    h("div", {}, h("button", { type: "button", class: "enlace-nombre", onclick: () => { estado.animalElegido = v.animal_id; estado.pestanaFicha = "sector"; abreFicha(v.cliente_id); } }, `${ICONO_ESPECIE[v.especie] || "🐾"} ${v.animal}`),
      h("span", { class: "tenue pequeno" }, `${v.dosis.map((d) => d.pauta).join(" · ")}`),
      h("span", { class: "tenue pequeno" }, v.cliente)),
    h("div", { class: "cuando-dosis" }, pastillaDosis(v), h("span", { class: "pequeno" }, cuandoDosis(v)),
      v.cita ? h("span", { class: "tenue pequeno" }, `Tiene cita el ${fechaHora(v.cita)}`)
        : v.avisado_en ? h("span", { class: "tenue pequeno" }, `Avisado el ${fecha(v.avisado_en.slice(0, 10))} (${v.avisado_por})`)
          : v.telefono ? h("a", { class: "boton whatsapp pequeno", href: enlaceWhatsApp(v.telefono, v.whatsapp), target: "_blank", rel: "noopener", onclick: () => { avisar(v); } }, "Avisar por WhatsApp")
            : h("span", { class: "tenue pequeno" }, "Sin teléfono en la ficha")));
  return h("section", { class: "tarjeta vacunas-mes" },
    h("div", { class: "titulo-bloque" }, h("h2", {}, "Vacunas de este mes"), lista.length ? h("span", { class: "tenue pequeno" }, `${plural(pend.length, "por avisar", "por avisar")}`) : null),
    h("p", { class: "tenue pequeno" }, "Vacunas y desparasitaciones que tocan hasta fin de mes (o en 30 días) y las vencidas."),
    pend.length ? h("ul", { class: "lista-proximas" }, pend.slice(0, 8).map(fila)) : h("p", { class: "tenue" }, lista.length ? "Todos avisados o con cita." : "Este mes no le toca nada a ningún animal."),
    pend.length > 8 ? h("details", { class: "versiones" }, h("summary", {}, `Ver ${plural(pend.length - 8, "más por avisar", "más por avisar")}`), h("ul", { class: "lista-proximas" }, pend.slice(8).map(fila))) : null,
    hechos.length ? h("details", { class: "versiones" }, h("summary", {}, `Con cita o ya avisados (${hechos.length})`), h("ul", { class: "lista-proximas" }, hechos.map(fila))) : null,
    pend.length ? h("p", { class: "tenue pequeno" }, "El botón abre WhatsApp con el mensaje escrito: lo mandas tú. Queda apuntado quién avisó.") : null);
}

// ---------- nutrición (D3): mediciones con IMC y objetivo (NU1) y planes de dieta con menú semanal (NU2) ----------
// Las cifras en formato español; el IMC y su tramo los calcula el servidor (código fijo), aquí solo se pintan.
function num1(n) { return n === null || n === undefined ? "—" : Number(n).toLocaleString("es-ES", { maximumFractionDigits: 1 }); }
function leeNumero(texto, etiqueta) {
  const t = String(texto || "").trim().replace(/\s/g, "").replace(",", ".");
  if (!t) return null;
  const n = Number(t);
  if (!Number.isFinite(n)) throw new Error(`${etiqueta}: escribe un número (por ejemplo, 72,5).`);
  return n;
}
function cambioMedida(n, unidad) {
  if (n === null || n === undefined) return null;
  if (n === 0) return "Igual que la primera";
  return `${n > 0 ? "+" : "−"}${num1(Math.abs(n))} ${unidad} desde la primera`;
}
function pastillaTramo(t) {
  if (!t) return null;
  return h("span", { class: `pastilla tramo-imc ${t.nivel === "atencion" ? "aviso" : t.nivel === "normal" ? "conf" : "gris"}`, title: "Clasificación de la OMS para adultos. Orientativa: la valoración es del profesional." }, t.nombre);
}
function textoFalta(r) {
  if (r.falta === undefined || r.falta === null) return null;
  if (Math.abs(r.falta) < 0.05) return "objetivo conseguido";
  return `faltan ${num1(Math.abs(r.falta))} ${r.unidad} por ${r.falta < 0 ? "bajar" : "subir"}`;
}

function bloqueMediciones(c) {
  const cuerpo = h("div", {}, h("p", { class: "cargando" }, "Cargando…"));
  const nueva = h("button", { type: "button", class: "pequeno", hidden: true }, "Nueva medición");
  let elegida = "peso_kg";
  let datos = null;
  const pintaBloque = () => {
    const r = datos;
    nueva.hidden = !r.mediciones.length;
    nueva.onclick = () => dialogoMedicion(c, r, null, recibe);
    if (!r.mediciones.length) {
      cuerpo.replaceChildren(h("div", { class: "vacio-grande" }, h("strong", {}, "Sin mediciones"),
        h("span", {}, "Apunta peso, talla, grasa, músculo y perímetros en cada consulta: verás el IMC, la evolución en una gráfica y cuánto falta para el objetivo."),
        h("button", { type: "button", onclick: () => dialogoMedicion(c, r, null, recibe) }, "Apuntar la primera medición")));
      return;
    }
    const ult = r.mediciones[0];
    const conImc = r.mediciones.find((m) => m.imc !== null);
    const res = r.resumen;
    const tile = (clave, extra) => {
      const x = res[clave];
      if (!x) return null;
      return h("div", { class: `cifra-medida${clave === elegida ? " elegida" : ""}` },
        h("span", { class: "tenue pequeno" }, x.etiqueta),
        h("strong", {}, num1(x.ultimo), h("small", {}, ` ${x.unidad}`)),
        h("span", { class: "tenue pequeno" }, cambioMedida(x.cambio, x.unidad) || `El ${fecha(x.fecha)}`), extra || null);
    };
    const cifras = h("div", { class: "cifras-medidas" },
      tile("peso_kg"),
      h("div", { class: "cifra-medida" }, h("span", { class: "tenue pequeno" }, "IMC"),
        h("strong", {}, conImc ? num1(conImc.imc) : "—"),
        conImc ? pastillaTramo(conImc.tramo) : h("span", { class: "tenue pequeno" }, "Falta la talla para calcularlo"),
        conImc ? h("span", { class: "tenue pequeno" }, `Talla ${num1(conImc.talla_cm)} cm`) : null),
      tile("grasa_pct"), tile("musculo_kg"), tile("cintura_cm"));
    const o = r.objetivo;
    const partesObj = [];
    if (o) {
      for (const k of ["peso_kg", "grasa_pct", "cintura_cm"]) if (o[k] !== null && o[k] !== undefined) {
        const x = res[k]; const etq = { peso_kg: "peso", grasa_pct: "grasa", cintura_cm: "cintura" }[k];
        const uni = { peso_kg: "kg", grasa_pct: "%", cintura_cm: "cm" }[k];
        partesObj.push(`${etq} ${num1(o[k])} ${uni}` + (x && textoFalta(x) ? ` (${textoFalta(x)})` : ""));
      }
    }
    const objetivo = h("div", { class: "objetivo-nutricion" },
      h("div", {}, h("strong", {}, "Objetivo"),
        o ? h("span", {}, [partesObj.join(" · "), o.texto].filter(Boolean).join(". ") + (o.para_fecha ? ` · para el ${fecha(o.para_fecha)}` : ""))
          : h("span", { class: "tenue" }, "Sin objetivo: ponlo para ver cuánto falta en cada revisión."),
        o ? h("span", { class: "tenue pequeno" }, `Puesto el ${fecha(o.momento.slice(0, 10))} · ${o.persona}`) : null),
      h("button", { type: "button", class: "secundario pequeno", onclick: () => dialogoObjetivo(c, r, recibe) }, o ? "Cambiar objetivo" : "Poner objetivo"));
    const disponibles = Object.keys(res);
    if (!res[elegida]) elegida = disponibles[0];
    const chips = h("div", { class: "chips", role: "group", "aria-label": "Qué medida ver en la gráfica" },
      disponibles.map((k) => h("button", { type: "button", class: `chip${k === elegida ? " activa" : ""}`, "aria-pressed": String(k === elegida), onclick: () => { elegida = k; pintaBloque(); } }, res[k].etiqueta)));
    const serie = r.mediciones.filter((m) => m[elegida] !== null).map((m) => ({ fecha: m.fecha, valor: m[elegida] })).reverse();
    const meta = o && o[elegida] !== undefined ? o[elegida] : null;
    const cols = r.medidas.filter((m) => r.mediciones.some((x) => x[m.clave] !== null && (m.clave !== "talla_cm" || x.talla_medida)));
    const tabla = h("div", { class: "tabla-desliza" }, h("table", { class: "tabla-tickets tabla-medidas" },
      h("thead", {}, h("tr", {}, h("th", {}, "Fecha"), cols.map((m) => h("th", { class: "num" }, `${m.etiqueta} (${m.unidad})`)), h("th", { class: "num" }, "IMC"), h("th", {}, "Quién"), h("th", { class: "no-imprimir" }, ""))),
      h("tbody", {}, r.mediciones.map((m) => h("tr", {},
        h("td", {}, fecha(m.fecha), m.corrige_id ? h("span", { class: "tenue pequeno" }, " (corregida)") : null, m.nota ? h("span", { class: "tenue pequeno nota-medida" }, m.nota) : null),
        cols.map((cm) => h("td", { class: "num" }, cm.clave === "talla_cm" && !m.talla_medida ? "" : num1(m[cm.clave]))),
        h("td", { class: "num" }, m.imc !== null ? num1(m.imc) : ""),
        h("td", { class: "tenue pequeno" }, m.persona),
        h("td", { class: "no-imprimir" }, h("button", { type: "button", class: "secundario pequeno", onclick: () => dialogoMedicion(c, r, m, recibe) }, "Corregir")))))));
    cuerpo.replaceChildren(...limpia([
      h("p", { class: "tenue pequeno" }, `Última medición: ${fecha(ult.fecha)} · ${ult.persona}`),
      cifras, objetivo,
      disponibles.length > 1 ? chips : null,
      graficaMedida(serie, res[elegida], meta),
      h("details", { class: "versiones" }, h("summary", {}, `Todas las mediciones (${r.mediciones.length})`), tabla),
      h("p", { class: "tenue pequeno" }, "Tramos del IMC de la OMS para adultos; en menores de 18 años se valora con tablas por edad. Es orientativo: la valoración es tuya.")]));
  };
  const recibe = (r) => { datos = r; pintaBloque(); };
  intenta(async () => recibe(await api("GET", `/api/clientes/${c.id}/mediciones`)))();
  return h("div", { class: "tarjeta bloque-mediciones" }, h("div", { class: "cabecera-bloque" }, h("h2", {}, "Mediciones"), nueva), cuerpo);
}

// Gráfica de una medida con el tiempo de verdad en el eje horizontal (las revisiones no son regulares) y la línea
// del objetivo si lo hay. El texto de arriba dice lo mismo que la línea, para no depender de verla.
function graficaMedida(serie, info, meta) {
  if (!serie.length || !info) return null;
  // Veterinaria: el peso de un gato o un conejo va con dos decimales y se habla de pesadas.
  const num1 = info.decimales === 2 ? num2 : globalThis.num1, cuantas = info.plural || "mediciones";
  const W = 1000, H = 220, iz = 52, de = 14, ar = 14, ab = 30;
  const t = (p) => new Date(p.fecha + "T12:00").getTime();
  const t0 = t(serie[0]), t1 = t(serie[serie.length - 1]);
  const x = (p) => serie.length === 1 || t1 === t0 ? (iz + W - de) / 2 : iz + ((t(p) - t0) * (W - iz - de)) / (t1 - t0);
  const valores = serie.map((p) => p.valor).concat(meta !== null && meta !== undefined ? [meta] : []);
  let lo = Math.min(...valores), hi = Math.max(...valores);
  const margen = Math.max((hi - lo) * 0.15, 1);
  lo = Math.floor(lo - margen); hi = Math.ceil(hi + margen);
  const y = (v) => ar + ((hi - v) * (H - ar - ab)) / (hi - lo);
  const primero = serie[0], ultimo = serie[serie.length - 1];
  const dif = Math.round((ultimo.valor - primero.valor) * 100) / 100;
  const resumen = serie.length === 1 ? `Una medida: ${num1(ultimo.valor)} ${info.unidad} (${fecha(ultimo.fecha)}).`
    : `De ${num1(primero.valor)} a ${num1(ultimo.valor)} ${info.unidad} en ${serie.length} ${cuantas}` + (dif ? ` (${dif > 0 ? "+" : "−"}${num1(Math.abs(dif))} ${info.unidad}).` : " (igual).")
      + (meta !== null && meta !== undefined ? ` Objetivo: ${num1(meta)} ${info.unidad}.` : "");
  const marcas = [lo, (lo + hi) / 2, hi].map((v) => [svg("line", { x1: iz, x2: W - de, y1: y(v), y2: y(v), class: "rejilla" }), svg("text", { x: iz - 8, y: y(v) + 4, class: "eje", "text-anchor": "end" }, num1(Math.round(v * 10) / 10))]);
  const linea = serie.map((p, i) => `${i ? "L" : "M"}${x(p).toFixed(1)},${y(p.valor).toFixed(1)}`).join(" ");
  const puntos = serie.map((p, i) => svg("circle", { cx: x(p), cy: y(p.valor), r: i === serie.length - 1 ? 5.5 : 4, class: "punto" }, svg("title", {}, `${fecha(p.fecha)}: ${num1(p.valor)} ${info.unidad}`)));
  const objetivo = meta !== null && meta !== undefined ? [svg("line", { x1: iz, x2: W - de, y1: y(meta), y2: y(meta), class: "objetivo" }), svg("text", { x: iz + 8, y: y(meta) + (y(meta) > H / 2 ? -6 : 16), class: "eje objetivo-texto", "text-anchor": "start" }, `Objetivo ${num1(meta)}`)] : null;
  const fechas = [svg("text", { x: x(primero), y: H - 8, class: "eje", "text-anchor": serie.length === 1 ? "middle" : "start" }, fecha(primero.fecha))];
  if (serie.length > 1) fechas.push(svg("text", { x: x(ultimo), y: H - 8, class: "eje", "text-anchor": "end" }, fecha(ultimo.fecha)));
  return h("figure", { class: "grafica-dolor grafica-medida" },
    h("figcaption", {}, h("span", { class: "cifra-dolor" }, num1(ultimo.valor), h("small", {}, ` ${info.unidad}`)), h("span", {}, h("strong", {}, info.titulo || `${info.etiqueta} en la última medición`), h("span", { class: "tenue pequeno" }, resumen))),
    svg("svg", { viewBox: `0 0 ${W} ${H}`, role: "img", "aria-label": `${info.etiqueta} por medición. ${resumen}` },
      marcas, objetivo, svg("path", { d: linea, class: "linea" }), puntos, fechas));
}

function dialogoMedicion(c, r, corrige, alGuardar) {
  const talla = r.mediciones.find((m) => m.talla_cm !== null);
  const pre = corrige || {};
  const campo = (m) => h("label", {}, `${m.etiqueta} (${m.unidad})`,
    h("input", { name: m.clave, inputmode: "decimal", autocomplete: "off", value: pre[m.clave] !== null && pre[m.clave] !== undefined && (m.clave !== "talla_cm" || pre.talla_medida) ? num1(pre[m.clave]).replace(/\./g, "") : "",
      placeholder: m.clave === "talla_cm" && talla ? `Última: ${num1(talla.talla_cm)}` : "" }));
  const grupo = (titulo, claves) => h("fieldset", { class: "grupo-medidas" }, h("legend", {}, titulo), h("div", { class: "rejilla-medidas" }, r.medidas.filter((m) => claves.includes(m.clave)).map(campo)));
  const fechaCampo = campoFecha("fecha", pre.fecha || hoyISO(), { etiqueta: "Fecha de la medición", hasta: hoyISO() });
  const form = h("form", { class: "form-medicion" },
    h("div", { class: "cabecera-dialogo" }, h("div", {}, h("span", { class: "tenue pequeno" }, corrige ? `Corregir la medición del ${fecha(corrige.fecha)}` : "Nueva medición"), h("h2", {}, `${c.nombre} ${c.apellidos || ""}`.trim()))),
    corrige ? h("p", { class: "tenue pequeno" }, "La medición anterior no se borra: queda guardada y la gráfica usa esta.") : null,
    grupo("Peso y talla", ["peso_kg", "talla_cm"]),
    grupo("Composición corporal", ["grasa_pct", "musculo_kg"]),
    grupo("Perímetros", ["cintura_cm", "cadera_cm", "brazo_cm", "muslo_cm"]),
    h("div", { class: "campo" }, h("span", { class: "etiqueta-campo" }, "Fecha"), fechaCampo),
    h("p", { class: "tenue pequeno" }, "Si pasas mediciones antiguas en papel, pon el día en que se tomaron."),
    h("label", {}, "Nota", h("input", { name: "nota", maxlength: 300, value: pre.nota || "", placeholder: "Por ejemplo: medido en ayunas" })),
    h("p", { class: "tenue pequeno" }, "Apunta solo lo que mides hoy: lo vacío no cuenta. Si no mides la talla, se usa la última."),
    h("div", { class: "acciones" }, h("button", { type: "button", class: "secundario", onclick: cierraDialogo }, "Cancelar"), h("button", { type: "submit" }, "Guardar medición")));
  form.addEventListener("submit", intenta(async (ev) => {
    ev.preventDefault();
    const datos = { fecha: valor(form, "fecha") || null, nota: valor(form, "nota") || null };
    for (const m of r.medidas) datos[m.clave] = leeNumero(valor(form, m.clave), m.etiqueta);
    if (corrige) datos.corrige_id = corrige.id;
    if (!r.medidas.some((m) => m.clave !== "talla_cm" && datos[m.clave] !== null)) throw new Error("Apunta al menos una medida: peso, grasa, músculo o algún perímetro.");
    const nuevo = await api("POST", `/api/clientes/${c.id}/mediciones`, datos);
    const m = nuevo.mediciones.find((x) => x.id === nuevo.id);
    cierraDialogo(); alGuardar(nuevo);
    avisa(m && m.imc !== null ? `Medición guardada. IMC ${num1(m.imc)}${m.tramo ? ` (${m.tramo.nombre.toLowerCase()})` : ""}.` : "Medición guardada.");
  }));
  abreDialogo(form);
  form.querySelector("input[name=peso_kg]").focus();
}

function dialogoObjetivo(c, r, alGuardar) {
  const o = r.objetivo || {};
  const campo = (clave, etq) => h("label", {}, etq, h("input", { name: clave, inputmode: "decimal", autocomplete: "off", value: o[clave] !== null && o[clave] !== undefined ? num1(o[clave]) : "" }));
  const form = h("form", { class: "form-objetivo" },
    h("div", { class: "cabecera-dialogo" }, h("div", {}, h("span", { class: "tenue pequeno" }, r.objetivo ? "Cambiar el objetivo" : "Objetivo"), h("h2", {}, `${c.nombre} ${c.apellidos || ""}`.trim()))),
    h("div", { class: "rejilla-medidas" }, campo("peso_kg", "Peso (kg)"), campo("grasa_pct", "Grasa (%)"), campo("cintura_cm", "Cintura (cm)")),
    h("div", { class: "campo" }, h("span", { class: "etiqueta-campo" }, "Para cuándo (opcional)"), campoFecha("para_fecha", o.para_fecha || "", { etiqueta: "Para cuándo", vacia: true, desde: hoyISO() })),
    h("label", {}, "Con tus palabras (opcional)", h("input", { name: "texto", maxlength: 300, value: o.texto || "", placeholder: "Por ejemplo: cenar antes de las 21:30 cinco días" })),
    r.objetivo ? h("p", { class: "tenue pequeno" }, "El objetivo anterior queda guardado.") : null,
    h("div", { class: "acciones" }, h("button", { type: "button", class: "secundario", onclick: cierraDialogo }, "Cancelar"), h("button", { type: "submit" }, "Guardar objetivo")));
  form.addEventListener("submit", intenta(async (ev) => {
    ev.preventDefault();
    const datos = { peso_kg: leeNumero(valor(form, "peso_kg"), "Peso"), grasa_pct: leeNumero(valor(form, "grasa_pct"), "Grasa"), cintura_cm: leeNumero(valor(form, "cintura_cm"), "Cintura"),
      para_fecha: valor(form, "para_fecha") || null, texto: valor(form, "texto") || null };
    const nuevo = await api("POST", `/api/clientes/${c.id}/objetivo`, datos);
    cierraDialogo(); alGuardar(nuevo); avisa("Objetivo guardado.");
  }));
  abreDialogo(form);
}

// Planes de dieta: el vigente arriba con el menú de hoy; la semana entera se ve, se imprime y se manda por WhatsApp.
function diaDeHoy(dias) { return dias[(new Date(hoyISO() + "T12:00").getDay() + 6) % 7]; }
function bloqueDietas(c) {
  const cuerpo = h("div", {}, h("p", { class: "cargando" }, "Cargando…"));
  const nuevo = h("button", { type: "button", class: "pequeno", hidden: true }, "Nuevo plan");
  const carga = intenta(async () => {
    const r = await api("GET", `/api/clientes/${c.id}/dietas`);
    const vigente = r.planes[0];
    nuevo.hidden = !vigente;
    nuevo.onclick = () => dialogoDieta(c, vigente, carga);
    const botones = (p) => h("div", { class: "acciones-fila" },
      h("button", { type: "button", class: "secundario", onclick: intenta(async () => verDieta(await api("GET", `/api/dietas/${p.id}/documento`))) }, "Ver la semana e imprimir"),
      p.telefono ? h("a", { class: "boton whatsapp", href: enlaceWhatsApp(p.telefono, p.whatsapp), target: "_blank", rel: "noopener" }, "Mandar por WhatsApp") : h("span", { class: "tenue pequeno" }, "Sin teléfono en la ficha"));
    if (!vigente) {
      cuerpo.replaceChildren(h("div", { class: "vacio-grande" }, h("strong", {}, "Sin plan de dieta"),
        h("span", {}, "Parte de una plantilla del centro o escribe el menú de la semana, adáptalo a este paciente e imprímelo o mándalo por WhatsApp."),
        h("button", { type: "button", onclick: () => dialogoDieta(c, null, carga) }, "Hacer el primer plan")));
      return;
    }
    const hoy = diaDeHoy(r.dias);
    const dia = vigente.menu[hoy] ? hoy : Object.keys(vigente.menu)[0];
    cuerpo.replaceChildren(...limpia([
      h("div", { class: "cabeza-plan" }, h("strong", {}, vigente.titulo), h("span", { class: "tenue pequeno" }, `Vigente desde el ${fecha(vigente.momento.slice(0, 10))} · ${vigente.persona}`)),
      h("div", { class: "menu-hoy" }, h("span", { class: "tenue pequeno" }, dia === hoy ? `Hoy, ${hoy.toLowerCase()}` : dia),
        h("dl", {}, r.comidas.filter((cm) => vigente.menu[dia][cm]).map((cm) => [h("dt", {}, cm), h("dd", {}, vigente.menu[dia][cm])]))),
      botones(vigente),
      r.planes.length > 1 ? h("details", { class: "versiones" }, h("summary", {}, `Planes anteriores (${r.planes.length - 1})`),
        h("ul", { class: "lista-versiones" }, r.planes.slice(1).map((p) => h("li", {}, h("strong", {}, p.titulo), h("span", { class: "tenue pequeno" }, ` · ${fecha(p.momento.slice(0, 10))} · ${p.persona}`), botones(p))))) : null]));
  });
  carga();
  return h("div", { class: "tarjeta bloque-dietas" }, h("div", { class: "cabecera-bloque" }, h("h2", {}, "Plan de dieta"), nuevo), cuerpo);
}

async function dialogoDieta(c, base, alGuardar) {
  const datosPl = await api("GET", "/api/dietas/plantillas?todas=true");
  let plantillas = datosPl.plantillas;
  const { dias, comidas } = datosPl;
  let menu = {};
  let diaActivo = dias[0];
  let origen = null; // plantilla de la que sale el plan
  const copia = (m) => JSON.parse(JSON.stringify(m || {}));
  const titulo = h("input", { name: "titulo", maxlength: 80, required: true, placeholder: "Por ejemplo: mediterránea, semana 1" });
  const indicaciones = h("textarea", { name: "indicaciones", rows: 3, maxlength: 1500, placeholder: "Agua, aceite, cómo cocinar, qué hacer si come fuera…" });
  const sel = h("select", { name: "plantilla" });
  const pintaSel = () => sel.replaceChildren(...limpia([
    base ? h("option", { value: "vigente" }, "Partir del plan vigente") : null,
    h("option", { value: "" }, "Empezar en blanco"),
    plantillas.filter((p) => p.activa).map((p) => h("option", { value: p.id }, p.titulo))]));
  const pestanas = h("div", { class: "chips dias-menu", role: "group", "aria-label": "Día del menú" });
  const editor = h("div", { class: "editor-dia" });
  const lleno = (d) => menu[d] && Object.values(menu[d]).some((v) => v && v.trim());
  const pintaEditor = () => {
    pestanas.replaceChildren(...dias.map((d) => h("button", { type: "button", class: `chip${d === diaActivo ? " activa" : ""}${lleno(d) ? " con-menu" : ""}`, "aria-pressed": String(d === diaActivo), onclick: () => { diaActivo = d; pintaEditor(); } }, d)));
    editor.replaceChildren(
      ...comidas.map((cm) => h("label", {}, cm, h("textarea", { rows: 2, maxlength: 200, oninput: (ev) => { (menu[diaActivo] ||= {})[cm] = ev.target.value; pestanas.querySelectorAll(".chip")[dias.indexOf(diaActivo)].classList.toggle("con-menu", lleno(diaActivo)); } }, (menu[diaActivo] || {})[cm] || ""))),
      h("div", { class: "acciones-fila" },
        h("button", { type: "button", class: "secundario pequeno", onclick: () => {
          const vacios = dias.filter((d) => !lleno(d));
          if (!lleno(diaActivo)) return avisa("Este día está vacío: escribe algo antes de copiarlo.", true);
          if (!vacios.length) return avisa("No hay días vacíos.", true);
          for (const d of vacios) menu[d] = copia(menu[diaActivo]);
          pintaEditor(); avisa(`Copiado a ${vacios.length === 1 ? vacios[0].toLowerCase() : `${vacios.length} días`}.`);
        } }, `Copiar el ${diaActivo.toLowerCase()} a los días vacíos`)));
  };
  const accionesPlantilla = h("div", { class: "acciones-fila plantilla-acciones" });
  const guardar = h("input", { type: "checkbox", name: "guardar" });
  const etiquetaGuardar = h("label", { class: "casilla" }, guardar, h("span", {}, "Guardarlo también como plantilla del centro"));
  const pintaAccionesPlantilla = () => {
    etiquetaGuardar.hidden = !!origen;
    accionesPlantilla.replaceChildren(...limpia([origen ? [
      h("button", { type: "button", class: "secundario pequeno", onclick: intenta(async () => {
        const r = await api("PATCH", `/api/dietas/plantillas/${origen.id}`, { titulo: titulo.value.trim(), indicaciones: indicaciones.value.trim(), menu });
        plantillas = r.plantillas; origen = plantillas.find((p) => p.id === origen.id); avisa("Plantilla del centro actualizada. Los planes ya entregados no cambian.");
      }) }, "Guardar los cambios en la plantilla"),
      // Confirmación dentro de la misma ventana (abrir otra cerraría el plan a medio escribir).
      h("button", { type: "button", class: "secundario pequeno", onclick: (ev) => ev.target.replaceWith(h("span", { class: "confirma-en-linea" },
        h("span", { class: "pequeno" }, `¿Retirar «${origen.titulo}»? No se borra: lo entregado sigue igual y la puedes volver a usar.`),
        h("button", { type: "button", class: "peligro pequeno", onclick: intenta(async () => {
          const r = await api("PATCH", `/api/dietas/plantillas/${origen.id}`, { activa: false });
          plantillas = r.plantillas; origen = null; pintaSel(); sel.value = ""; pintaAccionesPlantilla(); avisa("Plantilla retirada.");
        }) }, "Sí, retirarla"),
        h("button", { type: "button", class: "secundario pequeno", onclick: pintaAccionesPlantilla }, "No"))) }, "Retirar la plantilla")] : null,
      plantillas.some((p) => !p.activa) ? h("details", { class: "retiradas" }, h("summary", {}, `Plantillas retiradas (${plantillas.filter((p) => !p.activa).length})`),
        h("ul", {}, plantillas.filter((p) => !p.activa).map((p) => h("li", {}, p.titulo, " ", h("button", { type: "button", class: "secundario pequeno", onclick: intenta(async () => {
          plantillas = (await api("PATCH", `/api/dietas/plantillas/${p.id}`, { activa: true })).plantillas; pintaSel(); sel.value = String(p.id); sel.dispatchEvent(new Event("change")); avisa(`«${p.titulo}» vuelve a estar disponible.`);
        }) }, "Volver a usarla"))))) : null]));
  };
  sel.addEventListener("change", () => {
    if (sel.value === "vigente") { origen = null; menu = copia(base.menu); titulo.value = base.titulo; indicaciones.value = base.indicaciones || ""; }
    else if (sel.value) { origen = plantillas.find((p) => String(p.id) === sel.value); menu = copia(origen.menu); titulo.value = origen.titulo; indicaciones.value = origen.indicaciones || ""; }
    else { origen = null; menu = {}; titulo.value = ""; indicaciones.value = ""; }
    guardar.checked = false; diaActivo = dias[0]; pintaEditor(); pintaAccionesPlantilla();
  });
  pintaSel();
  if (base) sel.value = "vigente"; else if (plantillas.some((p) => p.activa)) sel.value = String(plantillas.find((p) => p.activa).id);
  sel.dispatchEvent(new Event("change"));
  const form = h("form", { class: "form-dieta" },
    h("div", { class: "fila" }, h("label", {}, "Partir de", sel), h("label", {}, "Título", titulo)),
    accionesPlantilla,
    h("h3", {}, "Menú de la semana"), pestanas, editor,
    h("label", {}, "Indicaciones generales", indicaciones),
    etiquetaGuardar,
    h("p", { class: "tenue pequeno" }, "Lo entregado no cambia aunque luego cambies la plantilla. Recepción no ve los planes."),
    h("div", { class: "acciones" }, h("button", { type: "button", class: "secundario", onclick: cierraDialogo }, "Cancelar"), h("button", { type: "submit" }, "Entregar y ver")));
  form.addEventListener("submit", intenta(async (ev) => {
    ev.preventDefault();
    if (!dias.some(lleno)) throw new Error("Escribe al menos una comida del menú.");
    let plantillaId = origen ? origen.id : null;
    if (!origen && guardar.checked) plantillaId = (await api("POST", "/api/dietas/plantillas", { titulo: titulo.value.trim(), indicaciones: indicaciones.value.trim() || null, menu })).id;
    const r = await api("POST", `/api/clientes/${c.id}/dietas`, { plantilla_id: plantillaId, titulo: titulo.value.trim(), indicaciones: indicaciones.value.trim() || null, menu });
    alGuardar(); avisa("Plan de dieta entregado.");
    verDieta(await api("GET", `/api/dietas/${r.id}/documento`));
  }));
  abreDialogo(h("div", { class: "cabecera-dialogo" }, h("div", {}, h("span", { class: "tenue pequeno" }, base ? "Plan nuevo (el vigente queda guardado)" : "Plan de dieta"), h("h2", {}, `${c.nombre} ${c.apellidos || ""}`.trim()))), form);
}

function verDieta(doc) {
  const centro = doc.centro;
  const dias = doc.dias.filter((d) => doc.menu[d]);
  const comidas = doc.comidas.filter((cm) => dias.some((d) => doc.menu[d][cm]));
  abreDialogo(h("article", { class: "documento-factura documento-dieta" },
    h("div", { class: "cabecera-doc" },
      h("div", { class: "emisor" }, h("strong", {}, centro.nombre), centro.direccion ? h("span", {}, centro.direccion) : null, centro.telefono ? h("span", {}, "Tel. " + centro.telefono) : null),
      h("div", { class: "titulo-factura" }, h("span", { class: "tenue" }, "Plan de alimentación"), h("strong", {}, doc.titulo), h("span", {}, "Fecha " + fecha(doc.momento.slice(0, 10))))),
    h("section", { class: "destinatario" }, h("span", { class: "tenue" }, "Para"), h("strong", {}, doc.cliente), h("span", {}, `Te lo ha preparado ${doc.persona}`)),
    h("div", { class: "tabla-desliza" }, h("table", { class: "menu-doc" },
      h("thead", {}, h("tr", {}, h("th", {}, ""), comidas.map((cm) => h("th", {}, cm)))),
      h("tbody", {}, dias.map((d) => h("tr", {}, h("th", { scope: "row" }, d), comidas.map((cm) => h("td", {}, doc.menu[d][cm] || "—"))))))),
    doc.indicaciones ? h("p", { class: "indicaciones-doc" }, doc.indicaciones) : null,
    h("p", { class: "nota-factura" }, "Es una guía: si un día no puedes seguirla, no pasa nada; lo vemos en la próxima revisión.")),
  h("div", { class: "acciones no-imprimir" },
    h("button", { type: "button", class: "secundario", onclick: () => window.print() }, "Imprimir o guardar como PDF"),
    doc.telefono ? h("a", { class: "boton secundario whatsapp", href: enlaceWhatsApp(doc.telefono, doc.whatsapp), target: "_blank", rel: "noopener" }, "Mandar por WhatsApp") : null,
    h("button", { type: "button", onclick: cierraDialogo }, "Cerrar")));
}

// ---------- videollamada (psicología, PS2): el enlace de la sala de cada profesional ----------
function bloqueVideollamada(c, alCambiar) {
  if (!c.online) return null;
  if (c.enlace_video) return h("div", { class: "videollamada" },
    h("span", { class: "icono-video", "aria-hidden": "true" }, "▶"),
    h("div", {}, h("strong", {}, `${palabraSesion()} por videollamada`), h("span", { class: "tenue pequeno enlace-video" }, c.enlace_video)),
    h("a", { class: "boton pequeno", href: c.enlace_video, target: "_blank", rel: "noopener noreferrer" }, "Entrar a la videollamada"));
  const mia = estado.yo.id === c.persona_id && estado.yo.rol === "profesional";
  return h("div", { class: "videollamada sin-enlace" },
    h("span", { class: "icono-video", "aria-hidden": "true" }, "▶"),
    h("div", {}, h("strong", {}, `${palabraSesion()} por videollamada sin enlace`), h("span", { class: "tenue pequeno" }, mia ? "Pon el enlace de tu sala y saldrá aquí y en el recordatorio." : `${c.persona} no ha puesto su enlace. Dirección lo pone en Gestión › Equipo.`)),
    mia ? h("button", { type: "button", class: "pequeno", onclick: () => dialogoMiVideollamada(alCambiar) }, "Poner mi enlace") : null);
}

async function dialogoMiVideollamada(alCambiar) {
  const actual = (await api("GET", "/api/yo/videollamada")).enlace;
  const form = h("form", {},
    h("h2", {}, "Mi sala de videollamada"),
    h("p", { class: "tenue" }, "El enlace fijo de tu sala en el servicio de videollamada que use el centro. Sale en las citas online, en su WhatsApp y en el recordatorio. El programa no se conecta a ese servicio."),
    h("label", {}, "Enlace", h("input", { name: "enlace", type: "url", maxlength: 300, value: actual || "", placeholder: "https://…" })),
    h("div", { class: "acciones" }, h("button", { type: "button", class: "secundario", onclick: cierraDialogo }, "Cancelar"), h("button", { type: "submit" }, "Guardar")));
  form.addEventListener("submit", intenta(async (ev) => {
    ev.preventDefault();
    await api("PUT", "/api/yo/videollamada", { enlace: valor(form, "enlace") || null });
    cierraDialogo(); avisa("Enlace de videollamada guardado."); if (alCambiar) alCambiar();
  }));
  abreDialogo(form);
}

// ---------- gestión del centro (B2): equipo, servicios, productos, horario, salas, consentimientos y avisos ----------
const NOMBRE_ROL = { admin: "Dirección", recepcion: "Recepción", profesional: "Profesional" };
// Cada sector llama a los roles a su manera (taller: jefe de taller, recepción y mecánico, T1); los permisos no cambian.
function horasTexto(decimas) { return `${String(decimas / 10).replace(".", ",")} h`; }
function nombreRol(r) { const roles = estado.cat && estado.cat.perfil.roles; return (roles && roles[r]) || NOMBRE_ROL[r] || r; }
const DIAS = ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado", "Domingo"];
const DIAS_CORTOS = ["L", "M", "X", "J", "V", "S", "D"];
function esDireccion() { return estado.yo && estado.yo.rol === "admin"; }
function porcentaje(bp) { return `${(bp / 100).toLocaleString("es-ES", { maximumFractionDigits: 2 })} %`; }
// «10», «12,5» o «7.5 %» como puntos básicos (1000 = 10 %); NaN si no vale.
function aBp(texto) {
  const t = String(texto).replace("%", "").replace(",", ".").trim();
  if (t === "") return 0;
  const n = Number(t);
  return Number.isFinite(n) && n >= 0 && n <= 100 ? Math.round(n * 100) : NaN;
}
function iniciales(n) { return n.split(/\s+/).filter(Boolean).slice(0, 2).map((x) => x[0]).join(""); }
function duracionTexto(m) { return m < 60 ? `${m} min` : `${Math.floor(m / 60)} h${m % 60 ? ` ${m % 60} min` : ""}`; }
// Teléfono español de 9 cifras como se lee en voz alta: «600 000 148»; cualquier otro, tal cual.
function tel(t) { const d = String(t).replace(/\s+/g, ""); return /^[6789]\d{8}$/.test(d) ? `${d.slice(0, 3)} ${d.slice(3, 6)} ${d.slice(6)}` : t; }
function plural(n, uno, varios) { return `${n} ${n === 1 ? uno : varios}`; }
function rangoFechas(desde, hasta) { return desde === hasta ? fecha(desde) : `del ${fecha(desde).slice(0, 5)} al ${fecha(hasta)}`; }

// «L–V 09:30–14:00 y 16:00–20:00 · S 09:30–14:00»
function resumenHorario(tramos) {
  if (!tramos.length) return "Cerrado";
  const porDia = DIAS.map((_, d) => tramos.filter((t) => t.dia_semana === d).map((t) => `${t.abre}–${t.cierra}`).join(" y "));
  const grupos = [];
  for (let d = 0; d < 7; d++) {
    if (!porDia[d]) continue;
    const g = grupos[grupos.length - 1];
    if (g && g.texto === porDia[d] && g.hasta === d - 1) g.hasta = d; else grupos.push({ desde: d, hasta: d, texto: porDia[d] });
  }
  return grupos.map((g) => `${g.desde === g.hasta ? DIAS_CORTOS[g.desde] : `${DIAS_CORTOS[g.desde]}–${DIAS_CORTOS[g.hasta]}`} ${g.texto}`).join(" · ");
}

// Interruptor accesible: un checkbox con aspecto de interruptor.
function interruptor(etiqueta, marcado, alCambiar, attrs = {}) {
  const caja = h("input", { type: "checkbox", role: "switch", checked: marcado, ...attrs });
  if (alCambiar) caja.addEventListener("change", alCambiar);
  return h("label", { class: "interruptor" }, caja, h("span", { class: "pista", "aria-hidden": "true" }), h("span", { class: "texto-interruptor" }, etiqueta));
}

// Hora en un desplegable de 15 en 15 minutos (06:00 a 23:45), siempre en 24 horas, sea cual sea el idioma del navegador.
function selectorHora(valorInicial, etiqueta) {
  const horas = [];
  for (let m = 6 * 60; m < 24 * 60; m += 15) horas.push(hhmm(m));
  if (valorInicial && !horas.includes(valorInicial)) { horas.push(valorInicial); horas.sort(); }
  return h("select", { class: "hora", "aria-label": etiqueta }, horas.map((x) => h("option", { value: x, selected: x === valorInicial }, x)));
}

// Fecha con desplegables de día, mes y año, siempre en español y sea cual sea el idioma del ordenador (idea 1 del
// informe del 04/12: el selector del sistema salía como «12/04/2026» o en inglés). Lleva un campo oculto `nombre`
// con la fecha AAAA-MM-DD para los formularios; `alCambiar` recibe la fecha nueva. Con `vacia`, se puede dejar sin
// fecha. `desde` y `hasta` acotan los años (por defecto, de tres años atrás a tres adelante).
const MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"];
function campoFecha(nombre, inicial, { etiqueta = "Fecha", vacia = false, desde = null, hasta = null, alCambiar = null, clase = "" } = {}) {
  const anioHoy = Number(hoyISO().slice(0, 4));
  const a1 = desde ? Number(String(desde).slice(0, 4)) : anioHoy - 3;
  const a2 = hasta ? Number(String(hasta).slice(0, 4)) : anioHoy + 3;
  const oculto = h("input", { type: "hidden", name: nombre, value: inicial || "" });
  const op = (v, t) => h("option", { value: v }, t);
  const dias = h("select", { class: "f-dia", "aria-label": `${etiqueta}: día` }, vacia ? op("", "Día") : null, Array.from({ length: 31 }, (_, i) => op(String(i + 1), String(i + 1))));
  const nombresMes = clase.includes("compacta") ? MESES.map((m) => (m.length > 4 ? m.slice(0, m === "septiembre" ? 4 : 3) : m)) : MESES;
  const meses = h("select", { class: "f-mes", "aria-label": `${etiqueta}: mes` }, vacia ? op("", "Mes") : null, nombresMes.map((m, i) => op(String(i + 1), m)));
  const anios = [];
  for (let a = a1; a <= a2; a++) anios.push(op(String(a), String(a)));
  const anio = h("select", { class: "f-anio", "aria-label": `${etiqueta}: año` }, vacia ? op("", "Año") : null, desde && a2 - a1 > 20 ? anios.reverse() : anios);
  const poner = (iso) => {
    const [a, m, d] = (iso || "").slice(0, 10).split("-");
    if (a && ![...anio.options].some((o) => o.value === String(Number(a)))) anio.append(op(String(Number(a)), String(Number(a))));
    anio.value = a ? String(Number(a)) : ""; meses.value = m ? String(Number(m)) : ""; dias.value = d ? String(Number(d)) : "";
    if (!vacia && !a) poner(hoyISO());
    oculto.value = leer();
  };
  const leer = () => {
    if (!dias.value || !meses.value || !anio.value) return "";
    const ultimo = new Date(Number(anio.value), Number(meses.value), 0).getDate();
    if (Number(dias.value) > ultimo) dias.value = String(ultimo); // 31 de febrero → 28 o 29
    return `${anio.value}-${meses.value.padStart(2, "0")}-${dias.value.padStart(2, "0")}`;
  };
  const cambio = () => { oculto.value = leer(); if (alCambiar && (oculto.value || vacia)) alCambiar(oculto.value); };
  for (const x of [dias, meses, anio]) x.addEventListener("change", cambio);
  poner(inicial);
  const caja = h("span", { class: `campo-fecha ${clase}`.trim(), role: "group", "aria-label": etiqueta }, dias, meses, anio, oculto);
  caja.poner = poner; caja.valor = () => oculto.value;
  return caja;
}

// Día y hora: la fecha con desplegables y la hora en 24 horas, de 5 en 5 minutos. El campo oculto `nombre` lleva
// «AAAA-MM-DDTHH:MM».
function campoFechaHora(nombre, inicial, { etiqueta = "Día y hora" } = {}) {
  const oculto = h("input", { type: "hidden", name: nombre, value: "" });
  const op = (v) => h("option", { value: v }, v);
  const horas = h("select", { class: "f-hora", "aria-label": `${etiqueta}: hora` }, Array.from({ length: 18 }, (_, i) => op(String(i + 6).padStart(2, "0"))));
  const minutos = h("select", { class: "f-min", "aria-label": `${etiqueta}: minutos` }, Array.from({ length: 12 }, (_, i) => op(String(i * 5).padStart(2, "0"))));
  const junta = () => { oculto.value = dia.valor() ? `${dia.valor()}T${horas.value}:${minutos.value}` : ""; };
  const dia = campoFecha(null, (inicial || "").slice(0, 10), { etiqueta, alCambiar: junta });
  const poner = (iso) => {
    dia.poner(iso.slice(0, 10));
    const hh = iso.slice(11, 13) || "10"; const mm = iso.slice(14, 16) || "00";
    if (![...horas.options].some((o) => o.value === hh)) horas.append(op(hh));
    if (![...minutos.options].some((o) => o.value === mm)) minutos.append(op(mm));
    horas.value = hh; minutos.value = mm; junta();
  };
  horas.addEventListener("change", junta); minutos.addEventListener("change", junta);
  poner(inicial || `${hoyISO()}T10:00`);
  const caja = h("span", { class: "campo-fecha-hora", role: "group", "aria-label": etiqueta }, dia, h("span", { class: "campo-hora" }, horas, h("span", { "aria-hidden": "true" }, ":"), minutos), oculto);
  caja.poner = poner; caja.valor = () => oculto.value;
  return caja;
}

// Editor de una semana de horario: cada día abierto o cerrado, con mañana y, si se quiere, tarde.
function editorHorario(tramos, { textoCerrado = "Cerrado" } = {}) {
  const dias = DIAS.map((nombre, d) => {
    const del = tramos.filter((t) => t.dia_semana === d).sort((a, b) => a.abre.localeCompare(b.abre));
    const campo = (i, k, def, que) => selectorHora(del[i] ? del[i][k] : def, `${nombre}, ${que}`);
    const a1 = campo(0, "abre", "09:30", "abre"); const c1 = campo(0, "cierra", "14:00", "cierra");
    const a2 = campo(1, "abre", "16:00", "abre por la tarde"); const c2 = campo(1, "cierra", "20:00", "cierra por la tarde");
    const caja = h("input", { type: "checkbox", role: "switch", checked: del.length > 0, "aria-label": `${nombre}: abierto` });
    const tarde = h("span", { class: "tramo" }, a2, h("span", { class: "tenue" }, "a"), c2,
      h("button", { type: "button", class: "icono", "aria-label": `Quitar la tarde del ${nombre.toLowerCase()}`, title: "Quitar la tarde", onclick: () => { tarde.hidden = true; mas.hidden = false; } }, "×"));
    const mas = h("button", { type: "button", class: "enlace pequeno", onclick: () => { tarde.hidden = false; mas.hidden = true; a2.focus(); } }, "+ Tarde");
    tarde.hidden = del.length < 2; mas.hidden = del.length >= 2;
    const horas = h("div", { class: "tramos" }, h("span", { class: "tramo" }, a1, h("span", { class: "tenue" }, "a"), c1), tarde, mas);
    const cerrado = h("span", { class: "tenue cerrado-dia" }, textoCerrado);
    const fila = h("div", { class: "dia-horario" },
      h("label", { class: "interruptor" }, caja, h("span", { class: "pista", "aria-hidden": "true" }), h("strong", { class: "texto-interruptor" }, nombre)), horas, cerrado);
    const repinta = () => { horas.hidden = !caja.checked; cerrado.hidden = caja.checked; fila.classList.toggle("cerrada", !caja.checked); };
    caja.addEventListener("change", repinta);
    repinta();
    return {
      fila, nombre,
      leer() {
        if (!caja.checked) return [];
        const lista = [[a1, c1, "por la mañana"]];
        if (!tarde.hidden) lista.push([a2, c2, "por la tarde"]);
        return lista.map(([x, y, cuando]) => {
          if (!x.value || !y.value) throw new Error(`Falta una hora del ${nombre.toLowerCase()}.`);
          if (x.value >= y.value) throw new Error(`El ${nombre.toLowerCase()} ${cuando} abre a las ${x.value} y cierra a las ${y.value}: tiene que cerrar después.`);
          return { dia_semana: d, abre: x.value, cierra: y.value };
        });
      },
      copiaDe(o) {
        caja.checked = o.caja.checked; a1.value = o.a1.value; c1.value = o.c1.value; a2.value = o.a2.value; c2.value = o.c2.value;
        tarde.hidden = o.tarde.hidden; mas.hidden = o.mas.hidden; repinta();
      },
      caja, a1, c1, a2, c2, tarde, mas,
    };
  });
  const copiar = h("button", { type: "button", class: "secundario pequeno", onclick: () => { for (let d = 1; d < 5; d++) dias[d].copiaDe(dias[0]); avisa("Copiado el lunes de martes a viernes."); } }, "Copiar el lunes de martes a viernes");
  return {
    nodo: h("div", { class: "editor-horario" }, dias.map((d) => d.fila), h("div", { class: "pie-editor" }, copiar)),
    leer: () => dias.flatMap((d) => d.leer()),
  };
}

// Aviso de citas que quedan fuera tras cambiar un horario o cerrar unos días.
// Días que se acaban de cerrar en un gimnasio: las clases con gente, si cierra el centro, o todas las suyas, si quien
// falta es un monitor (`clases.en_dias`), y las citas que hubiera. No se anula nada solo.
function avisaCierreConClases(clases, citas, monitor) {
  const efectos = (lista, texto) => [h("ul", { class: "efectos" }, lista.slice(0, 12).map((x) => h("li", {}, texto(x)))),
    lista.length > 12 ? h("p", { class: "tenue pequeno" }, `Y ${lista.length - 12} más.`) : null];
  abreDialogo(h("h2", {}, monitor ? `${nombreCorto(monitor)} tenía clases esos días` : "Esos días ya había clases con gente"),
    h("p", { class: "tenue" }, monitor ? "No se ha anulado nada. Si las da otra persona, avísala; si no, anúlalas en «Clases» y avisa a los socios." : "Ya no se pueden reservar, pero no se ha anulado nada: anúlalas en «Clases» y avisa a los socios con el mensaje ya escrito."),
    efectos(clases, (c) => `${fechaCorta(c.inicio)} · ${c.tipo} · ${plural(c.reservas, "socio apuntado", "socios apuntados")}`),
    citas.length ? [h("p", { class: "tenue" }, `Y ${plural(citas.length, "cita pendiente", "citas pendientes")}, para mover en la agenda:`),
      efectos(citas, (c) => `${fechaCorta(c.inicio)} · ${c.cliente}${c.persona ? ` (${c.persona})` : ""}`)] : null,
    h("div", { class: "acciones" },
      h("button", { type: "button", class: "secundario", onclick: cierraDialogo }, "Entendido"),
      h("button", { type: "button", onclick: () => { cierraDialogo(); estado.semanaClases = clases[0].inicio.slice(0, 10); muestra("clases"); } }, "Ir a las clases")));
}

function avisaCitasFuera(lista, texto) {
  if (!lista.length) return;
  abreDialogo(h("h2", {}, texto),
    h("p", { class: "tenue" }, `${plural(lista.length, "cita pendiente queda", "citas pendientes quedan")} fuera. No se ha anulado nada: muévelas o avisa a los clientes.`),
    h("ul", { class: "efectos" }, lista.slice(0, 12).map((c) => h("li", {}, `${fechaCorta(c.inicio)} · ${c.cliente}${c.persona ? ` (${c.persona})` : ""}`))),
    lista.length > 12 ? h("p", { class: "tenue pequeno" }, `Y ${lista.length - 12} más.`) : null,
    h("div", { class: "acciones" },
      h("button", { type: "button", class: "secundario", onclick: cierraDialogo }, "Entendido"),
      h("button", { type: "button", onclick: () => { cierraDialogo(); estado.dia = lista[0].inicio.slice(0, 10); estado.vistaAgenda = "dia"; muestra("agenda"); } }, "Ir a la agenda")));
}

async function pintaGestion() {
  const dir = esDireccion();
  const sala = estado.cat.perfil.sala;
  const pestanas = [];
  const hosteleria = sinCitas();  // también, facturas de proveedores suelto
  if (dir && hosteleria) pestanas.push(["equipo", "Equipo"]);
  else if (dir) pestanas.push(["equipo", "Equipo"], ["servicios", tieneModulo("coches") || tieneModulo("obras") || tieneModulo("presupuestos") ? "Visitas" : "Servicios"]);  // reformas: R11 (F7)
  if (tieneModulo("stock") && (dir || esGestion())) pestanas.push(["productos", dir ? "Productos y stock" : "Stock"]);
  if (dir && !hosteleria) pestanas.push(["horario", "Horario y festivos"], ["salas", mayus(sala.plural) + (tieneModulo("quirofano") ? " y quirófano" : "")]);
  if (dir && tieneModulo("consentimientos")) pestanas.push(["consentimientos", "Consentimientos"]);
  if (dir && tieneModulo("cartilla")) pestanas.push(["cartilla", "Vacunas y desparasitaciones"]);
  if (dir && tieneModulo("ordenes")) pestanas.push(["inspeccion", "Inspección"], ["ajustes-taller", "Garantía y estancia"]);
  if (tieneModulo("ordenes") && esGestion()) pestanas.push(["siniestros", "Siniestros"]);
  if (tieneModulo("avisos") && esGestion()) pestanas.push(["avisos", "Avisos"]);
  if (tieneModulo("comisiones")) pestanas.push(["comisiones", dir ? "Comisiones" : "Mis comisiones"]);
  if (tieneModulo("ejercicios") && esClinico()) pestanas.push(["ejercicios", "Ejercicios"]);
  if (esGestion()) pestanas.push(["tablets", "Tablets y móviles"]);
  if (dir) pestanas.push(["importar", hosteleria ? "Exportar" : "Importar y exportar"], ["copias", "Copias de seguridad"]);
  if (!pestanas.some((p) => p[0] === estado.pestanaGestion)) estado.pestanaGestion = pestanas.length ? pestanas[0][0] : null;
  const cabecera = h("div", { class: "cabecera-vista" }, h("div", {}, h("h1", {}, "Gestión"),
    h("p", { class: "tenue" }, dir ? soloFacturas() ? "Equipo, tablets y copias. El nombre y el NIF del negocio están en Facturas." : hosteleria ? "Equipo, tablets y copias. Los platos están en Carta y el plan, en Cocina." : tieneModulo("presupuestos") ? "Equipo, tipos de visita, horario y copias. Las tarifas y tus datos están en Presupuestos." : `Equipo, ${tieneModulo("coches") || tieneModulo("obras") ? "visitas" : "servicios"} y precios, horario, salas y textos ${delCentro()}. Solo lo ve dirección.` : "La configuración del centro la lleva dirección. Aquí tienes lo tuyo.")));
  if (!pestanas.length) return pinta(cabecera, h("div", { class: "tarjeta vacio-grande" }, h("strong", {}, "Nada que gestionar"), h("span", {}, "La configuración del centro es solo para dirección.")));
  const barra = h("div", { class: "pestanas", role: "tablist" }, pestanas.map(([clave, titulo]) =>
    h("button", { type: "button", role: "tab", class: estado.pestanaGestion === clave ? "activa" : null, "aria-selected": String(estado.pestanaGestion === clave), onclick: () => { estado.pestanaGestion = clave; pintaGestion(); } }, titulo)));
  const recarga = async () => { await cargaCatalogo(); if (estado.vista === "gestion") await pintaGestion(); };
  const g = dir ? await api("GET", "/api/gestion") : null;
  const vistas = {
    equipo: () => vistaEquipo(g, recarga), servicios: () => vistaServicios(g, recarga), productos: () => vistaProductos(g, recarga),
    horario: () => vistaHorario(g, recarga), salas: () => vistaSalas(g, recarga), consentimientos: () => vistaPlantillas(recarga),
    avisos: () => vistaAvisos(recarga), comisiones: () => bloqueComisiones(), copias: () => vistaCopias(),
    importar: () => vistaImportar(), tablets: () => vistaTablets(), ejercicios: () => vistaEjercicios(),
    cartilla: () => vistaPautas(), inspeccion: () => vistaInspeccion(), "ajustes-taller": () => vistaAjustesTaller(),
    siniestros: () => vistaSiniestros(() => pintaGestion()),
  };
  pinta(cabecera, barra, await vistas[estado.pestanaGestion]());
  // En la tablet la barra se desliza: que la pestaña abierta se vea siempre.
  const activa = barra.querySelector(".activa");
  if (activa && barra.scrollWidth > barra.clientWidth) barra.scrollLeft = activa.offsetLeft - barra.offsetLeft - 16;
}

function filaClicable(attrs, abrir, ...celdas) {
  return h("tr", { ...attrs, tabindex: "0", onclick: abrir, onkeydown: (ev) => { if (ev.key === "Enter") abrir(); } }, ...celdas);
}

// --- Equipo ---
function vistaEquipo(g, recarga) {
  const activas = g.equipo.filter((p) => p.activa).length;
  const conCom = tieneModulo("comisiones"); // fisio, dental, psicología o nutrición no pagan comisiones: ni columnas
  const sinAgenda = sinCitas(); // hostelería: aquí no se dan citas
  const tabla = h("table", { class: "tabla-tickets tabla-gestion" },
    h("thead", {}, h("tr", {}, h("th", {}, "Persona"), h("th", {}, "Rol"), sinAgenda ? null : h("th", {}, "Agenda"), conCom ? [h("th", { class: "num" }, "Comisión servicios"), h("th", { class: "num" }, "Comisión producto")] : null, h("th", {}, sinAgenda ? "" : "Próximas"))),
    h("tbody", {}, g.equipo.map((p) => filaClicable({ class: p.activa ? null : "de-baja" }, () => dialogoPersona(p, g, recarga),
      h("td", {}, h("div", { class: "persona-celda" }, h("span", { class: "avatar mini", style: colorPersona(p.id) }, iniciales(p.nombre)),
        h("div", {}, h("strong", {}, p.nombre), p.id === estado.yo.id ? h("span", { class: "tenue pequeno" }, "Tú") : null))),
      h("td", {}, h("span", { class: `pastilla ${p.rol === "admin" ? "conf" : "gris"}` }, nombreRol(p.rol))),
      sinAgenda ? null : h("td", { class: "tenue" }, p.tiene_agenda ? (p.horario.length ? resumenHorario(p.horario) : `Horario ${delCentro()}`) : "Sin agenda"),
      conCom ? [h("td", { class: "num" }, porcentaje(p.comision_servicios_bp)), h("td", { class: "num" }, porcentaje(p.comision_productos_bp))] : null,
      h("td", {}, p.activa ? (p.citas_pendientes ? h("span", { class: "tenue pequeno sin-corte", title: "Citas pendientes de hoy en adelante" }, plural(p.citas_pendientes, "cita", "citas")) : null)
        : h("span", { class: "pastilla mal" }, "De baja"))))));
  return h("section", { class: "tarjeta" },
    h("div", { class: "titulo-bloque" }, h("div", {}, h("h2", {}, "Equipo"), h("p", { class: "tenue pequeno" }, `${plural(activas, "persona activa", "personas activas")}. Cada una entra con su PIN.`)),
      h("button", { type: "button", onclick: () => dialogoPersona(null, g, recarga) }, "Añadir persona")),
    h("div", { class: "tabla-desliza" }, tabla));
}

function camposPersona(p) {
  const conCom = tieneModulo("comisiones");
  const comS = p ? String(p.comision_servicios_bp / 100).replace(".", ",") : "0";
  const comP = p ? String(p.comision_productos_bp / 100).replace(".", ",") : "0";
  return [
    h("label", {}, "Nombre", h("input", { name: "nombre", required: true, maxlength: 120, value: p ? p.nombre : "", autocomplete: "off" })),
    h("div", { class: "fila" },
      h("label", {}, "Rol", h("select", { name: "rol" }, ["profesional", "recepcion", "admin"].map((r) => h("option", { value: r, selected: p ? p.rol === r : r === "profesional" }, nombreRol(r))))),
      p ? null : h("label", {}, "PIN (4 a 8 cifras)", h("input", { name: "pin", inputmode: "numeric", pattern: "[0-9]{4,8}", required: true, autocomplete: "off", maxlength: 8 }))),
    // Sin el módulo de comisiones no se enseñan, pero se conservan los porcentajes que ya tuviera.
    conCom ? h("div", { class: "fila" },
      h("label", {}, "Comisión en servicios (%)", h("input", { name: "com_s", inputmode: "decimal", value: comS })),
      h("label", {}, "Comisión en producto (%)", h("input", { name: "com_p", inputmode: "decimal", value: comP })))
      : [h("input", { type: "hidden", name: "com_s", value: comS }), h("input", { type: "hidden", name: "com_p", value: comP })],
    sinCitas() ? h("input", { type: "checkbox", hidden: true, name: "agenda" }) : interruptor("Tiene agenda (se le pueden dar citas)", p ? p.tiene_agenda : true, null, { name: "agenda" }),
    h("p", { class: "tenue pequeno" }, soloFacturas() ? "Dirección y Administración llevan las facturas y los pagos; el equipo y las copias, solo Dirección. Quien entre como Equipo no ve ninguna factura." : `Dirección lo ve todo y gestiona el centro; recepción da citas, cobra y cierra la caja; cada profesional ve la agenda${conCom ? ", las fichas y sus comisiones" : " y las fichas"}.`),
  ];
}

function leePersona(form) {
  const s = aBp(valor(form, "com_s")); const pr = aBp(valor(form, "com_p"));
  if (Number.isNaN(s) || Number.isNaN(pr)) throw new Error("Las comisiones van del 0 al 100 %, por ejemplo 10 o 12,5.");
  if (!valor(form, "nombre")) throw new Error("Escribe el nombre.");
  return { nombre: valor(form, "nombre"), rol: valor(form, "rol"), tiene_agenda: form.elements.agenda.checked, comision_servicios_bp: s, comision_productos_bp: pr };
}

function dialogoPersona(p, g, recarga) {
  const form = h("form", {}, camposPersona(p));
  const guardar = h("button", { type: "submit" }, p ? "Guardar cambios" : "Dar de alta");
  form.append(h("div", { class: "acciones" }, h("button", { type: "button", class: "secundario", onclick: cierraDialogo }, "Cancelar"), guardar));
  form.addEventListener("submit", intenta(async (ev) => {
    ev.preventDefault();
    const datos = leePersona(form);
    if (p) {
      await api("PATCH", `/api/gestion/personas/${p.id}`, datos);
      avisa(`${datos.nombre}: cambios guardados.`);
    } else {
      if (!/^[0-9]{4,8}$/.test(valor(form, "pin"))) throw new Error("El PIN tiene de 4 a 8 cifras.");
      await api("POST", "/api/gestion/personas", { ...datos, pin: valor(form, "pin") });
      avisa(`${datos.nombre} ya puede entrar con su PIN.`);
    }
    cierraDialogo(); await recarga();
  }));
  if (!p) return abreDialogo(h("div", { class: "dialogo-ancho" }, h("h2", {}, "Añadir persona al equipo"), form));

  // PIN, horario propio y baja
  const pin = h("input", { inputmode: "numeric", pattern: "[0-9]{4,8}", maxlength: 8, autocomplete: "off", "aria-label": "PIN nuevo", placeholder: "4 a 8 cifras" });
  const bloquePin = h("div", { class: "seccion-dialogo" }, h("h3", {}, "PIN"),
    h("p", { class: "tenue pequeno" }, p.id === estado.yo.id ? "Tu PIN para entrar." : `Si ${nombreCorto(p.nombre)} lo olvida, ponle uno nuevo. Tendrá que volver a entrar.`),
    h("div", { class: "fila" }, pin, h("button", { type: "button", class: "secundario", onclick: intenta(async () => {
      if (!/^[0-9]{4,8}$/.test(pin.value)) throw new Error("El PIN tiene de 4 a 8 cifras.");
      await api("POST", `/api/gestion/personas/${p.id}/pin`, { pin: pin.value });
      pin.value = ""; avisa("PIN cambiado.");
    }) }, "Cambiar PIN")));
  let bloqueVideo = null;
  if (g.modulos.includes("videollamada") && p.tiene_agenda && p.activa) {
    const enlace = h("input", { type: "url", maxlength: 300, value: p.enlace_video || "", placeholder: "https://…", "aria-label": "Enlace de su sala de videollamada" });
    bloqueVideo = h("div", { class: "seccion-dialogo" }, h("h3", {}, "Videollamada"),
      h("p", { class: "tenue pequeno" }, "El enlace fijo de su sala en el servicio de videollamada del centro. Sale en sus citas online, en su WhatsApp y en el recordatorio. Vacío, lo quita."),
      h("div", { class: "fila" }, enlace, h("button", { type: "button", class: "secundario", onclick: intenta(async () => {
        await api("PUT", `/api/gestion/personas/${p.id}/videollamada`, { enlace: enlace.value.trim() || null });
        avisa(enlace.value.trim() ? "Enlace de videollamada guardado." : "Enlace quitado."); cierraDialogo(); await recarga();
      }) }, "Guardar enlace")));
  }
  let bloqueHorario = null;
  if (p.tiene_agenda && p.activa) {
    const propio = p.horario.length > 0;
    const editor = editorHorario(propio ? p.horario : g.horario, { textoCerrado: "No trabaja" });
    editor.nodo.hidden = !propio;
    const sw = interruptor("Tiene horario propio (si no, trabaja el del centro)", propio, (ev) => { editor.nodo.hidden = !ev.target.checked; });
    bloqueHorario = h("div", { class: "seccion-dialogo" }, h("h3", {}, "Horario"),
      h("p", { class: "tenue pequeno" }, `Centro: ${resumenHorario(g.horario)}. Las vacaciones y días libres van en «Horario y festivos».`),
      sw, editor.nodo,
      h("div", { class: "acciones" }, h("button", { type: "button", class: "secundario", onclick: intenta(async () => {
        const tramos = sw.querySelector("input").checked ? editor.leer() : [];
        if (sw.querySelector("input").checked && !tramos.length) throw new Error("Marca al menos un día o quita el horario propio.");
        const r = await api("PUT", `/api/gestion/personas/${p.id}/horario`, { tramos });
        avisa(tramos.length ? "Horario guardado." : `${nombreCorto(p.nombre)} trabaja el horario del centro.`);
        cierraDialogo(); await recarga();
        avisaCitasFuera(r.citas_fuera, `Con el horario nuevo de ${nombreCorto(p.nombre)}…`);
      }) }, "Guardar horario")));
  }
  const baja = p.id === estado.yo.id ? null : h("div", { class: "seccion-dialogo" }, h("h3", {}, p.activa ? "Dar de baja" : "De baja"),
    h("p", { class: "tenue pequeno" }, p.activa ? "No se borra nada: lo cobrado, las fichas y el historial se quedan. Deja de poder entrar y de salir en la agenda." : "Vuelve a poder entrar con su PIN."),
    h("button", { type: "button", class: p.activa ? "peligro" : "secundario", onclick: intenta(async () => {
      if (p.activa) {
        if (p.citas_pendientes) throw new Error(`${p.nombre} tiene ${plural(p.citas_pendientes, "cita pendiente", "citas pendientes")}: muévelas o anúlalas antes.`);
        const ok = await confirma(`¿Dar de baja a ${p.nombre}?`, ["Ya no podrá entrar ni tendrá agenda.", "Su historial, sus cobros y sus comisiones se quedan.", "Puedes volver a darle de alta cuando quieras."], "Dar de baja", true);
        if (!ok) return;
      }
      await api("PATCH", `/api/gestion/personas/${p.id}`, { activa: !p.activa });
      avisa(p.activa ? `${p.nombre} está de baja.` : `${p.nombre} vuelve a estar de alta.`);
      cierraDialogo(); await recarga();
    }) }, p.activa ? "Dar de baja" : "Volver a dar de alta"));
  abreDialogo(h("div", { class: "dialogo-ancho" },
    h("div", { class: "cabecera-dialogo" }, h("div", { class: "persona-celda" }, h("span", { class: "avatar mini", style: colorPersona(p.id) }, iniciales(p.nombre)), h("h2", {}, p.nombre)),
      p.activa ? null : h("span", { class: "pastilla mal" }, "De baja")),
    form, bloquePin, bloqueVideo, bloqueHorario, baja));
}

// --- Servicios ---
function vistaServicios(g, recarga) {
  const ejemplo = g.servicios.some((s) => s.precio_ejemplo && s.activo);
  const tabla = g.servicios.length ? h("table", { class: "tabla-tickets tabla-gestion" },
    h("thead", {}, h("tr", {}, h("th", {}, "Servicio"), h("th", { class: "num" }, "Duración"), g.modulos.includes("ordenes") ? h("th", { class: "num" }, "Mano de obra") : null, h("th", { class: "num" }, "Precio"), h("th", {}, "IVA"), h("th", {}, mayus(g.sala.singular)), tieneModulo("consentimientos") ? h("th", {}, "Consentimiento") : null, h("th", {}, ""))),
    h("tbody", {}, g.servicios.map((s) => filaClicable({ class: s.activo ? null : "de-baja" }, () => dialogoServicio(s, g, recarga),
      h("td", {}, h("strong", {}, s.nombre)),
      h("td", { class: "num" }, duracionTexto(s.duracion_min)),
      g.modulos.includes("ordenes") ? h("td", { class: "num" }, s.mano_obra_decimas ? horasTexto(s.mano_obra_decimas) : "—") : null,
      h("td", { class: "num importe" }, euros(s.precio_cent)),
      h("td", {}, h("span", { class: `pastilla ${s.exento_iva ? "conf" : "gris"}` }, s.exento_iva ? "Exento" : "Con IVA")),
      h("td", { class: "tenue" }, s.online ? "Videollamada" : s.quirofano ? "Quirófano" : s.necesita_sala ? "Sí" : "No"),
      tieneModulo("consentimientos") ? h("td", { class: "tenue" }, s.consentimiento || "—") : null,
      h("td", {}, !s.activo ? h("span", { class: "pastilla mal" }, "De baja") : s.precio_ejemplo && !tieneModulo("presupuestos") ? h("span", { class: "pastilla aviso" }, "Precio de ejemplo") : null)))))
    : h("div", { class: "vacio-grande" }, h("strong", {}, "Todavía no hay servicios"), h("span", {}, "Crea el primero para poder dar citas y cobrar."));
  return h("section", { class: "tarjeta" },
    h("div", { class: "titulo-bloque" }, h("div", {}, h("h2", {}, tieneModulo("presupuestos") ? "Tipos de visita" : "Servicios y precios"), h("p", { class: "tenue pequeno" }, tieneModulo("presupuestos") ? "Lo que se puede poner en la agenda y cuánto dura. Los precios van en tus tarifas y en cada presupuesto." : "La duración ocupa la agenda; el precio sale al cobrar. Lo ya cobrado no cambia.")),
      h("button", { type: "button", onclick: () => dialogoServicio(null, g, recarga) }, "Nuevo servicio")),
    ejemplo && !tieneModulo("presupuestos") ? h("p", { class: "alerta" }, "Hay precios de ejemplo (inventados). Pon los tuyos: al cambiar el precio se quita la marca.") : null,
    h("div", { class: "tabla-desliza" }, tabla));
}

function dialogoServicio(s, g, recarga) {
  const form = h("form", {},
    h("label", {}, "Nombre", h("input", { name: "nombre", required: true, maxlength: 80, value: s ? s.nombre : "" })),
    h("div", { class: "fila" },
      h("label", {}, "Duración (minutos)", h("input", { name: "duracion", type: "number", min: 5, max: 600, step: 5, required: true, value: s ? s.duracion_min : 30 })),
      h("label", {}, "Precio (€, IVA incluido)", h("input", { name: "precio", inputmode: "decimal", required: true, value: s ? euros(s.precio_cent).replace(" €", "") : "" }))),
    // Taller (T1): horas de mano de obra del trabajo, con un decimal; el precio es solo la mano de obra.
    g.modulos.includes("ordenes") ? h("label", {}, "Horas de mano de obra", h("input", { name: "horas", inputmode: "decimal", placeholder: "Por ejemplo 1,5", value: s && s.mano_obra_decimas ? String(s.mano_obra_decimas / 10).replace(".", ",") : "" }),
      h("span", { class: "tenue pequeno ayuda" }, "Las del trabajo, con un decimal (0,5 es media hora). El precio de arriba es solo la mano de obra: las piezas van aparte.")) : null,
    interruptor(`Necesita ${g.sala.singular} (no se dan dos citas a la vez en la misma)`, s ? s.necesita_sala : true, null, { name: "sala" }),
    g.modulos.includes("ordenes") ? null : interruptor("Exento de IVA (servicio sanitario)", s ? s.exento_iva : false, null, { name: "exento" }),
    g.modulos.includes("videollamada") ? interruptor("Por videollamada (la cita lleva el enlace de quien atiende)", s ? s.online : false, null, { name: "online" }) : null,
    g.modulos.includes("quirofano") ? interruptor("Se hace en el quirófano (cirugía: reserva el quirófano además del veterinario)", s ? s.quirofano : false, null, { name: "quirofano" }) : null,
    (g.consentimientos || []).length ? h("label", {}, "Pide consentimiento firmado", h("select", { name: "consentimiento" },
      h("option", { value: "" }, "Ninguno"), g.consentimientos.map((n) => h("option", { value: n, selected: s && s.consentimiento === n }, n))),
    h("span", { class: "tenue pequeno ayuda" }, "Si el cliente no lo tiene firmado, la cita lo avisa en la agenda y en Hoy.")) : null,
    g.nota_iva ? h("p", { class: "tenue pequeno" }, g.nota_iva) : h("p", { class: "tenue pequeno" }, "Confirma con tu asesor fiscal qué servicios van exentos."),
    h("div", { class: "acciones" },
      s ? h("button", { type: "button", class: s.activo ? "peligro" : "secundario", onclick: intenta(async () => {
        if (s.activo && !(await confirma(`¿Dar de baja «${s.nombre}»?`, ["Deja de salir para dar citas y cobrar.", "Las citas ya dadas y lo cobrado no cambian.", "Puedes volver a ofrecerlo cuando quieras."], "Dar de baja", true))) return;
        await api("PATCH", `/api/gestion/servicios/${s.id}`, { activo: !s.activo });
        avisa(s.activo ? "Servicio dado de baja." : "Servicio otra vez disponible.");
        cierraDialogo(); await recarga();
      }) }, s.activo ? "Dar de baja" : "Volver a ofrecer") : null,
      h("span", { class: "hueco-acciones" }),
      h("button", { type: "button", class: "secundario", onclick: cierraDialogo }, "Cancelar"),
      h("button", { type: "submit" }, s ? "Guardar cambios" : "Crear servicio")));
  form.addEventListener("submit", intenta(async (ev) => {
    ev.preventDefault();
    const precio = aCent(valor(form, "precio")); const dur = Number(valor(form, "duracion"));
    if (!(precio >= 0)) throw new Error("Escribe el precio en euros, por ejemplo 25 o 32,50.");
    if (!(dur >= 5 && dur <= 600 && dur % 5 === 0)) throw new Error("La duración va de 5 a 600 minutos, de 5 en 5.");
    const datos = { nombre: valor(form, "nombre"), duracion_min: dur, precio_cent: precio, necesita_sala: form.elements.sala.checked };
    if (form.elements.exento) datos.exento_iva = form.elements.exento.checked;
    if (form.elements.online) datos.online = form.elements.online.checked;
    if (form.elements.quirofano) datos.quirofano = form.elements.quirofano.checked;
    if (form.elements.consentimiento) datos.consentimiento = valor(form, "consentimiento");
    if (form.elements.horas && valor(form, "horas")) {
      const decimas = Math.round(Number(valor(form, "horas").replace(",", ".")) * 10);
      if (!(decimas >= 1 && decimas <= 400) || Math.abs(Number(valor(form, "horas").replace(",", ".")) * 10 - decimas) > 1e-9) throw new Error("Las horas de mano de obra van de 0,1 a 40, con un decimal (por ejemplo 1,5).");
      datos.mano_obra_decimas = decimas;
    }
    if (s) {
      const cambios = Object.fromEntries(Object.entries(datos).filter(([k, v]) => (k === "consentimiento" ? (s[k] || "") !== v : s[k] !== v)));
      if (!Object.keys(cambios).length) { cierraDialogo(); return; }
      await api("PATCH", `/api/gestion/servicios/${s.id}`, cambios);
    } else await api("POST", "/api/gestion/servicios", datos);
    avisa(s ? "Servicio guardado." : `«${datos.nombre}» creado.`);
    cierraDialogo(); await recarga();
  }));
  abreDialogo(h("h2", {}, s ? s.nombre : "Nuevo servicio"), form);
}

// --- Productos y stock ---
async function vistaProductos(g, recarga) {
  const dir = Boolean(g);
  const lista = dir ? g.productos : (await api("GET", "/api/stock")).productos.map((p) => ({ ...p, activo: true }));
  const bajos = lista.filter((p) => p.activo && p.bajo);
  const tabla = lista.length ? h("table", { class: "tabla-tickets tabla-gestion" },
    h("thead", {}, h("tr", {}, h("th", {}, "Producto"), h("th", { class: "num" }, "Precio"), h("th", { class: "num" }, "Stock"), h("th", { class: "num" }, "Mínimo"), h("th", {}, ""), h("th", {}, ""))),
    h("tbody", {}, lista.map((p) => {
      const celdas = [
        h("td", {}, h("strong", {}, p.nombre)),
        h("td", { class: "num" }, euros(p.precio_cent)),
        h("td", { class: `num importe${p.bajo ? " texto-aviso" : ""}` }, String(p.stock)),
        h("td", { class: "num tenue" }, String(p.stock_minimo)),
        h("td", {}, !p.activo ? h("span", { class: "pastilla mal" }, "De baja") : p.bajo ? h("span", { class: "pastilla aviso" }, "Pedir") : null),
        h("td", {}, p.activo ? h("div", { class: "acciones-fila" },
          h("button", { type: "button", class: "secundario pequeno", onclick: (ev) => { ev.stopPropagation(); dialogoStock(p, "entrada", recarga); } }, "Entrada"),
          h("button", { type: "button", class: "secundario pequeno", onclick: (ev) => { ev.stopPropagation(); dialogoStock(p, "ajuste", recarga); } }, "Recuento")) : null),
      ];
      return dir ? filaClicable({ class: p.activo ? null : "de-baja" }, () => dialogoProducto(p, recarga), ...celdas) : h("tr", {}, ...celdas);
    })))
    : h("div", { class: "vacio-grande" }, h("strong", {}, "Todavía no hay productos"), h("span", {}, "Da de alta lo que vendes para cobrarlo en la caja y llevar el stock."));
  return h("section", { class: "tarjeta" },
    h("div", { class: "titulo-bloque" }, h("div", {}, h("h2", {}, dir ? "Productos y stock" : "Stock"), h("p", { class: "tenue pequeno" }, "Las ventas descuentan solas. Cada entrada y cada recuento quedan apuntados.")),
      dir ? h("button", { type: "button", onclick: () => dialogoProducto(null, recarga) }, "Nuevo producto") : null),
    bajos.length ? h("p", { class: "alerta" }, `Por debajo del mínimo: ${bajos.map((p) => `${p.nombre} (quedan ${p.stock})`).join(", ")}.`) : null,
    h("div", { class: "tabla-desliza" }, tabla));
}

function dialogoStock(p, tipo, recarga) {
  const entrada = tipo === "entrada";
  const form = h("form", {},
    h("p", { class: "tenue" }, `Ahora hay ${plural(p.stock, "unidad", "unidades")}.`),
    h("label", {}, entrada ? "Unidades que entran" : "Unidades que hay de verdad (contadas)", h("input", { name: "n", type: "number", min: entrada ? 1 : 0, max: 100000, required: true, autofocus: true })),
    h("label", {}, entrada ? "Nota (opcional: proveedor, albarán…)" : "Motivo (rotura, recuento, regalo…)", h("input", { name: "nota", maxlength: 300, required: !entrada })),
    h("div", { class: "acciones" }, h("button", { type: "button", class: "secundario", onclick: cierraDialogo }, "Cancelar"), h("button", { type: "submit" }, entrada ? "Apuntar entrada" : "Ajustar al recuento")));
  form.addEventListener("submit", intenta(async (ev) => {
    ev.preventDefault();
    const n = Number(valor(form, "n"));
    if (entrada) {
      const r = await api("POST", `/api/stock/${p.id}/entrada`, { cantidad: n, nota: valor(form, "nota") || null });
      avisa(`Entrada apuntada: ahora hay ${r.stock}.`);
    } else {
      const r = await api("POST", `/api/stock/${p.id}/ajuste`, { contado: n, nota: valor(form, "nota") });
      avisa(r.diferencia === 0 ? "El recuento cuadra." : `Stock ajustado (${r.diferencia > 0 ? "+" : ""}${r.diferencia}).`);
    }
    cierraDialogo(); await recarga();
  }));
  abreDialogo(h("h2", {}, `${entrada ? "Entrada" : "Recuento"} · ${p.nombre}`), form);
}

function dialogoProducto(p, recarga) {
  const form = h("form", {},
    h("label", {}, "Nombre", h("input", { name: "nombre", required: true, maxlength: 80, value: p ? p.nombre : "" })),
    h("div", { class: "fila" },
      h("label", {}, "Precio de venta (€, IVA incluido)", h("input", { name: "precio", inputmode: "decimal", required: true, value: p ? euros(p.precio_cent).replace(" €", "") : "" })),
      h("label", {}, "Avisar cuando queden", h("input", { name: "minimo", type: "number", min: 0, max: 100000, value: p ? p.stock_minimo : 2 })),
      p ? null : h("label", {}, "Unidades que tienes ahora", h("input", { name: "inicial", type: "number", min: 0, max: 100000, value: 0 }))),
    p ? h("p", { class: "tenue pequeno" }, "El stock se cambia con «Entrada» o «Recuento», para que quede apuntado.") : null,
    h("div", { class: "acciones" },
      p ? h("button", { type: "button", class: p.activo ? "peligro" : "secundario", onclick: intenta(async () => {
        if (p.activo && !(await confirma(`¿Dar de baja «${p.nombre}»?`, ["Deja de salir en la caja.", "Lo vendido y sus movimientos se quedan."], "Dar de baja", true))) return;
        await api("PATCH", `/api/gestion/productos/${p.id}`, { activo: !p.activo });
        avisa(p.activo ? "Producto dado de baja." : "Producto otra vez a la venta.");
        cierraDialogo(); await recarga();
      }) }, p.activo ? "Dar de baja" : "Volver a vender") : null,
      h("span", { class: "hueco-acciones" }),
      h("button", { type: "button", class: "secundario", onclick: cierraDialogo }, "Cancelar"),
      h("button", { type: "submit" }, p ? "Guardar cambios" : "Crear producto")));
  form.addEventListener("submit", intenta(async (ev) => {
    ev.preventDefault();
    const precio = aCent(valor(form, "precio"));
    if (!(precio >= 0)) throw new Error("Escribe el precio en euros, por ejemplo 12 o 14,50.");
    const datos = { nombre: valor(form, "nombre"), precio_cent: precio, stock_minimo: Number(valor(form, "minimo") || 0) };
    if (p) await api("PATCH", `/api/gestion/productos/${p.id}`, datos);
    else await api("POST", "/api/gestion/productos", { ...datos, stock_inicial: Number(valor(form, "inicial") || 0) });
    avisa(p ? "Producto guardado." : `«${datos.nombre}» creado.`);
    cierraDialogo(); await recarga();
  }));
  abreDialogo(h("h2", {}, p ? p.nombre : "Nuevo producto"), form);
}

// --- Horario y festivos ---
function vistaHorario(g, recarga) {
  const editor = editorHorario(g.horario);
  const guardar = h("button", { type: "button", onclick: intenta(async () => {
    const tramos = editor.leer();
    if (!tramos.length) throw new Error("El centro tiene que abrir al menos un día. Para cerrar unos días sueltos, usa los festivos.");
    const r = await api("PUT", "/api/gestion/horario", { tramos });
    avisa(`Horario ${delCentro()} guardado.`);
    await recarga();
    avisaCitasFuera(r.citas_fuera, "Con el horario nuevo…");
  }) }, "Guardar horario");
  const conAgenda = g.equipo.filter((p) => p.activa && p.tiene_agenda);
  const form = h("form", { class: "form-festivo" },
    h("div", { class: "fila" },
      h("div", { class: "campo" }, h("span", { class: "etiqueta-campo" }, "Desde"), campoFecha("desde", hoyISO(), { etiqueta: "Desde" })),
      h("div", { class: "campo" }, h("span", { class: "etiqueta-campo" }, "Hasta (opcional)"), campoFecha("hasta", "", { etiqueta: "Hasta", vacia: true }))),
    h("div", { class: "fila" },
      h("label", {}, "Para", h("select", { name: "persona" }, h("option", { value: "" }, "Todo el centro"), conAgenda.map((p) => h("option", { value: p.id }, p.nombre)))),
      h("label", {}, "Motivo", h("input", { name: "motivo", required: true, maxlength: 80, list: "motivos-festivo", placeholder: "Festivo, vacaciones…" }))),
    h("datalist", { id: "motivos-festivo" }, ["Festivo nacional", "Festivo autonómico", "Fiesta local", "Vacaciones", "Formación", "Asuntos propios"].map((m) => h("option", { value: m }))),
    h("div", { class: "acciones" }, h("button", { type: "submit", class: "secundario" }, "Cerrar estos días")));
  form.addEventListener("submit", intenta(async (ev) => {
    ev.preventDefault();
    const persona = valor(form, "persona");
    const r = await api("POST", "/api/gestion/festivos", { desde: valor(form, "desde"), hasta: valor(form, "hasta") || null, motivo: valor(form, "motivo"), persona_id: persona ? Number(persona) : null });
    avisa(`${plural(r.dias, "día cerrado", "días cerrados")}${persona ? ` para ${nombreCorto(porId(conAgenda, Number(persona)).nombre)}` : ""}.`);
    await recarga();
    if (r.clases_afectadas.length) avisaCierreConClases(r.clases_afectadas, r.citas_afectadas, persona && porId(conAgenda, Number(persona)).nombre);
    else avisaCitasFuera(r.citas_afectadas, "Esos días ya había citas");
  }));
  const lista = g.festivos.length ? h("ul", { class: "lista-festivos" }, g.festivos.map((f) => h("li", {},
    h("span", { class: `punto ${f.persona_id ? "morado" : "ambar"}`, "aria-hidden": "true" }),
    h("div", {}, h("strong", {}, rangoFechas(f.desde, f.hasta)), h("span", { class: "tenue" }, `${f.motivo} · ${f.persona || "Todo el centro"}`)),
    h("button", { type: "button", class: "secundario pequeno", onclick: intenta(async () => {
      if (!(await confirma("¿Quitar estos días?", [`${rangoFechas(f.desde, f.hasta)} · ${f.motivo} · ${f.persona || "todo el centro"}.`, "Se vuelven a poder dar citas."], "Quitar"))) return;
      await api("POST", "/api/gestion/festivos/quitar", { ids: f.ids }); avisa("Días abiertos otra vez."); await recarga();
    }) }, "Quitar"))))
    : h("p", { class: "tenue" }, "No hay festivos ni ausencias por delante.");
  return h("div", { class: "columnas columnas-gestion" },
    h("section", { class: "tarjeta" }, h("h2", {}, `Horario ${delCentro()}`),
      h("p", { class: "tenue pequeno" }, "Las citas solo se dan dentro de este horario. Si alguien trabaja menos horas, ponle su horario en «Equipo»."),
      editor.nodo, h("div", { class: "acciones" }, guardar)),
    h("section", { class: "tarjeta" }, h("h2", {}, "Festivos y ausencias"),
      h("p", { class: "tenue pequeno" }, "Días sin citas: festivos de todo el centro o vacaciones y días libres de una persona."),
      lista, h("h3", {}, "Cerrar unos días"), form));
}

// --- Salas, cabinas, gabinetes… ---
function vistaSalas(g, recarga) {
  const s = g.sala;
  const fila = (x) => {
    const nombre = h("input", { value: x.nombre, maxlength: 60, "aria-label": `Nombre de ${x.nombre}` });
    const guardar = h("button", { type: "button", class: "secundario pequeno", hidden: true, onclick: intenta(async () => {
      await api("PATCH", `/api/gestion/salas/${x.id}`, { nombre: nombre.value }); avisa("Nombre guardado."); await recarga();
    }) }, "Guardar");
    nombre.addEventListener("input", () => { guardar.hidden = nombre.value.trim() === x.nombre; });
    nombre.addEventListener("keydown", (ev) => { if (ev.key === "Enter" && !guardar.hidden) guardar.click(); });
    // Veterinaria (VE3): una sala puede ser quirófano (solo para cirugías y nunca dos a la vez).
    const quiro = tieneModulo("quirofano") ? h("button", { type: "button", class: `chip ${x.quirofano ? "activa" : ""}`, "aria-pressed": x.quirofano ? "true" : "false",
      title: x.quirofano ? "Es quirófano: solo se reserva para cirugías" : "Marcar como quirófano", onclick: intenta(async () => {
        await api("PATCH", `/api/gestion/salas/${x.id}`, { quirofano: !x.quirofano });
        avisa(x.quirofano ? `«${x.nombre}» ya no es quirófano.` : `«${x.nombre}» es quirófano: solo para cirugías.`); await recarga();
      }) }, x.quirofano ? "✓ Quirófano" : "Quirófano") : null;
    return h("li", { class: x.activa ? null : "de-baja" }, nombre, guardar, quiro,
      h("span", { class: "tenue pequeno" }, x.activa ? (x.citas_pendientes ? plural(x.citas_pendientes, "cita por delante", "citas por delante") : "Libre por delante") : "De baja"),
      h("button", { type: "button", class: x.activa ? "peligro pequeno" : "secundario pequeno", onclick: intenta(async () => {
        if (x.activa && !(await confirma(`¿Dar de baja «${x.nombre}»?`, ["Ya no se podrán dar citas en ella.", "El historial no cambia."], "Dar de baja", true))) return;
        await api("PATCH", `/api/gestion/salas/${x.id}`, { activa: !x.activa }); avisa(x.activa ? "Dada de baja." : "Otra vez disponible."); await recarga();
      }) }, x.activa ? "Dar de baja" : "Volver a usar"));
  };
  const nueva = h("form", { class: "fila" }, h("label", {}, "Nombre", h("input", { name: "nombre", required: true, maxlength: 60, placeholder: `${mayus(s.singular)} ${g.salas.length + 1}` })),
    tieneModulo("quirofano") ? h("label", { class: "casilla" }, h("input", { type: "checkbox", name: "quirofano" }), h("span", {}, "Es quirófano")) : null,
    h("button", { type: "submit" }, `Añadir ${s.singular}`));
  nueva.addEventListener("submit", intenta(async (ev) => {
    ev.preventDefault();
    await api("POST", "/api/gestion/salas", { nombre: valor(nueva, "nombre"), quirofano: !!(nueva.elements.quirofano && nueva.elements.quirofano.checked) });
    avisa(`Añadido: ${valor(nueva, "nombre")}.`); await recarga();
  }));
  return h("section", { class: "tarjeta" }, h("h2", {}, mayus(s.plural) + (tieneModulo("quirofano") ? " y quirófano" : "")),
    h("p", { class: "tenue pequeno" }, `Dos citas no comparten ${s.singular} a la misma hora. Ponles el nombre que usáis en el centro.` + (tieneModulo("quirofano") ? " El quirófano solo se reserva para los servicios de quirófano (cirugías), nunca dos a la vez." : "")),
    h("ul", { class: "lista-salas" }, g.salas.map(fila)), nueva);
}

// --- Tablets y móviles por la wifi (C2, N21) ---
async function vistaTablets() {
  const r = await api("GET", "/api/red");
  if (!r.activa) {
    return h("div", { class: "tarjeta" }, h("h2", {}, "Tablets y móviles"),
      h("p", {}, "Ahora el programa solo se abre en este ordenador. Para usarlo también en la tablet de recepción o en los móviles del equipo:"),
      h("ol", {},
        h("li", {}, "Cierra el programa."),
        h("li", {}, "Vuelve a abrirlo y responde «s» a «¿También en tablets y móviles por la wifi?» (si lo arrancas a mano, añade ", h("code", {}, "--red"), ")."),
        h("li", {}, "Vuelve a esta pestaña: aquí saldrá un código QR para entrar apuntando con la cámara.")),
      h("p", { class: "alerta" }, "Solo en la wifi privada del centro, nunca en una wifi para clientes."));
  }
  const autoridad = r.autoridad_url ? h("section", { class: "tarjeta" }, h("h2", {}, "1. Una vez por tablet: la autoridad del centro"),
    h("div", { class: "tablets" },
      h("div", { class: "qr" }, h("img", { src: "data:image/svg+xml;charset=utf-8," + encodeURIComponent(r.autoridad_qr_svg), alt: `Código QR para instalar la autoridad del centro (${r.autoridad_url})`, width: 220, height: 220 })),
      h("div", {},
        h("p", {}, "La conexión con la tablet va cifrada (HTTPS) con un certificado del propio centro. Para que la tablet se fíe de él:"),
        h("ol", {},
          h("li", {}, "Apunta con la cámara a este código y toca el enlace. La primera vez el navegador avisa de que la conexión no es de confianza: es normal, todavía no conoce al centro; sigue y descarga el certificado."),
          h("li", {}, "iPad o iPhone: Ajustes › Perfil descargado › Instalar; luego Ajustes › General › Información › Ajustes de confianza de certificados, y activa «Autoridad de…»."),
          h("li", {}, "Android: Ajustes › Seguridad › Cifrado y credenciales › Instalar un certificado › Certificado de CA.")),
        h("p", { class: "tenue pequeno" }, "Comprueba que la huella que enseña la tablet empieza igual: ", h("code", {}, r.autoridad_huella.slice(0, 23))))))
    : h("p", { class: "alerta" }, "Arrancado sin HTTPS: dentro de la wifi los datos viajan sin cifrar. Úsalo solo para probar.");
  const img = h("img", { src: "data:image/svg+xml;charset=utf-8," + encodeURIComponent(r.qr_svg), alt: `Código QR con la dirección ${r.url}`, width: 260, height: 260 });
  return h("div", { class: "pila" }, autoridad, h("div", { class: "tarjeta" }, h("h2", {}, r.autoridad_url ? "2. Entrar desde la tablet o el móvil" : "Tablets y móviles"),
    h("div", { class: "tablets" },
      h("div", { class: "qr" }, img),
      h("div", {},
        h("p", { class: "tenue" }, "Dirección en la wifi del centro"),
        h("p", { class: "direccion" }, r.url),
        h("ol", {},
          h("li", {}, "Conecta la tablet o el móvil a la misma wifi que este ordenador."),
          h("li", {}, "Abre la cámara y apunta al código. Toca el enlace que aparece."),
          h("li", {}, "Entra con tu PIN. Para tenerlo a mano, en el navegador elige «Añadir a pantalla de inicio».")),
        h("div", { class: "acciones" }, h("button", { type: "button", class: "secundario", onclick: intenta(async () => { await navigator.clipboard.writeText(r.url); avisa("Dirección copiada."); }) }, "Copiar la dirección")),
        h("p", { class: "alerta" }, "Solo en la wifi privada del centro, nunca en una wifi para clientes. Este ordenador tiene que estar encendido y con el programa abierto.")))));
}

// --- Copias de seguridad (C0) ---
function tamano(n) { return n < 1024 * 1024 ? `${Math.max(1, Math.round(n / 1024))} KB` : `${(n / 1048576).toFixed(1).replace(".", ",")} MB`; }
function haceCuanto(dias) { return dias === 0 ? "hoy" : dias === 1 ? "ayer" : `hace ${dias} días`; }

async function vistaCopias() {
  const r = await api("GET", "/api/copias");
  const repinta = async () => { if (estado.vista === "gestion") await pintaGestion(); };
  const res = r.resumen;
  const estadoCopias = h("div", { class: `estado-copias ${res.aviso ? "aviso" : "ok"}` },
    h("span", { class: `punto ${res.aviso ? "ambar" : "verde"}`, "aria-hidden": "true" }),
    h("div", {},
      h("strong", {}, res.ultima ? `Última copia: ${haceCuanto(res.dias)}, ${fechaHora(res.ultima)}` : "Todavía no hay ninguna copia"),
      h("span", { class: "tenue" }, res.aviso ? "Haz una ahora. El programa la hace solo cada noche desde las 21:00 si el ordenador está encendido."
        : "Comprobada: se ha abierto y está entera. La siguiente, esta noche desde las 21:00.")),
    h("button", { type: "button", onclick: intenta(async (ev) => {
      ev.currentTarget.disabled = true; ev.currentTarget.textContent = "Haciendo la copia…";
      try { const c = await api("POST", "/api/copias"); avisa(`Copia hecha y comprobada (${tamano(c.tamano)}, ${plural(c.clientes, "cliente", "clientes")}).`); }
      finally { await repinta(); }
    }) }, "Hacer una copia ahora"));

  // Dónde se guardan
  const campo = h("input", { name: "carpeta", value: r.carpeta || "", maxlength: 500, autocomplete: "off", placeholder: "Ruta completa de la carpeta", spellcheck: "false" });
  const dias = h("select", { name: "dias", "aria-label": "Días que se guardan" }, [15, 30, 60, 90, 180, 365].map((d) => h("option", { value: d, selected: d === r.dias }, `${d} días`)));
  const form = h("form", { class: "form-copias" },
    h("label", {}, "Carpeta de las copias", campo),
    r.sugerencias.length ? h("div", { class: "chips" }, h("span", { class: "tenue pequeno" }, "En este ordenador:"), r.sugerencias.map((x) =>
      h("button", { type: "button", class: "chip", title: x.carpeta, onclick: () => { campo.value = x.carpeta; campo.focus(); } }, x.servicio))) : null,
    h("div", { class: "fila" }, h("label", {}, "Se guardan", dias),
      h("div", { class: "acciones-fila" },
        r.carpeta ? h("button", { type: "button", class: "secundario", onclick: intenta(async () => {
          await api("PUT", "/api/copias/config", { carpeta: null, dias: Number(dias.value) }); avisa("Las copias vuelven a la carpeta junto al programa."); await repinta();
        }) }, "Usar la de junto al programa") : null,
        h("button", { type: "submit" }, "Guardar"))));
  form.addEventListener("submit", intenta(async (ev) => {
    ev.preventDefault();
    await api("PUT", "/api/copias/config", { carpeta: campo.value.trim() || null, dias: Number(dias.value) });
    avisa("Guardado. La próxima copia irá a esa carpeta."); await repinta();
  }));
  const donde = h("section", { class: "tarjeta" }, h("h2", {}, "Dónde se guardan"),
    r.carpeta ? h("p", { class: "tenue pequeno" }, "Elige la carpeta de Google Drive, OneDrive o Dropbox que ya se sincroniza en este ordenador: así cada copia sale también fuera del centro.")
      : h("p", { class: "aviso-linea" }, "Ahora se guardan junto al programa, en este mismo ordenador. Si se rompe o lo roban, se pierden con él: elige una carpeta de Google Drive, OneDrive o Dropbox."),
    r.carpeta_en_uso ? h("p", { class: "tenue pequeno ruta" }, `En uso: ${r.carpeta_en_uso}`) : null,
    form,
    h("p", { class: "tenue pequeno" }, `Se guardan ${r.dias} días y las 5 últimas nunca se borran. También se hace una antes de cada actualización del programa. Las fotos y documentos de las fichas se copian a «archivos», dentro de la misma carpeta.`));

  // Lista y restaurar
  const filas = r.copias.map((c) => h("tr", {},
    h("td", {}, fecha(c.momento.slice(0, 10))), h("td", {}, c.momento.slice(11, 16)),
    h("td", {}, h("span", { class: `pastilla ${c.motivo === "noche" ? "gris" : c.motivo === "antes-de-restaurar" ? "aviso" : "conf"}` }, c.motivo_texto), c.cifrada ? null : h("span", { class: "pastilla aviso", title: "Copia de antes del cifrado" }, "Sin cifrar")),
    h("td", { class: "num" }, tamano(c.tamano)),
    h("td", { class: "num" }, h("button", { type: "button", class: "secundario pequeno", onclick: () => dialogoRestaurar(c, repinta) }, "Restaurar"))));
  const lista = h("section", { class: "tarjeta" }, h("div", { class: "titulo-bloque" }, h("h2", {}, "Copias guardadas"), h("span", { class: "tenue pequeno" }, plural(r.copias.length, "copia", "copias"))),
    r.copias.length ? h("div", { class: "tabla-desliza" }, h("table", { class: "tabla-tickets tabla-gestion" },
      h("thead", {}, h("tr", {}, h("th", {}, "Día"), h("th", {}, "Hora"), h("th", {}, "Tipo"), h("th", { class: "num" }, "Tamaño"), h("th", { class: "num" }, h("span", { class: "solo-lector" }, "Acción")))),
      h("tbody", {}, filas)))
      : h("div", { class: "vacio-grande" }, h("strong", {}, "Sin copias todavía"), h("span", {}, "Pulsa «Hacer una copia ahora» o espera a la de esta noche.")));
  const verClave = h("div", { class: "clave-copias" });
  const clave = h("section", { class: "tarjeta" }, h("h2", {}, "Clave de las copias"),
    h("p", { class: "tenue pequeno" }, "Las copias salen cifradas con la clave del centro: en Google Drive, OneDrive o Dropbox nadie puede leerlas sin ella. Para restaurar una copia hace falta escribirla. Imprímela y guárdala fuera del ordenador: si se pierden la clave y el ordenador, las copias no sirven."),
    verClave,
    h("div", { class: "acciones" }, h("button", { type: "button", class: "secundario", onclick: intenta(async () => {
      const k = await api("GET", "/api/copias/clave");
      verClave.replaceChildren(h("p", { class: "clave", translate: "no" }, k.clave));
      window.print();
    }) }, "Ver e imprimir la clave")));
  return h("div", { class: "pila" }, h("section", { class: "tarjeta" }, estadoCopias), clave, donde, lista);
}

function dialogoRestaurar(c, repinta) {
  const casilla = h("input", { type: "checkbox", name: "entiendo" });
  const campoClave = c.cifrada ? h("input", { name: "clave", autocomplete: "off", spellcheck: "false", maxlength: 120, placeholder: "ABCD-EFGH-…", translate: "no" }) : null;
  const form = h("form", {},
    h("h2", {}, `Volver al ${fecha(c.momento.slice(0, 10))} a las ${c.momento.slice(11, 16)}`),
    h("ul", { class: "efectos" },
      h("li", {}, "Todo lo que se haya hecho después (citas, cobros, fichas) deja de verse."),
      h("li", {}, "Antes se guarda una copia del estado de ahora («Estado justo antes de restaurar»): si te equivocas, restaura esa y vuelves a como estaba."),
      h("li", {}, "Todo el equipo tendrá que volver a entrar con su PIN, también en las tablets.")),
    campoClave ? h("label", {}, "Clave de las copias (la impresa)", campoClave)
      : h("p", { class: "aviso-linea" }, "Esta copia es de antes del cifrado: se puede restaurar, pero no estaba cifrada en la nube."),
    h("label", { class: "casilla" }, casilla, "Entiendo que el programa vuelve a ese momento"),
    h("div", { class: "acciones" },
      h("button", { type: "button", class: "secundario", onclick: cierraDialogo }, "Volver"),
      h("button", { type: "submit", class: "peligro" }, "Restaurar esta copia")));
  form.addEventListener("submit", intenta(async (ev) => {
    ev.preventDefault();
    if (!casilla.checked) throw new Error("Marca la casilla para confirmar.");
    const boton = form.querySelector('button[type="submit"]'); boton.disabled = true; boton.textContent = "Restaurando…";
    try {
      const r = await api("POST", "/api/copias/restaurar", { nombre: c.nombre, confirmo: true, clave: campoClave ? campoClave.value : null });
      cierraDialogo();
      salirSesion(false);
      avisa(`Restaurada la copia del ${fecha(c.momento.slice(0, 10))} (${plural(r.clientes, "cliente", "clientes")}). Vuelve a entrar con tu PIN.`
        + (r.aviso ? ` ${r.aviso}` : "") + (r.correo === "borrada" ? " Vuelve a escribir la contraseña del correo en Gestión › Avisos." : ""));
    } catch (e) { boton.disabled = false; boton.textContent = "Restaurar esta copia"; throw e; }
  }));
  abreDialogo(form);
}

// --- Importar y exportar (C1) ---
// Tres pasos, como los importadores de los programas de gestión conocidos: elegir el archivo, decir qué es cada
// columna (con ejemplos de lo que trae) y ver fila a fila qué va a pasar antes de guardar nada.
const TIPOS_IMPORTAR = [["clientes", "Clientes"], ["servicios", "Servicios"], ["productos", "Productos"], ["bonos", "Bonos pendientes"], ["citas", "Citas futuras"], ["ventas", "Historial de ventas"], ["vehiculos", "Vehículos"], ["partidas", "Partidas del banco de precios"]];
const NOMBRE_TIPO = { clientes: ["cliente", "clientes"], servicios: ["servicio", "servicios"], productos: ["producto", "productos"], bonos: ["bono", "bonos"], citas: ["cita", "citas"], ventas: ["venta", "ventas"], vehiculos: ["vehículo", "vehículos"], partidas: ["partida", "partidas"] };
const ESTADO_FILA = { nueva: ["Entra", "ok"], repetida: ["Ya estaba", "gris"], error: ["No entra", "mal"] };
const TIPO_FEMENINO = new Set(["citas", "ventas"]);  // «ninguna cita», «importadas»
const imp = { archivo: null, analisis: null, tipo: null, columnas: {}, conTitulos: true, vista: null };

function leeArchivo(file) {
  return new Promise((resolver, rechazar) => {
    const r = new FileReader();
    r.onload = () => resolver(String(r.result).split(",", 2)[1] || "");
    r.onerror = () => rechazar(new Error("No se ha podido leer el archivo."));
    r.readAsDataURL(file);
  });
}

async function vistaImportar() {
  const repinta = async () => { if (estado.vista === "gestion") await pintaGestion(); };
  const h0 = await api("GET", "/api/importaciones");
  const exportarTarjeta = h("section", { class: "tarjeta" },
    h("div", { class: "titulo-bloque" }, h("h2", {}, tieneModulo("coches") || tieneModulo("presupuestos") ? "Exportar todo" : "Exportar todo el centro"),
      h0.exportaciones.length ? h("span", { class: "tenue pequeno" }, `Última: ${fechaHora(h0.exportaciones[0].momento)} (${h0.exportaciones[0].persona})`) : null),
    h("p", { class: "tenue" }, soloFacturas() ? "Un archivo ZIP con todo: gastos, proveedores, pagos y las facturas de la bandeja, en CSV y JSON, con sus documentos." : tieneModulo("carta") ? "Un archivo ZIP con todo: ingredientes, recetas, versiones de la carta, registros de cocina, pedidos, almacén, reservas, turnos y registro de jornada, en CSV y JSON." : `Un archivo ZIP con todo: clientes, ${tieneModulo("vehiculos") ? "vehículos, " : ""}${tieneModulo("obras") ? "obras, banco de precios, " : ""}${tieneModulo("coches") ? "coches, sus ventas, lotes, " : ""}${tieneModulo("presupuestos") ? `tarifas, presupuestos con sus versiones y firmas, ${tieneModulo("gestion") ? "facturas, gastos, proveedores, " : ""}citas y fichas,` : "citas, ventas, bonos, servicios, productos, fichas, firmas, fotos y documentos,"} en hojas para Excel (CSV) y en JSON para otro programa. Los datos son vuestros y os los lleváis cuando queráis. Los PIN del equipo no salen.`),
    h("div", { class: "acciones-fila" },
      h("button", { type: "button", class: "secundario", onclick: intenta(async (ev) => {
        const b = ev.currentTarget; b.disabled = true; b.textContent = "Preparando el archivo…";
        try {
          const resp = await fetch("/api/exportar.zip", { headers: { Authorization: "Bearer " + estado.token } });
          if (!resp.ok) { let m = "No se ha podido exportar."; try { m = (await resp.json()).detalle || m; } catch { /* nada */ } throw new Error(m); }
          const nombre = (resp.headers.get("Content-Disposition") || "").match(/filename="([^"]+)"/);
          const url = URL.createObjectURL(await resp.blob());
          const a = h("a", { href: url, download: nombre ? nombre[1] : "centro-exportacion.zip" }); document.body.append(a); a.click(); a.remove();
          setTimeout(() => URL.revokeObjectURL(url), 10000);
          avisa("Exportación descargada. Lleva datos personales: guárdala en un sitio seguro.");
        } finally { await repinta(); }
      }) }, "Descargar todo (ZIP)")),
    h("p", { class: "tenue pequeno" }, "Cada exportación queda apuntada con quién la hizo y cuándo."));

  const historial = h0.importaciones.length ? h("section", { class: "tarjeta" }, h("h2", {}, "Importaciones hechas"),
    h("div", { class: "tabla-desliza" }, h("table", { class: "tabla-tickets tabla-gestion" },
      h("thead", {}, h("tr", {}, h("th", {}, "Cuándo"), h("th", {}, "Qué"), h("th", {}, "Archivo"), h("th", {}, "Quién"), h("th", { class: "num" }, "Entraron"), h("th", {}, "Estado"), h("th", { class: "num" }, h("span", { class: "solo-lector" }, "Acción")))),
      h("tbody", {}, h0.importaciones.map((i) => h("tr", {},
        h("td", { class: "nowrap" }, fechaHora(i.momento)), h("td", {}, mayus(i.tipo)), h("td", { class: "sin-corte" }, i.archivo), h("td", {}, i.persona),
        h("td", { class: "num" }, i.creadas),
        h("td", {}, i.deshecha_en ? h("span", { class: "pastilla gris", title: `Deshecha por ${i.deshecha_por_nombre}` }, i.se_quedan ? `Deshecha (se quedan ${i.se_quedan})` : "Deshecha") : h("span", { class: "pastilla ok" }, "Hecha")),
        h("td", { class: "num" }, i.deshecha_en ? null : h("button", { type: "button", class: "secundario pequeno", onclick: intenta(async () => {
          const ok = await confirma(`¿Deshacer la importación de ${plural(i.creadas, NOMBRE_TIPO[i.tipo][0], NOMBRE_TIPO[i.tipo][1])}?`, [
            `Se quitan los ${NOMBRE_TIPO[i.tipo][1]} que entraron con «${i.archivo}» el ${fechaHora(i.momento)}.`,
            "Los que ya se han usado (con citas, cobros, firmas o ficha abierta) se quedan, y te decimos cuáles.",
            "Lo demás del centro no se toca."], "Deshacer la importación", true);
          if (!ok) return;
          const r = await api("POST", `/api/importaciones/${i.id}/deshacer`);
          avisa(r.se_quedan.length ? `Quitados ${r.quitadas}. Se quedan ${r.se_quedan.length} porque ya se han usado: ${r.se_quedan.slice(0, 3).join(", ")}${r.se_quedan.length > 3 ? "…" : ""}.` : `Importación deshecha: ${plural(r.quitadas, "alta quitada", "altas quitadas")}.`);
          await repinta();
        }) }, "Deshacer")))))))) : null;

  if (sinCitas()) return h("div", { class: "pila" }, exportarTarjeta);  // hostelería: no hay clientes que traer
  return h("div", { class: "pila" }, h("section", { class: "tarjeta" }, pasoImportar(repinta)), historial, exportarTarjeta);
}

function pasoImportar(repinta) {
  const caja = h("div", { class: "importar" });
  const pinta1 = () => caja.replaceChildren(...limpia([paso1(caja, pintaTodo)]));
  const pintaTodo = () => {
    if (!imp.analisis) return pinta1();
    if (imp.vista) return caja.replaceChildren(...limpia([paso3(pintaTodo, repinta)]));
    return caja.replaceChildren(...limpia([paso2(pintaTodo)]));
  };
  pintaTodo();
  return caja;
}

function cabeceraPasos(n) {
  return h("ol", { class: "pasos-importar", "aria-label": "Pasos" }, ["Archivo", "Columnas", "Revisar e importar"].map((t, i) =>
    h("li", { class: i + 1 === n ? "activo" : i + 1 < n ? "hecho" : null, "aria-current": i + 1 === n ? "step" : null }, h("span", {}, i + 1), t)));
}

function paso1(caja, siguiente) {
  const entrada = h("input", { type: "file", accept: ".csv,.xlsx,.xlsm,.txt", id: "archivo-importar", class: "solo-lector" });
  const zona = h("label", { class: "zona-archivo", for: "archivo-importar" },
    h("strong", {}, "Elige el archivo de tu programa anterior"),
    h("span", { class: "tenue" }, "Excel (.xlsx) o CSV. Hasta 5 MB y 20.000 filas."), entrada);
  entrada.addEventListener("change", intenta(async () => {
    const f = entrada.files[0];
    if (!f) return;
    zona.classList.add("cargando-archivo"); zona.querySelector("strong").textContent = `Leyendo «${f.name}»…`;
    try {
      const b64 = await leeArchivo(f);
      const a = await api("POST", "/api/importar/analizar", { nombre: f.name, contenido_base64: b64 });
      Object.assign(imp, { archivo: { nombre: f.name, b64 }, analisis: a, tipo: a.tipo_probable, columnas: { ...a.sugerencias[a.tipo_probable] }, conTitulos: true, vista: null });
      siguiente();
    } catch (e) { zona.classList.remove("cargando-archivo"); zona.querySelector("strong").textContent = "Elige el archivo de tu programa anterior"; entrada.value = ""; throw e; }
  }));
  return [cabeceraPasos(1), h("h2", {}, "Importar desde otro programa"),
    tieneModulo("presupuestos") ? h("p", { class: "tenue" }, "Trae tus tarifas, tus clientes y las citas que faltan desde un Excel o CSV. Para las tarifas basta con dos columnas: qué haces y el precio sin IVA. Antes de guardar nada verás qué entra, qué ya estaba y qué tiene un error, y siempre se puede deshacer.") : h("p", { class: "tenue" }, "Trae los clientes, servicios, productos, bonos, citas que faltan e historial de ventas que tenías en otro programa. Antes de guardar nada verás qué entra, qué ya estaba y qué tiene un error, y siempre se puede deshacer."),
    zona,
    tieneModulo("presupuestos") ? null : h("ol", { class: "orden-importar tenue pequeno" },
      h("li", {}, h("strong", {}, "Servicios"), " (y productos), para que los bonos y las citas sepan a qué servicio van."),
      h("li", {}, h("strong", {}, "Clientes"), ". Los repetidos por teléfono o correo no se duplican."),
      h("li", {}, h("strong", {}, "Bonos pendientes"), ", con las sesiones que les quedan."),
      h("li", {}, h("strong", {}, "Citas futuras"), ", con las reglas de la agenda: horario, ausencias y que nadie tenga dos a la vez. El día y la hora pueden ir juntos o en dos columnas; las pasadas no entran."),
      h("li", {}, h("strong", {}, "Historial de ventas"), ", que se ve en la ficha de cada cliente. No es caja: no se factura ni cuenta en el cierre ni en los informes."))];
}

function paso2(siguiente) {
  const a = imp.analisis;
  const campos = a.campos[imp.tipo];
  const tipos = h("div", { class: "segmentado", role: "radiogroup", "aria-label": "Qué vas a importar" }, TIPOS_IMPORTAR.filter(([t]) => t in a.campos).map(([t, e]) => [t, t === "partidas" && tieneModulo("presupuestos") ? "Tarifas" : e]).map(([t, e]) =>
    h("button", { type: "button", role: "radio", "aria-checked": String(imp.tipo === t), class: imp.tipo === t ? "activa" : null, onclick: () => {
      imp.tipo = t; imp.columnas = { ...a.sugerencias[t] }; siguiente();
    } }, e)));
  const elegido = (i) => Object.keys(imp.columnas).find((k) => imp.columnas[k] === i) || "";
  const filas = a.titulos.map((titulo, i) => {
    const sel = h("select", { "aria-label": `Columna «${titulo || i + 1}»` },
      h("option", { value: "" }, "No importar"),
      campos.map((c) => h("option", { value: c.clave, selected: elegido(i) === c.clave }, c.etiqueta + (c.obligatorio ? " *" : ""))));
    sel.addEventListener("change", () => {
      for (const k of Object.keys(imp.columnas)) if (imp.columnas[k] === i) delete imp.columnas[k];
      if (sel.value) imp.columnas[sel.value] = i;
      siguiente();
    });
    const ejemplos = a.muestra.map((f) => f[i]).filter(Boolean).slice(0, 3);
    return h("tr", { class: elegido(i) ? "mapeada" : null },
      h("td", {}, h("strong", {}, imp.conTitulos ? (titulo || `Columna ${i + 1}`) : `Columna ${i + 1}`)),
      h("td", { class: "tenue ejemplos" }, ejemplos.length ? ejemplos.join(" · ") : "(vacía)"),
      h("td", {}, sel));
  });
  const faltan = campos.filter((c) => c.obligatorio && !(c.clave in imp.columnas)).map((c) => c.etiqueta);
  if (imp.tipo === "clientes" && !("nombre" in imp.columnas) && !("nombre_completo" in imp.columnas)) faltan.push("Nombre");
  if (imp.tipo === "bonos" && !("sesiones" in imp.columnas) && !("restantes" in imp.columnas)) faltan.push("Sesiones del bono o las que quedan");
  if (imp.tipo === "vehiculos" && !("matricula" in imp.columnas) && !("bastidor" in imp.columnas)) faltan.push("Matrícula o Bastidor");
  if (imp.tipo === "partidas" && !["precio", "mano_obra", "material", "maquinaria", "subcontrata"].some((k) => k in imp.columnas)) faltan.push("Precio sin IVA (o su descompuesto)");
  const hoja = a.hojas.length > 1 ? h("label", {}, "Hoja del Excel", h("select", { onchange: intenta(async (ev) => {
    const r = await api("POST", "/api/importar/analizar", { nombre: imp.archivo.nombre, contenido_base64: imp.archivo.b64, hoja: ev.target.value });
    Object.assign(imp, { analisis: r, tipo: r.tipo_probable, columnas: { ...r.sugerencias[r.tipo_probable] } }); siguiente();
  }) }, a.hojas.map((n) => h("option", { value: n, selected: n === a.hoja }, n)))) : null;
  const titulos = interruptor("La primera fila son los títulos", imp.conTitulos, (ev) => { imp.conTitulos = ev.target.checked; siguiente(); });
  return [cabeceraPasos(2),
    h("div", { class: "titulo-bloque" }, h("h2", {}, `«${imp.archivo.nombre}»`), h("span", { class: "tenue pequeno" }, plural(a.filas + (imp.conTitulos ? 0 : 1), "fila", "filas"))),
    h("div", { class: "fila-importar" }, h("div", {}, h("span", { class: "etiqueta-campo" }, "Qué vas a importar"), tipos), hoja, titulos),
    h("p", { class: "tenue pequeno" }, "Hemos reconocido las columnas por su título. Revisa a qué va cada una; lo que no te sirva, déjalo en «No importar»."),
    h("div", { class: "tabla-desliza" }, h("table", { class: "tabla-tickets tabla-columnas" },
      h("thead", {}, h("tr", {}, h("th", {}, "Columna del archivo"), h("th", {}, "Lo que trae"), h("th", {}, "Va a"))), h("tbody", {}, filas))),
    faltan.length ? h("p", { class: "aviso-linea" }, `Falta decir qué columna es: ${faltan.join(", ")}.`) : null,
    h("div", { class: "acciones" },
      h("button", { type: "button", class: "secundario", onclick: () => { Object.assign(imp, { archivo: null, analisis: null, vista: null }); siguiente(); } }, "Elegir otro archivo"),
      h("button", { type: "button", disabled: faltan.length > 0, onclick: intenta(async (ev) => {
        ev.currentTarget.disabled = true; ev.currentTarget.textContent = "Comprobando…";
        try { imp.vista = await api("POST", "/api/importar/vista", pedidoImportar()); siguiente(); }
        catch (e) { siguiente(); throw e; }
      }) }, "Ver qué va a pasar"))];
}

function pedidoImportar() {
  return { nombre: imp.archivo.nombre, contenido_base64: imp.archivo.b64, hoja: imp.analisis.hoja, tipo: imp.tipo, columnas: imp.columnas, con_titulos: imp.conTitulos };
}

function paso3(siguiente, repinta) {
  const v = imp.vista;
  const [uno, varios] = NOMBRE_TIPO[v.tipo];
  const cifra = (n, texto, clase) => h("div", { class: `cifra-importar ${clase}` }, h("strong", {}, n), h("span", {}, texto));
  const etiquetas = Object.fromEntries(imp.analisis.campos[v.tipo].map((c) => [c.clave, c.etiqueta]));
  const resumenFila = (f) => {
    const c = f.celdas || {};
    if (v.tipo === "clientes") return [c.nombre, c.apellidos].filter(Boolean).join(" ") || c.nombre_completo || "(sin nombre)";
    if (v.tipo === "bonos" || v.tipo === "citas") return [c.cliente, c.servicio].filter(Boolean).join(" · ");
    if (v.tipo === "ventas") return [c.cliente, c.concepto].filter(Boolean).join(" · ");
    return c.nombre || "(sin nombre)";
  };
  const detalle = (f) => f.motivo || Object.entries(f.celdas || {}).filter(([k, x]) => x && !["nombre", "apellidos", "nombre_completo", "cliente", "servicio", "concepto"].includes(k)).slice(0, 3).map(([k, x]) => `${etiquetas[k] || k}: ${x}`).join(" · ");
  const tabla = h("div", { class: "tabla-desliza" }, h("table", { class: "tabla-tickets tabla-vista-importar" },
    h("thead", {}, h("tr", {}, h("th", { class: "num" }, "Fila"), h("th", {}, mayus(uno)), h("th", {}, "Qué pasa"), h("th", {}, "Detalle"))),
    h("tbody", {}, v.filas.map((f) => h("tr", { class: `f-${f.estado}` },
      h("td", { class: "num tenue" }, f.fila), h("td", {}, h("strong", {}, resumenFila(f))),
      h("td", {}, h("span", { class: `pastilla ${ESTADO_FILA[f.estado][1]}` }, ESTADO_FILA[f.estado][0])),
      h("td", { class: f.estado === "error" ? "motivo-error" : "tenue" }, detalle(f)))))));
  return [cabeceraPasos(3),
    h("h2", {}, v.nuevas ? `${v.nuevas === 1 ? "Va" : "Van"} a entrar ${plural(v.nuevas, uno, varios)}` : `No entra ${TIPO_FEMENINO.has(v.tipo) ? "ninguna" : "ningún"} ${uno}`),
    h("div", { class: "cifras-importar" }, cifra(v.nuevas, v.nuevas === 1 ? "entra" : "entran", "ok"), cifra(v.repetidas, "ya estaban (se saltan)", "gris"), cifra(v.errores, v.errores === 1 ? "tiene un error" : "tienen un error", v.errores ? "mal" : "gris")),
    v.errores ? h("p", { class: "tenue pequeno" }, "Las filas con error no entran. Puedes importar las buenas ahora, corregir el archivo y volver a importarlo: las que ya entraron saldrán como «ya estaban».") : null,
    tabla,
    v.recortada ? h("p", { class: "tenue pequeno" }, "Se enseñan las primeras 300 filas con algo que revisar.") : null,
    v.nuevas > 20 ? h("p", { class: "tenue pequeno" }, `Y ${v.nuevas - 20} ${varios} más que entran sin problema.`) : null,
    h("div", { class: "acciones" },
      h("button", { type: "button", class: "secundario", onclick: () => { imp.vista = null; siguiente(); } }, "Volver a las columnas"),
      v.nuevas ? h("button", { type: "button", onclick: intenta(async (ev) => {
        const b = ev.currentTarget; b.disabled = true; b.textContent = "Importando…";
        try {
          const r = await api("POST", "/api/importar", pedidoImportar());
          const hecho = `importad${TIPO_FEMENINO.has(v.tipo) ? "a" : "o"}${r.creadas === 1 ? "" : "s"}`;
          avisa(`${mayus(plural(r.creadas, uno, varios))} ${hecho}. Si algo no está bien, «Deshacer» en la lista de abajo.`);
          Object.assign(imp, { archivo: null, analisis: null, vista: null });
          await cargaCatalogo();
          await repinta();
        } catch (e) { b.disabled = false; b.textContent = `Importar ${plural(v.nuevas, uno, varios)}`; throw e; }
      }) }, `Importar ${plural(v.nuevas, uno, varios)}`) : null)];
}

// --- Plantillas de consentimiento ---
const ORIGEN_PLANTILLA = { programa: ["Del programa", "gris"], cambiada: ["Cambiada por el centro", "conf"], propia: ["Del centro", "conf"] };

async function vistaPlantillas(recarga) {
  const r = await api("GET", "/api/gestion/plantillas");
  const tabla = h("table", { class: "tabla-tickets tabla-gestion" },
    h("thead", {}, h("tr", {}, h("th", {}, "Consentimiento"), h("th", {}, "Origen"), h("th", {}, "Pide explicación"), h("th", {}, "En uso"))),
    h("tbody", {}, r.plantillas.map((p) => filaClicable({ class: p.activa ? null : "de-baja" }, () => dialogoPlantilla(p, recarga),
      h("td", {}, h("strong", {}, p.nombre), h("span", { class: "tenue pequeno bloque" }, `${plural(p.parrafos.length, "párrafo", "párrafos")} · versión ${p.version}`)),
      h("td", {}, h("span", { class: `pastilla ${ORIGEN_PLANTILLA[p.origen][1]}` }, ORIGEN_PLANTILLA[p.origen][0])),
      h("td", { class: "tenue" }, p.pide_explicacion ? "Sí" : "No"),
      h("td", { onclick: (ev) => ev.stopPropagation() }, interruptor(p.activa ? "Se puede firmar" : "Apagado", p.activa, intenta(async (ev) => {
        await api("POST", "/api/gestion/plantillas/activar", { nombre: p.nombre, activa: ev.target.checked });
        avisa(ev.target.checked ? `«${p.nombre}» se puede firmar.` : `«${p.nombre}» ya no sale para firmar.`); await recarga();
      }), { "aria-label": `${p.nombre}: se puede firmar` }))))));
  return h("section", { class: "tarjeta" },
    h("div", { class: "titulo-bloque" }, h("div", {}, h("h2", {}, "Consentimientos"), h("p", { class: "tenue pequeno" }, "Los textos que firma el cliente en la tablet. Cambiarlos no toca lo ya firmado: cada firma guarda su texto y su versión.")),
      h("button", { type: "button", onclick: () => dialogoPlantilla(null, recarga) }, "Nueva plantilla")),
    h("p", { class: "alerta" }, "Las plantillas son borradores sin revisión legal ni sanitaria. Que las revise tu abogado o tu colegio profesional antes de usarlas con clientes."),
    h("div", { class: "tabla-desliza" }, tabla));
}

function dialogoPlantilla(p, recarga) {
  const texto = h("textarea", { name: "texto", rows: 12, required: true, maxlength: 20000, placeholder: "Un párrafo por bloque. Deja una línea en blanco entre párrafos." }, p ? p.parrafos.join("\n\n") : "");
  const form = h("form", {},
    p ? null : h("label", {}, "Nombre", h("input", { name: "nombre", required: true, maxlength: 80, placeholder: "Por ejemplo: Alisado con keratina" })),
    h("label", {}, "Texto", texto),
    interruptor("El profesional escribe qué ha explicado (obligatorio en tratamientos)", p ? p.pide_explicacion : true, null, { name: "explica" }),
    h("p", { class: "tenue pequeno" }, "Al firmar, el documento lleva arriba el nombre del centro y del cliente, y abajo la fecha y la hora."),
    h("div", { class: "acciones" },
      p && p.origen === "cambiada" ? h("button", { type: "button", class: "secundario", onclick: intenta(async () => {
        if (!(await confirma("¿Volver al texto del programa?", ["Se pierde el texto del centro.", "Lo ya firmado no cambia."], "Volver al del programa"))) return;
        await api("POST", "/api/gestion/plantillas/restablecer", { nombre: p.nombre }); avisa("Vuelve a ser la del programa."); await recarga();
      }) }, "Volver a la del programa") : null,
      h("span", { class: "hueco-acciones" }),
      h("button", { type: "button", class: "secundario", onclick: cierraDialogo }, "Cancelar"),
      h("button", { type: "submit" }, "Guardar plantilla")));
  form.addEventListener("submit", intenta(async (ev) => {
    ev.preventDefault();
    const parrafos = texto.value.split(/\n\s*\n/).map((x) => x.replace(/\s+/g, " ").trim()).filter(Boolean);
    if (!parrafos.length) throw new Error("Escribe el texto del consentimiento.");
    const nombre = p ? p.nombre : valor(form, "nombre");
    const r = await api("PUT", "/api/gestion/plantillas", { nombre, parrafos, pide_explicacion: form.elements.explica.checked });
    avisa(`Plantilla guardada (versión ${r.version}).`);
    cierraDialogo(); await recarga();
  }));
  abreDialogo(h("div", { class: "dialogo-ancho" }, h("h2", {}, p ? p.nombre : "Nueva plantilla de consentimiento"), form));
}

// --- Avisos: interruptores, días y textos ---
const NOMBRES_AVISO = { recordatorio: "Recordatorio la víspera", cumpleanos: "Cumpleaños", sin_venir: "Clientes sin venir", resena: "Petición de reseña", sin_cobrar: "Visitas sin cobrar", revision: "Revisión sin cita", itv: "ITV del coche", revision_coche: "Revisión del coche", coche_listo: "Coche listo", factura_sin_cobrar: "Facturas sin cobrar", obra_sin_cobrar: "Certificaciones sin cobrar" };
const EXPLICA_AVISO = {
  recordatorio: "El día antes de cada cita. Es parte del servicio: no pide permiso comercial.",
  cumpleanos: "El día del cumpleaños, solo a quien acepta comunicaciones.",
  sin_venir: "A quien no viene desde hace los días que digas y no tiene cita. Como mucho 20 al día, primero quien vino hace menos.",
  resena: "El día después de una cita, con el enlace de tu ficha de Google. Como mucho una vez en los días que digas.",
  sin_cobrar: "A quien vino y se quedó sin cobrar: el día después y otra vez cada los días que digas, hasta que pague.",
  revision: "Unos días antes de la próxima revisión apuntada en la ficha, a quien todavía no ha pedido hora. Es parte del servicio: no pide permiso comercial.",
  itv: "Los días que digas antes de la próxima ITV apuntada en la ficha del coche, al dueño, solo si acepta comunicaciones. Ni a coches de baja ni a los que están en el taller.",
  revision_coche: "Los días que digas antes de la próxima revisión apuntada en la ficha del coche, al dueño, solo si acepta comunicaciones. Ni a coches de baja ni a los que están en el taller.",
  coche_listo: "Al pasar la orden a «Listo», al cliente de la orden. Le pide el resguardo de depósito (art. 14.7.2). Cuando se lo digas, apúntalo en la orden («Avisos al cliente»): así cuenta la estancia (art. 15.2).",
  factura_sin_cobrar: "Facturas del taller con algo pendiente, a los días que digas de su fecha y otra vez cada tantos días, hasta que se cobren. La de la aseguradora no se le reclama al cliente.",
  obra_sin_cobrar: "Facturas de las certificaciones de obra con algo pendiente, al cliente de la obra, a los días que digas de su fecha y otra vez cada tantos días, hasta que se cobren. Pide pagar por transferencia o con tarjeta. Lo mandas tú: no sale solo.",
};
const DIAS_AVISO = { sin_venir: "Sin venir desde hace (días)", resena: "Una vez cada (días)", sin_cobrar: "Repetir cada (días)", revision: "Avisar antes (días)", itv: "Avisar antes (días)", revision_coche: "Avisar antes (días)", factura_sin_cobrar: "A los y cada (días)", obra_sin_cobrar: "A los y cada (días)" };
const EJEMPLO_AVISO = { nombre: "Lucía", servicio: "Corte de pelo", hora: "10:30", dia: "", importe: "28,00 €", enlace: "", profesional: "Elena", coche: "Marca Ejemplo Modelo", matricula: "0000XYZ", factura: "T2027-00012", orden: "OR-2027-0001",
  // R11 (F12 de la auditoría R10): la certificación sin cobrar con todos sus huecos y una factura completa (serie F).
  obra: "Reforma de baño", certificacion: "n.º 2" };
const EJEMPLO_AVISO_TIPO = { obra_sin_cobrar: { factura: "F2027-00004", importe: "1.250,00 €" } };
const ORDEN_AVISOS = ["obra_sin_cobrar", "coche_listo", "factura_sin_cobrar", "itv", "revision_coche", "recordatorio", "revision", "resena", "cumpleanos", "sin_venir", "sin_cobrar"];
const ESTADO_AVISO = { hecho_a_mano: ["Hecho", "ok"], enviado: ["Enviado por correo", "ok"], descartado: ["Descartado", "gris"] };

async function vistaAvisos(recarga) {
  const conf = await api("GET", "/api/avisos/config");
  const dir = esDireccion();
  const manana = sumarDias(hoyISO(), 1);
  const resena = conf.tipos.find((t) => t.tipo === "resena");
  const ejemplo = { ...EJEMPLO_AVISO, centro: estado.cat.centro.nombre, dia: fecha(manana), enlace: (resena && resena.enlace) || "(tu enlace de Google)" };
  const rellena = (t, tipo) => { const ej = { ...ejemplo, ...(EJEMPLO_AVISO_TIPO[tipo] || {}) }; return t.replace(/\{([^{}]*)\}/g, (m, k) => (k in ej ? ej[k] : m)); };
  const cambia = (tipo, datos, texto) => intenta(async () => { await api("PATCH", `/api/avisos/config/${tipo}`, datos); avisa(texto); await recarga(); });
  const tarjeta = (t) => {
    const texto = h("textarea", { rows: 3, maxlength: 500, disabled: !dir, "aria-label": `Texto de ${NOMBRES_AVISO[t.tipo]}` }, t.texto_actual);
    const vista = h("p", { class: "vista-aviso" }, rellena(t.texto_actual, t.tipo));
    const guardar = h("button", { type: "button", class: "secundario pequeno", hidden: true, onclick: intenta(async () => {
      await api("PATCH", `/api/avisos/config/${t.tipo}`, { texto: texto.value }); avisa("Texto guardado."); await recarga();
    }) }, "Guardar texto");
    texto.addEventListener("input", () => { vista.textContent = rellena(texto.value, t.tipo); guardar.hidden = texto.value.trim() === t.texto_actual; });
    const pon = (k) => {
      const i = texto.selectionStart ?? texto.value.length;
      texto.value = texto.value.slice(0, i) + `{${k}}` + texto.value.slice(texto.selectionEnd ?? i);
      texto.dispatchEvent(new Event("input")); texto.focus();
    };
    const dias = t.dias !== null && t.dias !== undefined ? h("label", { class: "dias-aviso" }, DIAS_AVISO[t.tipo],
      h("input", { type: "number", min: 1, max: 730, value: t.dias, disabled: !dir, onchange: intenta(async (ev) => {
        const n = Number(ev.target.value);
        if (!(n >= 1 && n <= 730)) throw new Error("Los días van de 1 a 730.");
        await api("PATCH", `/api/avisos/config/${t.tipo}`, { dias: n }); avisa("Guardado.");
      }) })) : null;
    let enlace = null;
    if (t.tipo === "resena") {
      const campo = h("input", { type: "url", inputmode: "url", maxlength: 300, value: t.enlace || "", placeholder: "https://…", disabled: !dir, "aria-label": "Enlace para dejar la reseña en Google" });
      const guardarEnlace = h("button", { type: "button", class: "secundario pequeno", hidden: true, onclick: intenta(async () => {
        await api("PATCH", "/api/avisos/config/resena", { enlace: campo.value.trim() }); avisa(campo.value.trim() ? "Enlace de reseña guardado." : "Enlace quitado."); await recarga();
      }) }, "Guardar enlace");
      campo.addEventListener("input", () => { guardarEnlace.hidden = campo.value.trim() === (t.enlace || ""); });
      enlace = h("div", { class: "enlace-resena" },
        h("label", {}, "Enlace de tu ficha de Google para dejar la reseña", h("div", { class: "fila-enlace" }, campo, guardarEnlace)),
        h("p", { class: "tenue pequeno" }, t.enlace ? "Sale en el mensaje en lugar de {enlace}." : "En Google, en tu ficha de empresa, «Pedir reseñas» te da el enlace. Sin él, este aviso no se puede encender."));
    }
    const porCorreo = t.solo_a_mano ? h("p", { class: "tenue pequeno" }, "No sale solo: lo mandas tú con un toque, por WhatsApp o por correo.") : interruptor("También por correo", t.por_correo, cambia(t.tipo, { por_correo: !t.por_correo }, t.por_correo ? "Ya no se manda por correo." : "Se mandará también por correo a quien tenga correo."),
      { disabled: !dir, "aria-label": `${NOMBRES_AVISO[t.tipo]}: también por correo` });
    return h("section", { class: `tarjeta tarjeta-aviso${t.activo ? " encendido" : ""}`, "data-tipo": t.tipo },
      h("div", { class: "titulo-bloque" }, h("h3", {}, NOMBRES_AVISO[t.tipo]),
        interruptor(t.activo ? "Encendido" : "Apagado", t.activo, intenta(async (ev) => {
          try { await api("PATCH", `/api/avisos/config/${t.tipo}`, { activo: ev.target.checked }); } catch (e) { ev.target.checked = !ev.target.checked; throw e; }
          avisa(ev.target.checked ? `${NOMBRES_AVISO[t.tipo]}: encendido.` : `${NOMBRES_AVISO[t.tipo]}: apagado.`); await recarga();
        }), { disabled: !dir, "aria-label": `${NOMBRES_AVISO[t.tipo]}: encendido` })),
      h("p", { class: "tenue pequeno" }, EXPLICA_AVISO[t.tipo]),
      enlace, dias, texto,
      dir ? h("div", { class: "chips huecos-aviso" }, h("span", { class: "tenue pequeno" }, "Añadir:"), t.huecos.map((k) => h("button", { type: "button", class: "chip", onclick: () => pon(k) }, `{${k}}`))) : null,
      h("div", { class: "previa" }, h("span", { class: "tenue pequeno" }, "Así se verá:"), vista),
      h("div", { class: "pie-aviso" }, porCorreo,
        dir ? h("div", { class: "acciones" }, t.texto ? h("button", { type: "button", class: "enlace pequeno", onclick: cambia(t.tipo, { texto_del_programa: true }, "Vuelve el texto del programa.") }, "Volver al texto del programa") : null, guardar) : null));
  };
  const porTipo = Object.fromEntries(conf.tipos.map((t) => [t.tipo, t]));
  return h("div", {},
    h("p", { class: "alerta" }, "El programa prepara los avisos cada mañana al abrir «Hoy». WhatsApp: se abre el mensaje listo y lo mandas tú con un toque. ",
      conf.correo.modo === "real" ? "Correo: sale con el servidor de correo del centro a quien tiene correo en su ficha." : "Correo: modo de prueba, se compone y se guarda en la bandeja de abajo, sin salir del ordenador."),
    bloqueCorreoCentro(conf.correo, dir, recarga),
    h("div", { class: "rejilla-avisos" }, ORDEN_AVISOS.filter((k) => porTipo[k] && (k !== "revision" || tieneModulo("revisiones"))).map((k) => tarjeta(porTipo[k]))),
    await bloqueAvisosHoy(conf.correo.modo, recarga),
    await bloqueBandeja(recarga));
}

// Correo del centro: remitente, servidor de salida (SMTP) y el interruptor del envío real, que viene apagado y
// solo se enciende después de un correo de prueba que sale bien (C4, N7).
function bloqueCorreoCentro(c, dir, recarga) {
  const real = c.modo === "real";
  const campo = h("input", { type: "email", maxlength: 120, value: c.remitente || "", placeholder: "hola@tucentro.es", disabled: !dir, "aria-label": "Correo del centro" });
  const guardar = h("button", { type: "button", class: "secundario", hidden: true, onclick: intenta(async () => {
    await api("PUT", "/api/correo", { remitente: campo.value.trim() || null });
    avisa(real ? "Correo del centro guardado. El envío real se ha apagado hasta que mandes otra prueba." : "Correo del centro guardado."); await recarga();
  }) }, "Guardar");
  campo.addEventListener("input", () => { guardar.hidden = campo.value.trim() === (c.remitente || ""); });
  const estadoPastilla = real ? h("span", { class: "pastilla ok" }, h("span", { "aria-hidden": "true" }, "✓ "), "Envío real")
    : h("span", { class: "pastilla aviso" }, "Modo de prueba");
  const cabecera = h("div", { class: "correo-centro" },
    h("div", {}, h("h3", {}, "Correo del centro"), h("p", { class: "tenue pequeno" }, c.remitente ? "Los correos salen con este remitente." : "Ponlo para poder mandar avisos por correo.")),
    h("div", { class: "fila-enlace" }, campo, guardar), estadoPastilla);

  // Servidor de salida: solo dirección lo ve entero; el resto ve en qué modo está.
  let servidor = null;
  if (dir) {
    const f = h("form", { class: "form-servidor", autocomplete: "off" },
      h("div", { class: "fila" },
        h("label", { class: "ancho-2" }, "Servidor de salida (SMTP)", h("input", { name: "servidor", maxlength: 253, value: c.servidor || "", placeholder: "smtp.tuproveedor.es", autocapitalize: "off", spellcheck: "false" })),
        h("label", {}, "Seguridad", h("select", { name: "seguridad", onchange: (ev) => {
          const pu = f.elements.puerto; const def = { ssl: "465", starttls: "587" }[ev.target.value];
          if (def && (!pu.value || pu.value === "465" || pu.value === "587")) pu.value = def;
        } }, Object.entries(c.seguridades).map(([k, v]) => h("option", { value: k, selected: k === c.seguridad }, v)))),
        h("label", { class: "estrecho" }, "Puerto", h("input", { name: "puerto", inputmode: "numeric", pattern: "[0-9]{1,5}", maxlength: 5, value: c.puerto || (c.seguridad === "ssl" ? 465 : 587) }))),
      h("div", { class: "fila" },
        h("label", {}, "Usuario (casi siempre, el mismo correo)", h("input", { name: "usuario", maxlength: 200, value: c.usuario || "", placeholder: c.remitente || "hola@tucentro.es", autocapitalize: "off", spellcheck: "false" })),
        h("label", {}, "Contraseña", h("input", { name: "contrasena", type: "password", maxlength: 200, autocomplete: "new-password", placeholder: c.tiene_contrasena ? "Guardada (escribe otra para cambiarla)" : "" }))),
      h("p", { class: "tenue pequeno" }, "Los datos te los da tu proveedor de correo («servidor de salida» o «SMTP»). Si lo ofrece, usa una contraseña de aplicación en lugar de la de siempre. La contraseña se guarda en este ordenador y va dentro de las copias de seguridad; nunca se enseña en pantalla ni sale en la exportación."),
      h("div", { class: "acciones" },
        c.servidor ? h("button", { type: "button", class: "enlace pequeno", onclick: intenta(async () => {
          if (!(await confirma("¿Quitar el servidor de correo?", ["Se borran el servidor, el usuario y la contraseña.", "Los avisos por correo vuelven al modo de prueba: se guardan aquí y no salen."], "Quitar servidor", true))) return;
          await api("PUT", "/api/correo/servidor", { servidor: null, seguridad: "starttls" }); avisa("Servidor quitado. El correo vuelve al modo de prueba."); await recarga();
        }) }, "Quitar servidor") : null,
        h("button", { type: "submit", class: "secundario" }, "Guardar servidor")));
    f.addEventListener("submit", intenta(async (ev) => {
      ev.preventDefault();
      const puerto = Number(valor(f, "puerto"));
      if (!valor(f, "servidor")) throw new Error("Escribe el servidor de salida (por ejemplo, smtp.tuproveedor.es).");
      if (!(puerto >= 1 && puerto <= 65535)) throw new Error("El puerto es un número: lo habitual es 465 con SSL o 587 con STARTTLS.");
      const contrasena = f.elements.contrasena.value;
      await api("PUT", "/api/correo/servidor", { servidor: valor(f, "servidor"), puerto, seguridad: valor(f, "seguridad"), usuario: valor(f, "usuario") || null, contrasena: contrasena ? contrasena : null });
      avisa("Servidor guardado. Ahora manda un correo de prueba para encender el envío."); await recarga();
    }));
    const probado = c.probado_en ? `Última prueba buena: ${fecha(c.probado_en.slice(0, 10))} a las ${c.probado_en.slice(11, 16)}.` : "Sin probar con este servidor.";
    const probar = h("button", { type: "button", class: real ? "secundario" : null, disabled: !c.servidor || !c.remitente, onclick: intenta(async () => {
      try {
        await api("POST", "/api/correo/probar");
      } catch (e) { await recarga(); throw new Error(`La prueba no ha salido: ${e.message}`); }
      avisa(`Correo de prueba mandado a ${c.remitente}. Mira la bandeja de entrada (y el spam) y, si ha llegado, enciende el envío.`); await recarga();
    }) }, "Mandar correo de prueba");
    const encender = interruptor(real ? "Envío real encendido" : "Envío real apagado", real, intenta(async (ev) => {
      const quiere = ev.target.checked;
      if (quiere && !(await confirma("¿Encender el envío real de correo?", [
        "Los avisos con «También por correo» saldrán solos a quien tenga correo en su ficha (los de cumpleaños, «te echamos de menos» y reseña, solo si ha aceptado recibirlos).",
        "Cada correo queda en la bandeja; si alguno no sale, verás el motivo y podrás reintentarlo.",
        "Lo puedes apagar cuando quieras."], "Encender"))) { ev.target.checked = false; return; }
      try { await api("PUT", "/api/correo/modo", { modo: quiere ? "real" : "prueba" }); } catch (e) { ev.target.checked = !quiere; throw e; }
      avisa(quiere ? "Envío real encendido." : "Envío real apagado: los correos vuelven a guardarse aquí sin salir."); await recarga();
    }), { disabled: !real && !c.probado_en, "aria-label": "Envío real de correo" });
    servidor = h("details", { class: "servidor-correo", open: !c.servidor || (!real && c.servidor) ? true : null },
      h("summary", {}, h("strong", {}, "Envío de verdad con tu correo"), h("span", { class: "tenue pequeno" }, c.servidor ? ` · ${c.servidor}:${c.puerto}` : " · sin configurar")),
      h("ol", { class: "pasos-correo" },
        h("li", { class: c.servidor ? "hecho" : null }, "Pon el servidor de salida de tu correo."),
        h("li", { class: c.probado_en ? "hecho" : null }, h("span", {}, "Manda un correo de prueba a ", h("strong", { class: "sin-corte" }, c.remitente || "tu correo"), " y comprueba que llega.")),
        h("li", { class: real ? "hecho" : null }, "Enciende el envío real.")),
      f,
      h("div", { class: "fila-probar" }, h("div", {}, probar, h("span", { class: "tenue pequeno" }, probado)), encender));
  }
  return h("section", { class: "tarjeta" }, cabecera, servidor);
}

function iconoCanal(tipo) {
  return h("span", { class: `icono-aviso ${tipo}`, "aria-hidden": "true" }, { recordatorio: "◷", cumpleanos: "✦", sin_venir: "↺", resena: "★", sin_cobrar: "€", revision: "⟳", itv: "⚑", revision_coche: "⟳", coche_listo: "✓", factura_sin_cobrar: "€", obra_sin_cobrar: "€" }[tipo] || "•");
}

async function bloqueAvisosHoy(modoCorreo = "prueba", recargaTodo = null) {
  const dia = hoyISO();
  const lista = h("div");
  const recarga = async () => pon((await api("GET", `/api/avisos?dia=${dia}`)).avisos);
  const marca = (a, est, texto) => intenta(async () => {
    await api("POST", `/api/avisos/${a.id}/estado`, { estado: est }); await recarga();
    avisa(texto, false, { texto: "Deshacer", fn: async () => { await api("POST", `/api/avisos/${a.id}/deshacer`); await recarga(); avisa("Vuelve a estar por mandar."); } });
  });
  const pon = (todos) => {
    const orden = (a) => (a.estado === "preparado" ? 0 : 1) * 10 + ORDEN_AVISOS.indexOf(a.tipo);
    const avisos = [...todos].sort((a, b) => orden(a) - orden(b) || a.id - b.id);
    const quedan = avisos.filter((a) => a.estado === "preparado").length;
    resumen.textContent = avisos.length ? (quedan ? `${plural(quedan, "por mandar", "por mandar")} de ${avisos.length}` : `Todo mandado (${avisos.length})`) : "";
    lista.replaceChildren(avisos.length ? h("div", { class: "lista-avisos" }, avisos.map((a) => h("div", { class: `fila-aviso${a.estado !== "preparado" ? " resuelto" : ""}` },
      iconoCanal(a.tipo),
      h("div", { class: "quien-aviso" }, h("button", { type: "button", class: "enlace-nombre", onclick: () => abreFicha(a.cliente_id) }, a.cliente),
        h("span", { class: "tenue pequeno" }, [NOMBRES_AVISO[a.tipo], a.telefono, a.email].filter(Boolean).join(" · "))),
      h("p", { class: "texto-aviso-dia" }, a.texto),
      a.estado === "preparado" ? h("div", { class: "acciones-fila" },
        a.telefono ? h("a", { class: "boton pequeno whatsapp", href: enlaceWhatsApp(a.telefono, a.texto), target: "_blank", rel: "noopener" }, "WhatsApp") : null,
        a.email ? h("button", { type: "button", class: a.telefono ? "secundario pequeno" : "pequeno", onclick: intenta(async () => {
          try { await api("POST", `/api/avisos/${a.id}/correo`); } catch (e) {
            if (modoCorreo !== "real") throw e;
            await (recargaTodo || recarga)(); // la bandeja enseña el intento con su motivo y «Reintentar»
            throw new Error(`El correo a ${a.cliente} no ha salido: ${e.message}`);
          }
          avisa(modoCorreo === "real" ? `Correo enviado a ${a.cliente}.` : `Correo a ${a.cliente} guardado en la bandeja (modo de prueba).`);
          await (recargaTodo || recarga)();
        }) }, "Correo") : null,
        h("button", { type: "button", class: "secundario pequeno", onclick: intenta(async () => { await navigator.clipboard.writeText(a.texto); avisa("Texto copiado."); }) }, "Copiar"),
        h("button", { type: "button", class: "secundario pequeno", onclick: marca(a, "hecho_a_mano", "Marcado como hecho.") }, "Hecho"),
        h("button", { type: "button", class: "enlace pequeno", onclick: marca(a, "descartado", "Aviso descartado.") }, "Descartar"))
        : h("span", { class: `pastilla ${ESTADO_AVISO[a.estado][1]}` }, ESTADO_AVISO[a.estado][0]))))
      : h("div", { class: "vacio-grande" }, h("strong", {}, "No hay avisos para hoy"), h("span", {}, "Enciende los que quieras arriba: se preparan solos cada mañana al abrir «Hoy».")));
  };
  const resumen = h("span", { class: "tenue" });
  await recarga();
  return h("section", { class: "tarjeta", id: "avisos-hoy" },
    h("div", { class: "titulo-bloque" }, h("div", {}, h("h2", {}, "Avisos de hoy"), resumen),
      h("button", { type: "button", class: "secundario", onclick: intenta(async () => {
        const r = await api("POST", `/api/avisos/generar?dia=${dia}`);
        avisa(r.nuevos ? `${plural(r.nuevos, "aviso nuevo", "avisos nuevos")}${r.por_correo ? `, ${plural(r.por_correo, "por correo", "por correo")}` : ""}.` : "Está todo preparado: no hay avisos nuevos.");
        pon(r.avisos);
      }) }, "Buscar avisos nuevos")),
    lista);
}

const RESULTADO_CORREO = { guardado: ["Prueba", "gris", "○"], enviado: ["Enviado", "ok", "✓"], fallido: ["No salió", "mal", "✕"] };

async function bloqueBandeja(recargaTodo) {
  const r = await api("GET", "/api/correo");
  const real = r.modo === "real";
  const abre = (c) => intenta(async () => {
    const resp = await fetch(`/api/correo/${c.id}`, { headers: { Authorization: "Bearer " + estado.token } });
    if (!resp.ok) throw new Error("No se ha podido abrir el correo.");
    const crudo = await resp.text();
    const nota = { guardado: ["alerta", "Modo de prueba: este correo no ha salido del ordenador."],
      enviado: ["alerta ok", "Entregado al servidor de correo del centro, que lo hace llegar."],
      fallido: ["alerta peligro", `No salió: ${c.error}`] }[c.resultado];
    abreDialogo(h("h2", {}, c.asunto),
      h("dl", { class: "cabeceras-correo" }, h("dt", {}, "Para"), h("dd", {}, c.para), h("dt", {}, "Fecha"), h("dd", {}, `${fecha(c.enviado_en.slice(0, 10))}, ${c.enviado_en.slice(11, 16)}`),
        h("dt", {}, "Quién"), h("dd", {}, c.persona || "Automático, al preparar los avisos")),
      h("div", { class: "cuerpo-correo" }, c.cuerpo),
      h("details", {}, h("summary", {}, "Ver el mensaje completo, con cabeceras"), h("pre", { class: "correo-crudo" }, crudo)),
      h("p", { class: nota[0] }, nota[1]),
      h("div", { class: "acciones" }, h("button", { type: "button", onclick: cierraDialogo }, "Cerrar")));
  });
  // «Reintentar» solo en el último intento fallido de cada aviso que sigue por mandar.
  const vistos = new Set();
  const reintentar = (c) => {
    if (c.resultado !== "fallido" || !c.aviso_id || c.estado_aviso !== "preparado" || vistos.has(c.aviso_id)) return null;
    vistos.add(c.aviso_id);
    return h("button", { type: "button", class: "secundario pequeno", onclick: intenta(async (ev) => {
      ev.stopPropagation();
      try { await api("POST", `/api/avisos/${c.aviso_id}/correo`); } catch (e) { await recargaTodo(); throw new Error(`Sigue sin salir: ${e.message}`); }
      avisa("Reintentado: el correo ha salido con el correo de la ficha."); await recargaTodo();
    }) }, "Reintentar");
  };
  // Solo cuentan los que aún se pueden arreglar: avisos que siguen por mandar y cuyo último correo no salió.
  const fallidos = new Set(r.correos.filter((c) => c.resultado === "fallido" && c.aviso_id && c.estado_aviso === "preparado").map((c) => c.aviso_id)).size;
  return h("section", { class: "tarjeta" },
    h("div", { class: "titulo-bloque" }, h("div", {}, h("h2", {}, "Bandeja de correo"),
      h("span", { class: "tenue" }, real ? "Lo que ha salido con el correo del centro y lo que no, con el motivo" : "Modo de prueba: lo que saldría, sin salir del ordenador")),
      real ? (fallidos ? h("span", { class: "pastilla mal" }, `${plural(fallidos, "sin salir", "sin salir")}`) : h("span", { class: "pastilla ok" }, "Envío real")) : h("span", { class: "pastilla aviso" }, "Prueba")),
    r.correos.length ? h("div", { class: "tabla-desliza" }, h("table", { class: "tabla-gestion" },
      h("thead", {}, h("tr", {}, h("th", {}, "Cuándo"), h("th", {}, "Para"), h("th", {}, "Asunto"), h("th", {}, "Aviso"), h("th", {}, "Estado"))),
      h("tbody", {}, r.correos.map((c) => {
        const [txt, cls, ico] = RESULTADO_CORREO[c.resultado] || RESULTADO_CORREO.guardado;
        return filaClicable({ class: c.resultado === "fallido" ? "fila-fallida" : null }, abre(c),
          h("td", { class: "nowrap" }, `${fecha(c.enviado_en.slice(0, 10))} ${c.enviado_en.slice(11, 16)}`), h("td", {}, c.para),
          h("td", {}, h("strong", {}, c.asunto), c.resultado === "fallido" ? h("span", { class: "motivo-fallo" }, c.error) : null),
          h("td", {}, c.tipo ? NOMBRES_AVISO[c.tipo] : c.aviso_id ? "" : "Prueba del servidor"),
          h("td", { class: "estado-correo" }, h("span", { class: `pastilla ${cls}` }, h("span", { "aria-hidden": "true" }, ico + " "), txt), reintentar(c)));
      }))))
      : h("div", { class: "vacio-grande" }, h("strong", {}, "Todavía no hay correos"), h("span", {}, "Pon el correo del centro y enciende «También por correo» en un aviso, o pulsa «Correo» en un aviso de hoy.")));
}

async function bloqueComisiones() {
  if (!estado.rangoComisiones) estado.rangoComisiones = { clave: "mes", desde: rangoFacturas("mes")[0], hasta: rangoFacturas("mes")[1] };
  const rg = estado.rangoComisiones;
  const dir = esDireccion();
  const r = await api("GET", `/api/comisiones?desde=${rg.desde}&hasta=${rg.hasta}`);
  const repinta = () => { if (estado.vista === "gestion") pintaGestion(); };
  const elige = (clave) => { const [d, hh] = rangoFacturas(clave); estado.rangoComisiones = { clave, desde: d, hasta: hh }; repinta(); };
  const fechaCampo = (k) => campoFecha(null, rg[k], { etiqueta: k === "desde" ? "Desde" : "Hasta", clase: "compacta", alCambiar: (v) => { if (v) { estado.rangoComisiones = { ...rg, clave: null, [k]: v }; repinta(); } } });
  const filtros = h("div", { class: "filtros-agenda filtros-facturas" },
    h("div", { class: "chips" }, PERIODOS.map(([k, t]) =>
      h("button", { type: "button", class: `chip${rg.clave === k ? " activa" : ""}`, "aria-pressed": String(rg.clave === k), onclick: () => elige(k) }, t))),
    h("div", { class: "rango" }, fechaCampo("desde"), h("span", { class: "tenue" }, "a"), fechaCampo("hasta")));
  const suma = (k) => r.comisiones.reduce((a, x) => a + x[k], 0);
  const pct = (lista) => lista.length ? lista.map(porcentaje).join(" y ") : "—";
  const cifras = h("div", { class: "kpis kpis-comisiones" },
    [[dir ? "Comisiones del equipo" : "Tus comisiones", euros(suma("total_cent")), `${rangoFechas(rg.desde, rg.hasta)}`],
      ["Servicios vendidos", euros(suma("base_servicios_cent")), `${plural(suma("lineas_servicios"), "línea", "líneas")} con comisión`],
      ["Producto vendido", euros(suma("base_productos_cent")), `${plural(suma("lineas_productos"), "línea", "líneas")} con comisión`]].map(([e, v, d]) =>
      h("div", { class: "kpi" }, h("span", { class: "tenue" }, e), h("strong", {}, v), h("span", { class: "detalle" }, d))));
  const tabla = r.comisiones.length ? h("div", { class: "tabla-desliza" }, h("table", { class: "tabla-gestion tabla-comisiones" },
    h("thead", {}, h("tr", {}, h("th", {}, "Persona"), h("th", { class: "num" }, "Servicios"), h("th", { class: "num" }, "%"), h("th", { class: "num" }, "Comisión"),
      h("th", { class: "num" }, "Producto"), h("th", { class: "num" }, "%"), h("th", { class: "num" }, "Comisión"), h("th", { class: "num" }, "Total"), h("th", {}, ""))),
    h("tbody", {}, r.comisiones.map((x) => filaClicable({ style: colorPersona(x.persona_id) }, intenta(() => dialogoComisiones(x.persona_id, rg)),
      h("td", {}, h("span", { class: "persona-color" }, h("span", { class: "punto-persona" }), h("strong", {}, x.persona))),
      h("td", { class: "num" }, euros(x.base_servicios_cent)), h("td", { class: "num tenue" }, pct(x.porcentajes_servicios_bp)), h("td", { class: "num" }, euros(x.comision_servicios_cent)),
      h("td", { class: "num" }, euros(x.base_productos_cent)), h("td", { class: "num tenue" }, pct(x.porcentajes_productos_bp)), h("td", { class: "num" }, euros(x.comision_productos_cent)),
      h("td", { class: "num importe" }, euros(x.total_cent)), h("td", { class: "num" }, h("span", { class: "enlace pequeno" }, "Ver detalle"))))),
    r.comisiones.length > 1 ? h("tfoot", {}, h("tr", {}, h("th", {}, "Total"), h("th", { class: "num" }, euros(suma("base_servicios_cent"))), h("th", {}), h("th", { class: "num" }, euros(suma("comision_servicios_cent"))),
      h("th", { class: "num" }, euros(suma("base_productos_cent"))), h("th", {}), h("th", { class: "num" }, euros(suma("comision_productos_cent"))), h("th", { class: "num importe" }, euros(suma("total_cent"))), h("th", {}))) : null))
    : h("div", { class: "vacio-grande" }, h("strong", {}, "Sin ventas con comisión en estas fechas"), h("span", {}, "Elige otro periodo. Las comisiones salen de lo cobrado en caja con el porcentaje de cada persona."));
  return h("section", { class: "tarjeta" },
    h("div", { class: "titulo-bloque" }, h("div", {}, h("h2", {}, dir ? "Comisiones del equipo" : "Mis comisiones"),
      h("span", { class: "tenue" }, "De lo cobrado en caja, con el porcentaje que tenía cada persona al cobrar. Los tickets anulados no cuentan.")),
      !dir ? h("button", { type: "button", class: "secundario", onclick: intenta(() => dialogoComisiones(estado.yo.id, rg)) }, "Ver detalle") : null),
    filtros, cifras,
    r.sin_persona_cent ? h("p", { class: "alerta suave" }, `Hay ${euros(r.sin_persona_cent)} en servicios y bonos cobrados sin decir quién los hizo o los vendió: no dan comisión a nadie. Se dice en la caja, en «Quién lo ha hecho o vendido».`) : null,
    tabla);
}

async function dialogoComisiones(personaId, rg) {
  const d = await api("GET", `/api/comisiones/${personaId}?desde=${rg.desde}&hasta=${rg.hasta}`);
  const x = d.resumen;
  const lineas = d.lineas.length ? h("table", { class: "lineas-factura lineas-comision" },
    h("thead", {}, h("tr", {}, h("th", {}, "Fecha"), h("th", {}, "Concepto"), h("th", { class: "num" }, "Venta"), h("th", { class: "num" }, "%"), h("th", { class: "num" }, "Comisión"))),
    h("tbody", {}, d.lineas.map((l) => h("tr", {},
      h("td", { class: "nowrap" }, fecha(l.fecha.slice(0, 10))),
      h("td", {}, l.descripcion, l.cantidad > 1 ? ` × ${l.cantidad}` : "", h("span", { class: "tenue bloque pequeno" }, [l.ticket, l.cliente].filter(Boolean).join(" · "))),
      h("td", { class: "num" }, euros(l.base_cent)), h("td", { class: "num tenue" }, porcentaje(l.bp)), h("td", { class: "num" }, euros(l.comision_cent))))))
    : h("p", { class: "vacio" }, "Sin ventas con comisión en estas fechas.");
  const totales = x ? h("dl", { class: "totales-factura" },
    h("dt", {}, `Servicios (${euros(x.base_servicios_cent)})`), h("dd", {}, euros(x.comision_servicios_cent)),
    h("dt", {}, `Producto (${euros(x.base_productos_cent)})`), h("dd", {}, euros(x.comision_productos_cent)),
    h("dt", { class: "total" }, "Total comisiones"), h("dd", { class: "total" }, euros(x.total_cent))) : null;
  abreDialogo(h("article", { class: "documento-factura documento-comisiones" },
    h("div", { class: "cabecera-doc" },
      h("div", { class: "emisor" }, h("strong", {}, estado.cat.centro.nombre), estado.cat.centro.nif ? h("span", {}, "NIF " + estado.cat.centro.nif) : null),
      h("div", { class: "titulo-factura" }, h("span", { class: "tenue" }, "Liquidación de comisiones"), h("strong", {}, d.persona), h("span", {}, rangoFechas(d.desde, d.hasta)))),
    lineas, totales,
    h("p", { class: "nota-factura" }, "Cada línea muestra su comisión redondeada; el total se redondea una vez por persona, tipo y porcentaje, así que puede diferir en algún céntimo de la suma de las líneas. Documento interno, no es una nómina.")),
  h("div", { class: "acciones no-imprimir" },
    h("button", { type: "button", class: "secundario", onclick: () => window.print() }, "Imprimir o guardar como PDF"),
    h("button", { type: "button", onclick: cierraDialogo }, "Cerrar")));
}

// ---------- puesta en marcha ----------
document.addEventListener("DOMContentLoaded", () => {
  for (const b of document.querySelectorAll("#pestanas button")) b.addEventListener("click", () => { estado.presAbierto = null; muestra(b.dataset.vista); });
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
// Lo que nadie cerró hace más de una semana va plegado y al final: si no, con los meses tapaba lo de hoy.
function apartaOlvidadas(lista, hoy) { const corte = sumarDias(hoy, -7); return [lista.filter((x) => x.dia >= corte), lista.filter((x) => x.dia < corte)]; }
function plegadoOlvidadas(viejas, pinta) {
  if (!viejas.length) return null;
  const n = plural(viejas.length, "limpieza sin cerrar", "limpiezas sin cerrar");
  return h("details", { class: "bloque-plegable" }, h("summary", {}, `${n} de hace más de una semana`), h("p", { class: "tenue pequeno" }, "Si se hicieron, márcalas; si no hacían falta, el dueño o recepción pueden anularlas."),
    pinta(viejas.slice(-40).reverse()), viejas.length > 40 ? h("p", { class: "tenue pequeno" }, `Y ${viejas.length - 40} más antiguas: salen al cerrar estas.`) : null);
}
function refrescaVista() { muestra(estado.vista === "clientes" ? "agenda" : estado.vista); }
function saludo() { const h0 = new Date().getHours(); return h0 < 14 ? "Buenos días" : h0 < 21 ? "Buenas tardes" : "Buenas noches"; }
function cobrarCita(c) {
  estado.caja = [{ tipo: "servicio", ref_id: c.servicio_id, cantidad: 1, cita_id: c.id, descripcion: `${c.servicio} · cita ${c.inicio.slice(0, 10) === hoyISO() ? "de las" : `del ${fecha(c.inicio.slice(0, 10)).slice(0, 5)} a las`} ${c.inicio.slice(11, 16)}`, precio_cent: c.precio_cent }];
  estado.clienteCaja = { id: c.cliente_id, nombre: c.cliente };
  estado.datosFiscalesCaja = null; estado.pestanaCaja = "cobrar";
  muestra("caja");
}

// ---------- Hoy ----------
async function pintaHoy() {
  const r = await api("GET", "/api/hoy");
  if (tieneModulo("presupuestos")) return pintaHoyPres(r);  // B1 (D-057)
  if (r.hosteleria) return pintaHoyHosteleria(r);
  if (soloFacturas()) return pintaHoyFacturas(r);
  const ahora = new Date(); ahora.setMinutes(ahora.getMinutes() - ahora.getTimezoneOffset());
  const ya = ahora.toISOString().slice(0, 16);
  const estadoCita = (c) => c.estado === "hecha" ? ["Atendida", "ok"] : c.estado === "no_vino" ? ["No vino", "mal"]
    : c.llego_en ? [ESTADO_CITA.en_centro[0], "en"] : c.fin < ya ? ["Sin marcar", "aviso"] : c.confirmada_en ? ["Confirmada", "conf"] : ["Sin confirmar", ""];
  const kpi = (titulo, cifra, detalle, accion) => h("button", { type: "button", class: "kpi", onclick: accion || null, disabled: !accion },
    h("span", { class: "tenue" }, titulo), h("strong", {}, cifra), h("span", { class: "detalle" }, detalle));
  const filas = r.citas.map((c) => {
    const [txt, cls] = estadoCita(c);
    return h("div", { class: `fila-hoy${c.estado === "hecha" || c.estado === "no_vino" ? " pasada" : ""}`, style: colorPersona(c.persona_id) },
      h("span", { class: "hora" }, c.inicio.slice(11, 16)),
      h("button", { type: "button", class: "quien", onclick: () => abreFicha(c.cliente_id) }, h("strong", {}, quienCita(c)), h("span", { class: "tenue" }, `${c.servicio} · ${c.persona}`), c.avisos ? h("span", { class: "aviso-mini" }, c.avisos) : null,
        c.falta_consentimiento && c.estado === "pendiente" ? h("span", { class: "aviso-mini" }, `✍ Falta firmar: ${c.falta_consentimiento}`) : null),
      h("span", { class: `pastilla ${cls}` }, txt),
      h("div", { class: "acciones-fila" },
        c.estado === "pendiente" && !c.llego_en && !tieneModulo("reservas") ? h("button", { type: "button", class: "secundario pequeno", onclick: intenta(async () => { await api("POST", `/api/citas/${c.id}/llegada`); avisa(`${c.cliente} ya está en el centro.`); pintaHoy(); }) }, "Ha llegado") : null,
        !tieneModulo("presupuestos") && !tieneModulo("coches") && !tieneModulo("ordenes") && !tieneModulo("reservas") && !c.cobrada && c.estado !== "no_vino" && (c.llego_en || c.estado === "hecha") ? h("button", { type: "button", class: "pequeno", onclick: () => cobrarCita(c) }, "Cobrar") : null,
        c.cobrada ? h("span", { class: "tenue pequeno" }, "Cobrada") : null));
  });
  const avisos = [];
  for (const c of r.cumpleanos) avisos.push(h("div", { class: "aviso-hoy" }, h("span", { class: "punto morado" }), h("div", {}, h("strong", {}, `Cumpleaños de ${c.nombre}`), c.telefono ? h("a", { href: enlaceWhatsApp(c.telefono, `¡Feliz cumpleaños, ${c.nombre.split(" ")[0]}! Te deseamos un día estupendo. Un abrazo de ${estado.cat.centro.nombre}.`), target: "_blank", rel: "noopener" }, "Felicitar por WhatsApp") : null)));
  for (const c of r.consentimientos_que_faltan || []) avisos.push(h("div", { class: "aviso-hoy" }, h("span", { class: "punto ambar" }), h("div", {}, h("strong", {}, `Falta firmar «${c.falta_consentimiento}»: ${c.cliente}`),
    h("span", { class: "tenue" }, `Cita a las ${c.inicio.slice(11, 16)} · ${c.servicio}`),
    h("button", { type: "button", class: "enlace", onclick: intenta(() => firmarConsentimiento({ id: c.cliente_id, nombre: c.cliente }, c.falta_consentimiento, pintaHoy, c)) }, "Firmar ahora en la tablet"))));
  for (const x of r.libres_con_espera || []) avisos.push(h("div", { class: "aviso-hoy" }, h("span", { class: "punto ambar" }), h("div", {},
    h("strong", {}, `Plaza libre a última hora: ${x.tipo} a las ${x.inicio.slice(11, 16)}`),
    h("span", { class: "tenue" }, `${plural(x.libres, "plaza libre", "plazas libres")} y ${plural(x.espera, "persona", "personas")} en la lista de espera, que ya no sube sola. Llama a alguien de la lista.`),
    h("button", { type: "button", class: "enlace", onclick: () => dialogoClase(x.clase_id).catch((e) => avisa(e.message, true)) }, "Abrir la clase"))));
  for (const x of r.subidas_sin_avisar || []) avisos.push(h("div", { class: "aviso-hoy" }, h("span", { class: "punto azul" }), h("div", {},
    h("strong", {}, `Tiene plaza: ${x.nombre} ${x.apellidos || ""}`.trim()), h("span", { class: "tenue" }, `Subió de la lista de espera de ${x.tipo} · ${fecha(x.inicio)}`),
    x.telefono ? h("a", { href: enlaceWhatsApp(x.telefono, x.whatsapp), target: "_blank", rel: "noopener", onclick: () => { api("POST", `/api/reservas-clase/${x.id}/avisado`).then(pintaHoy).catch((e) => avisa(e.message, true)); } }, "Avisar por WhatsApp")
      : h("button", { type: "button", class: "enlace", onclick: intenta(async () => { await api("POST", `/api/reservas-clase/${x.id}/avisado`); pintaHoy(); }) }, "Ya está avisada"))));
  for (const x of r.recibos_devueltos || []) avisos.push(h("div", { class: "aviso-hoy" }, h("span", { class: "punto rojo" }), h("div", {},
    h("strong", {}, `Recibo devuelto: ${x.cliente} debe ${euros(x.debe_cent)}`),
    h("span", { class: "tenue" }, x.recibos.map((y) => `${nombreMes(y.periodo)} · ${y.motivo_texto}`).join(" · ") + (x.revisar_mandato ? " · pídele otra cuenta" : "")),
    h("span", { class: "acciones-fila" },
      x.telefono ? h("a", { href: enlaceWhatsApp(x.telefono, x.whatsapp), target: "_blank", rel: "noopener" }, "Avisar por WhatsApp") : null,
      h("button", { type: "button", class: "enlace", onclick: () => dialogoCobrarDeuda(x, pintaHoy) }, "Cobrar en recepción"),
      h("button", { type: "button", class: "enlace", onclick: () => abreFicha(x.cliente_id) }, "Ver ficha")))));
  for (const p of r.stock_bajo) avisos.push(h("div", { class: "aviso-hoy" }, h("span", { class: "punto ambar" }), h("div", {}, h("strong", {}, `Stock bajo: ${p.nombre}`), h("span", { class: "tenue" }, `Quedan ${p.stock} (mínimo ${p.stock_minimo})`))));
  for (const c of r.taller || r.reformas || r.alojamiento ? [] : r.sin_cobrar || []) avisos.push(h("div", { class: "aviso-hoy" }, h("span", { class: "punto rojo" }), h("div", {}, h("strong", {}, `Sin cobrar: ${c.cliente}`), h("button", { type: "button", class: "enlace", onclick: () => cobrarCita(c) }, `Cobrar ${euros(c.precio_cent)}`))));
  for (const c of r.taller || r.reformas || r.alojamiento ? [] : r.sin_cobrar_anteriores || []) avisos.push(h("div", { class: "aviso-hoy" }, h("span", { class: "punto rojo" }), h("div", {}, h("strong", {}, `Sin cobrar del ${fecha(c.dia).slice(0, 5)}: ${c.cliente}`),
    h("span", { class: "tenue" }, `${c.servicio} · ${euros(c.precio_cent)}`), h("button", { type: "button", class: "enlace", onclick: () => cobrarCita({ id: c.cita_id, cliente_id: c.cliente_id, cliente: c.cliente, servicio_id: c.servicio_id, servicio: c.servicio, precio_cent: c.precio_cent, inicio: c.inicio }) }, "Cobrar"))));
  if (r.copias && r.copias.aviso) avisos.unshift(h("div", { class: "aviso-hoy" }, h("span", { class: "punto ambar" }), h("div", {},
    h("strong", {}, r.copias.ultima ? `La última copia de seguridad es de ${haceCuanto(r.copias.dias)}` : "Todavía no hay ninguna copia de seguridad"),
    h("span", { class: "tenue" }, esDireccion() ? "Si el ordenador se rompe, se pierde lo que no esté copiado." : `Díselo a quien dirige ${elCentro()}.`),
    esDireccion() ? h("button", { type: "button", class: "enlace", onclick: () => { estado.pestanaGestion = "copias"; muestra("gestion"); } }, "Hacer una copia ahora") : null)));
  if (r.avisos_por_mandar && r.avisos_por_mandar.length) {
    const n = r.avisos_por_mandar.length;
    const tipos = [...new Set(r.avisos_por_mandar.map((a) => NOMBRES_AVISO[a.tipo].toLowerCase()))].join(", ");
    avisos.unshift(h("div", { class: "aviso-hoy" }, h("span", { class: "punto azul" }), h("div", {}, h("strong", {}, `${plural(n, "aviso para mandar", "avisos para mandar")}`), h("span", { class: "tenue" }, mayus(tipos)),
      h("button", { type: "button", class: "enlace", onclick: () => { estado.pestanaGestion = "avisos"; muestra("gestion"); } }, "Mandar por WhatsApp o correo"))));
  }
  if (r.recepcionista && r.recepcionista.recados) avisos.unshift(h("div", { class: "aviso-hoy" }, h("span", { class: `punto ${r.recepcionista.urgentes ? "rojo" : "azul"}` }), h("div", {},
    h("strong", {}, `${plural(r.recepcionista.recados, "recado", "recados")} del recepcionista`), h("span", { class: "tenue" }, r.recepcionista.urgentes ? `${plural(r.recepcionista.urgentes, "es urgente", "son urgentes")}` : "Esperan a una persona"),
    h("button", { type: "button", class: "enlace", onclick: vaARecepcionista("recados") }, "Verlos"))));  // C1
  if (r.taller) return pintaHoyTaller(r, filas, avisos, kpi);
  if (r.reformas) return pintaHoyObras(r, filas, avisos, kpi);
  if (r.alojamiento) return pintaHoyAlojamiento(r, filas, avisos, kpi);
  if (r.coches) return pintaHoyCoches(r, filas, avisos, kpi);
  const pendientes = r.citas.filter((c) => c.estado === "pendiente" && !c.llego_en && c.inicio >= ya).length;
  const atrasadas = (r.sin_cobrar_anteriores || []).length;
  const porCobrar = [...r.sin_cobrar, ...(r.sin_cobrar_anteriores || [])];
  pinta(
    h("div", { class: "cabecera-vista" },
      h("div", {}, h("h1", {}, `${saludo()}, ${estado.yo.nombre.split(" ")[0]}`), h("p", { class: "tenue" }, fechaLarga(r.dia))),
      h("div", { class: "acciones-cabecera" },
        h("button", { type: "button", class: "secundario", onclick: () => { estado.caja = []; estado.clienteCaja = null; estado.pestanaCaja = "cobrar"; muestra("caja"); } }, "Venta rápida"),
        h("button", { type: "button", onclick: () => dialogoCita({ inicio: `${hoyISO()}T${ya.slice(11, 13)}:00` }) }, "Nueva cita"))),
    h("div", { class: "kpis" },
      kpi("Citas de hoy", String(r.total_citas), `${plural(r.atendidas, "atendida", "atendidas")} · ${pendientes} por venir`, () => { estado.dia = r.dia; muestra("agenda"); }),
      // Sin cobros aún (de madrugada o antes de abrir), lo del último día con caja en vez de un «0 tickets» a secas.
      kpi("Cobrado hoy", euros(r.caja.cobrado_cent ?? r.caja.total_cent), !r.caja.tickets && !r.caja.cobrado_cent && r.caja_anterior
        ? `Aún sin tickets · ${r.caja_anterior.dia === sumarDias(r.dia, -1) ? "ayer" : `el ${fecha(r.caja_anterior.dia).slice(0, 5)}`}, ${euros(r.caja_anterior.total_cent)}`
        : plural(r.caja.tickets, "ticket", "tickets"), () => muestra("caja")),
      // Lo de hoy y lo atrasado juntos (idea 2 del 04/12): la tarjeta no dice «Todo al día» si queda algo de otro día.
      kpi("Por cobrar", String(porCobrar.length), porCobrar.length ? `${euros(porCobrar.reduce((s, c) => s + c.precio_cent, 0))}${atrasadas ? ` · ${plural(atrasadas, "de otro día", "de otros días")}` : ""}` : "Todo al día"),
      kpi("Próximos 7 días", String(r.citas_proximos_7_dias), r.citas_proximos_7_dias === 1 ? "cita reservada" : "citas reservadas", () => { estado.dia = sumarDias(r.dia, 1); muestra("agenda"); })),
    h("div", { class: "hoy" },
      h("div", { class: "columna-hoy" }, tarjetaClasesHoy(r), h("section", { class: "tarjeta" }, h("div", { class: "titulo-bloque" }, h("h2", {}, "Agenda de hoy"), h("button", { type: "button", class: "enlace", onclick: () => { estado.dia = r.dia; muestra("agenda"); } }, "Ver agenda completa")),
        filas.length ? h("div", { class: "lista-hoy" }, filas) : h("div", { class: "vacio-grande" }, h("strong", {}, "Hoy no hay citas"), h("span", {}, "Cuando des la primera, aparecerá aquí."), h("button", { type: "button", onclick: () => dialogoCita({ inicio: `${hoyISO()}T10:00` }) }, "Dar una cita"))),
        tarjetaVacunasMes(r.vacunas_mes, pintaHoy)),
      h("aside", {},
        h("section", { class: "tarjeta" }, h("h2", {}, "Ahora en el centro"),
          r.en_centro.length ? r.en_centro.map((c) => h("div", { class: "en-centro", style: colorPersona(c.persona_id) }, h("strong", {}, c.cliente), h("span", { class: "tenue" }, `${c.servicio} · ${c.persona} · llegó a las ${c.llego_en.slice(11, 16)}`))) : h("p", { class: "tenue" }, "Nadie esperando ahora mismo.")),
        h("section", { class: "tarjeta" }, h("h2", {}, "Avisos"), avisos.length ? avisos : h("p", { class: "tenue" }, "Todo en orden. No hay nada pendiente.")))));
}

// ---------- Hoy del taller (T14, TP1) ----------
// Coches dentro por estado, entregas de hoy, averías ocultas con la cuenta atrás de 48 horas (RD 1457/1986, art. 14.6),
// pendiente de cobrar (facturas del taller, T13) y caja (tickets y cobros de facturas). El mecánico, sin importes.
function abreOrdenHoy(t) { return intenta(() => (t.estado === "recepcion" ? pantallaRecepcion : pantallaOrden)(t.id || t.orden_id, pintaHoy)); }
function cuentaAtrasOculta(a) {
  if (a.estado !== "detectada") return h("span", { class: "pastilla aviso" }, "Esperando respuesta");
  const m = a.minutos_quedan;
  if (m < 0) return h("span", { class: "pastilla mal" }, `48 h pasadas hace ${minutosTexto(-m)}`);
  return h("span", { class: `pastilla ${m < 8 * 60 ? "mal" : "aviso"}` }, `Avisar en ${minutosTexto(m)}`);
}
function pintaHoyTaller(r, filas, avisos, kpi) {
  const t = r.taller, dinero = t.con_importes;
  const fila = (x, extra) => h("li", {}, h("button", { type: "button", class: `fila-coche-hoy${x.retraso_dias ? " con-retraso" : ""}`, onclick: abreOrdenHoy(x), "aria-label": `${x.matricula || "Sin matrícula"}, ${x.coche}, ${x.numero}` },
    placa({ matricula: x.matricula }),
    h("span", { class: "datos-coche" }, h("strong", {}, x.coche), h("span", { class: "tenue pequeno" }, [x.numero, x.cliente, x.responsable || "sin nadie"].filter(Boolean).join(" · ")),
      x.espera ? h("span", { class: "pequeno" }, `Espera: ${x.espera}`) : null),
    h("span", { class: "avisos-coche" }, extra || null, (x.avisos || []).map((a) => h("span", { class: `pastilla ${a.clase}`, title: a.detalle }, a.texto)))));
  const porEstado = h("section", { class: "tarjeta" }, h("div", { class: "titulo-bloque" }, h("h2", {}, "Coches dentro"),
    h("button", { type: "button", class: "enlace", onclick: () => { estado.subTaller = "tablero"; muestra("taller"); } }, "Ver el tablero")),
    t.total_dentro ? t.dentro.filter((c) => c.coches.length).map((c) => h("div", { class: "grupo-hoy-taller" },
      h("h3", {}, h("span", { class: `pastilla ${CLASE_ESTADO_ORDEN[c.estado]}` }, c.texto), h("span", { class: "cuenta" }, String(c.coches.length))),
      h("ul", { class: "lista-coches-hoy" }, c.coches.map((x) => fila(x)))))
      : h("div", { class: "vacio-grande" }, h("strong", {}, "No hay ningún coche en el taller"), h("span", {}, "Cuando recibas uno, saldrá aquí con su estado.")));
  const entregas = h("section", { class: "tarjeta" }, h("h2", {}, "Entregas de hoy"),
    t.entregas_hoy.length || t.entregados_hoy.length ? h("ul", { class: "lista-coches-hoy" },
      t.entregas_hoy.map((x) => fila(x, h("span", { class: `pastilla ${x.estado === "listo" ? "ok" : "aviso"}` }, x.estado === "listo" ? "Listo para entregar" : "Todavía no está listo"))),
      t.entregados_hoy.map((x) => fila(x, h("span", { class: "pastilla gris" }, "Ya entregado"))))
      : h("p", { class: "tenue" }, "Hoy no hay ninguna entrega prevista."),
    h("p", { class: "tenue pequeno" }, "La fecha prevista sale del presupuesto aceptado (RD 1457/1986, art. 14.2.f) o del resguardo (art. 14.7.1.e)."));
  const ocultas = h("section", { class: "tarjeta" }, h("h2", {}, "Averías ocultas"),
    t.ocultas.length ? h("ul", { class: "lista-coches-hoy" }, t.ocultas.map((a) => h("li", {}, h("button", { type: "button", class: `fila-coche-hoy${a.estado === "detectada" && a.minutos_quedan < 8 * 60 ? " con-retraso" : ""}`, onclick: abreOrdenHoy(a) },
      placa({ matricula: a.matricula }),
      h("span", { class: "datos-coche" }, h("strong", {}, a.descripcion), h("span", { class: "tenue pequeno" }, `${a.coche} · ${a.numero}${dinero && a.importe_cent ? ` · ${euros(a.importe_cent)}` : ""}`)),
      h("span", { class: "avisos-coche" }, cuentaAtrasOculta(a))))))
      : h("p", { class: "tenue" }, "Ninguna por avisar ni esperando respuesta."),
    h("p", { class: "tenue pequeno" }, "Se avisa al cliente con su importe en 48 horas como mucho y solo se repara con su conformidad expresa (RD 1457/1986, art. 14.6)."));
  const cobrar = dinero ? h("section", { class: "tarjeta" }, h("h2", {}, "Pendiente de cobrar"),
    t.sin_cobrar.length ? h("ul", { class: "lista-coches-hoy" }, t.sin_cobrar.map((f) => h("li", {}, h("button", { type: "button", class: "fila-coche-hoy", onclick: abreOrdenHoy({ orden_id: f.orden_id, estado: "otro" }), "aria-label": `Factura ${f.codigo} de ${f.a_nombre_de}: faltan ${euros(f.pendiente_cent)}` },
      h("span", { class: "datos-coche" }, h("strong", {}, `${euros(f.pendiente_cent)} · ${f.a_nombre_de}`), h("span", { class: "tenue pequeno" }, `${f.codigo} del ${fecha(f.fecha).slice(0, 5)} · ${f.matricula} · ${f.orden}`)),
      h("span", { class: "avisos-coche" }, h("span", { class: `pastilla ${f.para === "aseguradora" ? "en" : f.pendiente_cent < f.total_cent ? "aviso" : "gris"}` }, f.para === "aseguradora" ? "Aseguradora" : f.pendiente_cent < f.total_cent ? "Cobrada en parte" : "Sin cobrar"))))))
      : h("p", { class: "tenue" }, "Todas las facturas del taller están cobradas."),
    t.sin_cobrar.length ? h("p", { class: "tenue pequeno" }, `Clientes: ${euros(t.sin_cobrar_cliente_cent)}${t.sin_cobrar_aseguradora_cent ? ` · aseguradoras: ${euros(t.sin_cobrar_aseguradora_cent)}` : ""}. Se cobra en la orden, en «Factura».`) : null) : null;
  const caja = dinero ? h("section", { class: "tarjeta" }, h("div", { class: "titulo-bloque" }, h("h2", {}, "Caja de hoy"), h("button", { type: "button", class: "enlace", onclick: () => muestra("caja") }, "Ir a la caja")),
    h("dl", { class: "caja-hoy-taller" },
      h("dt", {}, "Facturas del taller"), h("dd", {}, `${euros(t.caja.facturas_cent)} · ${plural(t.caja.facturas_cobros, "cobro", "cobros")}`),
      h("dt", {}, "Ventas de mostrador"), h("dd", {}, `${euros(t.caja.tickets_cent)} · ${plural(t.caja.tickets, "ticket", "tickets")}`),
      FORMAS_COBRO.filter(([k]) => t.caja.por_forma[k]).map(([k, txt]) => [h("dt", { class: "tenue" }, txt), h("dd", { class: "tenue" }, euros(t.caja.por_forma[k]))])),
    t.caja.cerrada ? h("p", { class: "tenue pequeno" }, "La caja de hoy ya está cerrada.") : null) : null;
  const listos = (t.dentro.find((c) => c.estado === "listo") || { coches: [] }).coches.length;
  const kpis = [
    kpi("Coches dentro", String(t.total_dentro), t.con_retraso ? `${t.con_retraso} con retraso` : "Ninguno con retraso", () => { estado.subTaller = "tablero"; muestra("taller"); }),
    kpi("Entregas de hoy", String(t.entregas_hoy.length + t.entregados_hoy.length), `${plural(t.entregados_hoy.length, "entregado", "entregados")} · ${plural(listos, "listo", "listos")} para recoger`, () => { estado.subTaller = "tablero"; muestra("taller"); }),
    kpi("Averías ocultas", String(t.ocultas.length), t.ocultas.some((a) => a.estado === "detectada") ? "Hay que avisar al cliente (48 h)" : t.ocultas.length ? "Esperando respuesta" : "Nada pendiente", () => { estado.subTaller = "tablero"; muestra("taller"); }),
    dinero ? kpi("Cobrado hoy", euros(t.caja.total_cent), `${plural(t.caja.facturas_cobros, "factura", "facturas")} y ${plural(t.caja.tickets, "ticket", "tickets")}`, () => muestra("caja"))
      : kpi("Citas de hoy", String(r.total_citas), `${plural(r.atendidas, "hecha", "hechas")}`, () => { estado.dia = r.dia; muestra("agenda"); }),
  ];
  pinta(
    h("div", { class: "cabecera-vista" },
      h("div", {}, h("h1", {}, `${saludo()}, ${estado.yo.nombre.split(" ")[0]}`), h("p", { class: "tenue" }, fechaLarga(r.dia))),
      h("div", { class: "acciones-cabecera" },
        esGestion() ? h("button", { type: "button", class: "secundario", onclick: () => { estado.caja = []; estado.clienteCaja = null; estado.pestanaCaja = "cobrar"; muestra("caja"); } }, "Venta de mostrador") : null,
        h("button", { type: "button", onclick: () => { estado.subTaller = "tablero"; muestra("taller"); } }, "Ir al taller"))),
    h("div", { class: "kpis" }, kpis),
    h("div", { class: "hoy" },
      h("div", { class: "columna-hoy" }, porEstado, ocultas,
        h("section", { class: "tarjeta" }, h("div", { class: "titulo-bloque" }, h("h2", {}, "Agenda de hoy"), h("button", { type: "button", class: "enlace", onclick: () => { estado.dia = r.dia; muestra("agenda"); } }, "Ver agenda completa")),
          filas.length ? h("div", { class: "lista-hoy" }, filas) : h("p", { class: "tenue" }, "Hoy no hay nada reservado en la agenda."))),
      h("aside", {}, entregas, cobrar, caja,
        h("section", { class: "tarjeta" }, h("h2", {}, "Avisos"), avisos.length ? avisos : h("p", { class: "tenue" }, "Todo en orden. No hay nada pendiente.")))));
}

// ---------- «Hoy» de la empresa de reformas (R9, RP1) ----------
// Obras por estado, partes de hoy y los que faltan, certificaciones por emitir este mes, obras con desvío, pendiente de
// cobrar y caja. El jefe de obra lo ve sin importes de facturas ni de cobros (sin esas cuatro tarjetas): sus obras,
// primero y marcadas.
function pintaHoyObras(r, filas, avisos, kpi) {
  const t = r.reformas, dinero = t.con_importes;
  const abre = (id) => () => dialogoFichaObra(id, pintaHoy).catch((e) => avisa(e.message, true));
  const filaObra = (o, extra) => h("li", {}, h("button", { type: "button", class: `fila-coche-hoy fila-obra-hoy${o.retrasada ? " con-retraso" : ""}`, onclick: abre(o.id), "aria-label": `${o.numero}, ${o.nombre}` },
    h("span", { class: "datos-coche" }, h("strong", {}, o.nombre), h("span", { class: "tenue pequeno" }, [o.numero, o.cliente, lugarObra(o), o.jefe || "sin jefe de obra"].filter(Boolean).join(" · "))),
    h("span", { class: "avisos-coche" }, o.mia ? h("span", { class: "pastilla conf" }, "Tuya") : null, o.retrasada ? h("span", { class: "pastilla mal", title: `Fin previsto el ${fecha(o.fin_previsto)}` }, "Retrasada") : null, extra || null)));
  const porEstado = h("section", { class: "tarjeta" }, h("div", { class: "titulo-bloque" }, h("h2", {}, "Obras abiertas"),
    h("button", { type: "button", class: "enlace", onclick: () => { estado.subObras = "obras"; muestra("obras"); } }, "Ver todas las obras")),
    t.total_abiertas ? t.por_estado.filter((g) => g.obras.length).map((g) => h("div", { class: "grupo-hoy-taller" },
      h("h3", {}, h("span", { class: `pastilla ${clasePastillaObra(g.estado)}` }, g.texto), h("span", { class: "cuenta" }, String(g.obras.length))),
      h("ul", { class: "lista-coches-hoy" }, g.obras.map((o) => filaObra(o)))))
      : h("div", { class: "vacio-grande" }, h("strong", {}, "No hay ninguna obra abierta"), h("span", {}, esGestion() ? "Da de alta la primera en «Obras»." : "Cuando la oficina dé de alta una obra, sale aquí.")));
  const p = t.partes;
  const filaParte = (x) => h("li", {}, h("button", { type: "button", class: "fila-coche-hoy fila-obra-hoy", onclick: abre(x.obra_id), "aria-label": `Parte de ${x.obra_nombre}` },
    h("span", { class: "datos-coche" }, h("strong", {}, x.obra_nombre), h("span", { class: "tenue pequeno" }, [x.fecha !== r.dia ? `del ${fecha(x.fecha).slice(0, 5)}` : null, x.trabajo, x.horas_texto, x.fotos ? plural(x.fotos, "foto", "fotos") : null, x.hecho_por].filter(Boolean).join(" · ")),
      x.incidencias ? h("span", { class: "aviso-mini" }, x.incidencias) : null),
    h("span", { class: "avisos-coche" }, x.mia ? h("span", { class: "pastilla conf" }, "Tuya") : null,
      h("span", { class: `pastilla ${x.estado === "cerrado" ? "ok" : "aviso"}` }, x.estado === "cerrado" ? (x.firmado ? "Firmado" : "Cerrado sin firma") : "Abierto"))));
  const partes = h("section", { class: "tarjeta" }, h("h2", {}, "Partes de hoy"),
    p.hoy.length ? h("ul", { class: "lista-coches-hoy" }, p.hoy.map(filaParte)) : h("p", { class: "tenue" }, "Todavía no hay ningún parte de hoy."),
    p.faltan.length ? [h("h3", { class: "subtitulo-hoy" }, `Falta el parte de hoy (${p.faltan.length})`), h("ul", { class: "lista-coches-hoy" }, p.faltan.map((o) => filaObra(o, h("span", { class: "pastilla aviso" }, "Sin parte"))))] : null,
    p.abiertos_antes.length ? [h("h3", { class: "subtitulo-hoy" }, "Abiertos de otros días"), h("ul", { class: "lista-coches-hoy" }, p.abiertos_antes.map(filaParte))] : null,
    h("p", { class: "tenue pequeno" }, "El parte se hace en la ficha de la obra, en «Partes»: horas, fotos y la firma del cliente en la tablet."));
  const certificar = dinero ? h("section", { class: "tarjeta" }, h("h2", {}, "Certificaciones por emitir este mes"),
    t.por_certificar.length ? h("ul", { class: "lista-coches-hoy" }, t.por_certificar.map((c) => h("li", {}, h("button", { type: "button", class: "fila-coche-hoy fila-obra-hoy", onclick: abre(c.obra_id), "aria-label": `Certificar ${c.nombre}` },
      h("span", { class: "datos-coche" }, h("strong", {}, c.nombre), h("span", { class: "tenue pequeno" }, `${c.numero} · certificado ${c.pct} % (${euros(c.certificado_cent)} de ${euros(c.presupuestado_cent)}) · ${c.ultima_hasta ? `la última llega al ${fecha(c.ultima_hasta)}` : "sin certificar todavía"}`)),
      h("span", { class: "avisos-coche" }, c.inversion_sp ? h("span", { class: "pastilla en", title: "Ley 37/1992, art. 84.Uno.2.º f" }, "Sin cuota (ISP)") : null, h("span", { class: "pastilla gris" }, `Faltan ${euros(c.falta_cent)}`))))))
      : h("p", { class: "tenue" }, "Todas las obras que se pueden certificar tienen ya su certificación de este mes."),
    h("p", { class: "tenue pequeno" }, "Es un recordatorio: lo que se certifica lo decides con lo ejecutado, en la ficha de la obra.")) : null;
  const desvios = dinero && t.desvios.length ? h("section", { class: "tarjeta alerta-desvio", "aria-label": "Obras con desvío de coste" }, h("h2", {}, t.desvios.length === 1 ? "Una obra se está desviando" : `${t.desvios.length} obras se están desviando`),
    h("ul", {}, t.desvios.map((d) => h("li", {}, h("button", { type: "button", class: "enlace", onclick: intenta(() => dialogoCosteObra(d.obra_id, pintaHoy)) }, h("strong", {}, d.nombre)), ` · ${d.avisos[0]}`)))) : null;
  const cobrar = dinero ? h("section", { class: "tarjeta" }, h("h2", {}, "Pendiente de cobrar"),
    t.sin_cobrar.length ? h("ul", { class: "lista-coches-hoy" }, t.sin_cobrar.map((f) => h("li", {}, h("button", { type: "button", class: "fila-coche-hoy fila-obra-hoy", onclick: abre(f.obra_id), "aria-label": `Factura ${f.factura} de ${f.cliente}: faltan ${euros(f.pendiente_cent)}` },
      h("span", { class: "datos-coche" }, h("strong", {}, `${euros(f.pendiente_cent)} · ${f.cliente}`), h("span", { class: "tenue pequeno" }, `${f.factura} del ${fecha(f.fecha).slice(0, 5)} · ${f.obra_nombre} · ${f.iva_texto}`),
        f.nota ? h("span", { class: "pequeno tenue" }, f.nota) : null),
      h("span", { class: "avisos-coche" }, h("span", { class: `pastilla ${f.dias > 30 ? "mal" : f.cobrado_cent ? "aviso" : "gris"}` }, f.cobrado_cent ? "Cobrada en parte" : `Hace ${plural(f.dias, "día", "días")}`))))))
      : h("p", { class: "tenue" }, "Todas las certificaciones están cobradas."),
    t.sin_cobrar.length ? h("p", { class: "tenue pequeno" }, `En total, ${euros(t.sin_cobrar_cent)}. Se cobra en la ficha de la obra, en «Certificaciones».`) : null) : null;
  const caja = dinero ? h("section", { class: "tarjeta" }, h("div", { class: "titulo-bloque" }, h("h2", {}, "Caja de hoy"), h("button", { type: "button", class: "enlace", onclick: () => muestra("caja") }, "Ir a la caja")),
    h("dl", { class: "caja-hoy-taller" },
      h("dt", {}, "Certificaciones cobradas"), h("dd", {}, `${euros(t.caja.obras_cent)} · ${plural(t.caja.cobros, "cobro", "cobros")}`),
      Object.entries(t.caja.por_forma).filter(([, v]) => v).map(([k, v]) => [h("dt", { class: "tenue" }, (FORMAS_COBRO.find(([x]) => x === k) || [k, k === "cheque" ? "Cheque nominativo" : k])[1]), h("dd", { class: "tenue" }, euros(v))])),
    t.caja.cerrada ? h("p", { class: "tenue pequeno" }, "La caja de hoy ya está cerrada.") : null) : null;
  const kpis = [
    kpi("Obras en obra", String(t.en_obra), t.retrasadas ? `${plural(t.retrasadas, "abierta retrasada", "abiertas retrasadas")}` : "Ninguna retrasada", () => { estado.subObras = "obras"; muestra("obras"); }),
    kpi("Partes de hoy", String(p.hoy.length), p.faltan.length ? `Faltan ${p.faltan.length}` : "No falta ninguno"),
    dinero ? kpi("Por certificar este mes", String(t.por_certificar.length), t.por_certificar.length ? euros(t.por_certificar.reduce((a, c) => a + c.falta_cent, 0)) + " sin certificar" : "Al día")
      : kpi("Abiertos de otros días", String(p.abiertos_antes.length), p.abiertos_antes.length ? "Ciérralos con la firma" : "Ninguno"),
    dinero ? kpi("Pendiente de cobrar", euros(t.sin_cobrar_cent), plural(t.sin_cobrar.length, "factura", "facturas"))
      : kpi("Tus visitas de hoy", String(r.total_citas), `${plural(r.atendidas, "hecha", "hechas")}`, () => { estado.dia = r.dia; muestra("agenda"); }),  // R11 (F3 y F7): solo las suyas
  ];
  pinta(
    h("div", { class: "cabecera-vista" },
      h("div", {}, h("h1", {}, `${saludo()}, ${estado.yo.nombre.split(" ")[0]}`), h("p", { class: "tenue" }, fechaLarga(r.dia))),
      h("div", { class: "acciones-cabecera" },
        h("button", { type: "button", onclick: () => { estado.subObras = "obras"; muestra("obras"); } }, "Ir a las obras"))),
    h("div", { class: "kpis" }, kpis),
    desvios,
    h("div", { class: "hoy" },
      h("div", { class: "columna-hoy" }, porEstado, partes,
        h("section", { class: "tarjeta" }, h("div", { class: "titulo-bloque" }, h("h2", {}, "Agenda de hoy"), h("button", { type: "button", class: "enlace", onclick: () => { estado.dia = r.dia; muestra("agenda"); } }, "Ver agenda completa")),
          filas.length ? h("div", { class: "lista-hoy" }, filas) : h("p", { class: "tenue" }, "Hoy no hay visitas en la agenda."))),
      h("aside", {}, certificar, cobrar, caja,
        h("section", { class: "tarjeta" }, h("h2", {}, "Avisos"), avisos.length ? avisos : h("p", { class: "tenue" }, "Todo en orden. No hay nada pendiente.")))));
}

// ---------- «Hoy» del alojamiento (A9, AP1) ----------
// Llegadas y salidas de hoy por unidad, cómo está cada unidad, limpiezas por hacer, lo que hay que comunicar a Interior
// (RD 933/2021, art. 6.3), partes incompletos (anexo I), firmas que faltan (art. 4.2), solapes con las plataformas,
// ocupación y lo vendido del mes. El dueño, además, los partes que se proponen bloquear (art. 5.3). Limpieza ve la
// unidad, no los viajeros: ni nombres, ni reservas, ni importes, ni partes (AL15). Nada se envía solo.
function pintaHoyAlojamiento(r, filas, avisos, kpi) {
  const t = r.alojamiento, gestion = t.con_huespedes;
  const recarga = () => { if (estado.vista === "hoy") pintaHoy().catch((e) => avisa(e.message, true)); };
  const irA = (sub) => () => { estado.subReservas = sub; muestra("reservas"); };
  const horaDe = (x) => h("span", { class: "hora" }, x.hora);
  const pastillaUnidad = (e) => e ? h("span", { class: `pastilla ${claseLimpieza(e)}` }, { lista: "Unidad lista", ocupada: "Aún ocupada", sucia: "Sin limpiar", limpiando: "Limpiando" }[e]) : null;
  const filaLlegada = (x) => h("li", {}, h("button", { type: "button", class: "fila-coche-hoy fila-aloj-hoy", disabled: !gestion, onclick: gestion ? () => dialogoParte(x.reserva_id, recarga).catch((e) => avisa(e.message, true)) : null, "aria-label": `Llegada a ${x.unidad} a las ${x.hora}` },
    horaDe(x),
    h("span", { class: "datos-coche" }, h("strong", {}, x.unidad),
      h("span", { class: "tenue pequeno" }, gestion ? [x.titular, x.numero, x.origen_texto, plural(x.personas, "persona", "personas"), plural(x.noches, "noche", "noches")].join(" · ") : `Preparar para ${plural(x.personas, "persona", "personas")}`),
      gestion && x.faltan ? h("span", { class: "aviso-mini" }, mayus(textoFaltanParte(x.faltan, x.primera_falta))) : null),
    h("span", { class: "avisos-coche" },
      pastillaUnidad(x.unidad_estado),
      gestion ? (x.faltan ? h("span", { class: "pastilla en" }, "Parte incompleto") : h("span", { class: "pastilla ok" }, "Parte completo")) : null,
      gestion && x.firmas_pendientes ? h("span", { class: "pastilla aviso", title: "RD 933/2021, art. 4.2" }, `Faltan ${plural(x.firmas_pendientes, "firma", "firmas")}`) : null,
      gestion && x.llegada_apuntada ? h("span", { class: "pastilla conf" }, "Han llegado") : null)));
  const filaSalida = (x) => h("li", {}, h("button", { type: "button", class: "fila-coche-hoy fila-aloj-hoy", disabled: !(gestion || (x.limpieza && x.limpieza.id)),
    onclick: gestion ? () => dialogoFichaReserva(x.reserva_id, recarga).catch((e) => avisa(e.message, true)) : x.limpieza && x.limpieza.id ? () => dialogoLimpieza(x.limpieza.id, recarga).catch((e) => avisa(e.message, true)) : null, "aria-label": `Salida de ${x.unidad} a las ${x.hora}` },
    horaDe(x),
    h("span", { class: "datos-coche" }, h("strong", {}, x.unidad),
      h("span", { class: "tenue pequeno" }, gestion ? [x.titular, x.numero, x.origen_texto].join(" · ") : "Salida"),
      x.limpieza && gestion ? h("span", { class: "tenue pequeno" }, `Limpieza: ${x.limpieza.persona || "sin asignar"}`) : null),
    h("span", { class: "avisos-coche" },
      x.limpieza ? h("span", { class: `pastilla ${claseLimpieza(x.limpieza.estado)}` }, `Limpieza ${x.limpieza.estado_texto.toLowerCase()}`) : null,
      !gestion && x.limpieza && x.limpieza.mia ? h("span", { class: "pastilla conf" }, "Tuya") : null,
      !gestion && x.limpieza && x.limpieza.libre ? h("span", { class: "pastilla gris" }, "Libre") : null,
      gestion ? (x.factura ? h("span", { class: "pastilla ok" }, `Factura ${x.factura}`) : h("span", { class: "pastilla gris" }, "Sin factura")) : null)));
  const llegadas = h("section", { class: "tarjeta" }, h("div", { class: "titulo-bloque" }, h("h2", {}, "Llegadas de hoy"),
    gestion ? h("button", { type: "button", class: "enlace", onclick: irA("calendario") }, "Ver el calendario") : null),
    t.llegadas.length ? h("ul", { class: "lista-coches-hoy" }, t.llegadas.map(filaLlegada)) : h("p", { class: "tenue" }, "Hoy no llega nadie."),
    gestion ? h("p", { class: "tenue pequeno" }, "Toca una llegada para abrir su parte: rellenar, firmar en la tablet (art. 4.2) y apuntar que han llegado (empieza el plazo de 24 horas del art. 6.3 b).") : null);
  const salidas = h("section", { class: "tarjeta" }, h("h2", {}, "Salidas de hoy"),
    t.salidas.length ? h("ul", { class: "lista-coches-hoy" }, t.salidas.map(filaSalida)) : h("p", { class: "tenue" }, "Hoy no sale nadie."));
  const unidades = h("section", { class: "tarjeta" }, h("h2", {}, "Cómo están las unidades"),
    h("ul", { class: "estado-unidades" }, t.unidades.map((u) => h("li", {}, h("strong", {}, u.unidad), " ", h("span", { class: `pastilla ${claseLimpieza(u.estado)}` }, u.estado_texto),
      u.siguiente_llegada ? h("span", { class: "tenue pequeno bloque" }, `Siguiente llegada: ${u.siguiente_llegada.dia === r.dia ? "hoy" : fecha(u.siguiente_llegada.dia)} a las ${u.siguiente_llegada.hora}`) : null,
      u.aviso ? h("span", { class: "pequeno bloque aviso-mini" }, u.aviso) : null))));
  const [deAhora, olvidadas] = apartaOlvidadas(t.limpiezas, r.dia);
  const listaLimpiezas = (ls) => h("ul", { class: "lista-coches-hoy" }, ls.map((l) => h("li", {}, h("button", { type: "button", class: `fila-coche-hoy fila-obra-hoy${l.llega_hoy ? " con-retraso" : ""}`, onclick: () => dialogoLimpieza(l.id, recarga).catch((e) => avisa(e.message, true)), "aria-label": `Limpieza de ${l.unidad}` },
      h("span", { class: "datos-coche" }, h("strong", {}, l.unidad),
        h("span", { class: "tenue pequeno" }, [l.dia < r.dia ? `atrasada, del ${fecha(l.dia).slice(0, 5)}` : null, l.sale_a_las ? `salen a las ${l.sale_a_las}` : null, gestion ? l.persona || "sin asignar" : l.persona_id ? null : "libre: puedes quedártela", `${l.hechos} de ${l.puntos.length} hechos`].filter(Boolean).join(" · ")),
        l.siguiente_llegada && l.llega_hoy ? h("span", { class: "aviso-mini" }, `Llegan hoy a las ${l.siguiente_llegada.hora}${l.siguiente_llegada.personas ? ` · para ${plural(l.siguiente_llegada.personas, "persona", "personas")}` : ""}`) : null),
      h("span", { class: "avisos-coche" }, h("span", { class: `pastilla ${claseLimpieza(l.estado)}` }, l.estado_texto))))));
  const limpiezas = h("section", { class: "tarjeta" }, h("div", { class: "titulo-bloque" }, h("h2", {}, gestion ? "Limpiezas por hacer" : "Tus limpiezas de hoy"),
    h("button", { type: "button", class: "enlace", onclick: () => muestra("limpiezas") }, gestion ? "Ver las de la semana" : "Ver la semana")),
    deAhora.length ? listaLimpiezas(deAhora)
      : h("p", { class: "tenue" }, gestion ? "No queda ninguna limpieza para hoy." : "No tienes nada para hoy."),
    plegadoOlvidadas(olvidadas, listaLimpiezas));
  const firmas = gestion && t.firmas.length ? h("section", { class: "tarjeta" }, h("h2", {}, "Firmas que faltan"),
    h("ul", { class: "lista-visitas" }, t.firmas.map((x) => h("li", {}, h("button", { type: "button", class: "enlace", onclick: () => dialogoParte(x.reserva_id, recarga).catch((e) => avisa(e.message, true)) }, h("strong", {}, x.numero)), ` · ${plural(x.firmas, "viajero sin firmar", "viajeros sin firmar")}`))),
    h("p", { class: "tenue pequeno" }, "Estancias de hoy con el parte completo y sin firmar: firma toda persona mayor de 14 años (RD 933/2021, art. 4.2).")) : null;
  const sinFactura = gestion && t.sin_factura.length ? h("section", { class: "tarjeta" }, h("h2", {}, `Salidas de los últimos ${t.sin_factura_dias} días sin factura`),
    h("ul", { class: "lista-coches-hoy" }, t.sin_factura.slice(0, 4).map((x) => h("li", {}, h("button", { type: "button", class: "fila-coche-hoy fila-obra-hoy", onclick: () => dialogoFacturaEstancia(x.reserva_id, recarga).catch((e) => avisa(e.message, true)), "aria-label": `Facturar ${x.numero}` },
      h("span", { class: "datos-coche" }, h("strong", {}, `${euros(x.precio_cent)} · ${x.titular}`), h("span", { class: "tenue pequeno" }, `${x.numero} · ${x.unidad} · salió el ${fecha(x.salida).slice(0, 5)}`)),
      h("span", { class: "avisos-coche" }, h("span", { class: "pastilla gris" }, "Sin factura")))))),
    t.sin_factura.length > 4 ? h("p", { class: "pequeno" }, `Y ${plural(t.sin_factura.length - 4, "más", "más")}: ${euros(t.sin_factura.reduce((a, x) => a + x.precio_cent, 0))} en total, en ${plural(t.sin_factura.length, "estancia", "estancias")}. Se facturan en la ficha de cada reserva.`) : null,
    h("p", { class: "tenue pequeno" }, "Es un recordatorio. Si la factura la emite otro (por ejemplo, la plataforma), lo dice tu asesor (pregunta 20.e).")) : null;
  const otros = [];
  if (t.conservacion) otros.push(h("li", {}, h("button", { type: "button", class: "enlace", onclick: irA("conservacion") }, h("strong", {}, `${plural(t.conservacion, "parte pasó", "partes pasaron")} su plazo de conservación`)), " · se propone bloquearlos; lo confirmas tú (RD 933/2021, art. 5.3)."));
  if (gestion && t.resenas) otros.push(h("li", {}, h("button", { type: "button", class: "enlace", onclick: () => muestra("limpiezas") }, h("strong", {}, `${plural(t.resenas, "reseña preparada", "reseñas preparadas")}`)), " · se mandan a mano desde tu teléfono; el programa no envía nada."));
  const m = t.mes, pct = m.noches_posibles ? Math.round(100 * m.noches_ocupadas / m.noches_posibles) : 0;
  const nombreDelMes = MESES[Number(m.mes.slice(5, 7)) - 1];
  const kpis = [
    kpi("Llegadas hoy", String(t.llegadas.length), gestion ? (t.llegadas.filter((x) => x.faltan).length ? `${plural(t.llegadas.filter((x) => x.faltan).length, "con el parte incompleto", "con el parte incompleto")}` : t.llegadas.length ? "Partes completos" : "Nadie") : `${t.llegadas.reduce((a, x) => a + x.personas, 0)} personas`, gestion ? irA("calendario") : null),
    kpi("Salidas hoy", String(t.salidas.length), `${plural(t.salidas.filter((x) => x.limpieza && x.limpieza.estado === "hecha").length, "limpia", "limpias")}`, () => muestra("limpiezas")),
    gestion ? kpi("Partes a Interior", String(t.comunicar.vencidos + t.comunicar.pendientes), t.comunicar.vencidos ? `${plural(t.comunicar.vencidos, "vencido", "vencidos")} (art. 6.3)` : t.comunicar.pendientes ? "Dentro de las 24 horas" : "Al día", irA("calendario"))
      : kpi("Limpiezas", String(deAhora.length), deAhora.some((l) => l.llega_hoy) ? "Alguna con llegada hoy" : "Para hoy", () => muestra("limpiezas")),
    gestion ? kpi(`Ocupación de ${nombreDelMes}`, `${pct} %`, `${euros(m.vendido_cent)} vendidos · ${t.ocupadas_esta_noche} de ${t.total_unidades} esta noche`, irA("calendario"))
      : kpi("Ocupadas esta noche", `${t.ocupadas_esta_noche} de ${t.total_unidades}`, `${t.unidades.filter((u) => u.estado === "lista").length} listas ahora`),
  ];
  pinta(
    h("div", { class: "cabecera-vista" },
      h("div", {}, h("h1", {}, `${saludo()}, ${estado.yo.nombre.split(" ")[0]}`), h("p", { class: "tenue" }, fechaLarga(r.dia))),
      h("div", { class: "acciones-cabecera" },
        gestion ? h("button", { type: "button", onclick: irA("calendario") }, "Ir a las reservas") : h("button", { type: "button", onclick: () => muestra("limpiezas") }, "Mis limpiezas"))),
    // Alojamientos (A5, AL10): lo que vence de las comunicaciones a Interior (art. 6.3), partes incompletos y solapes.
    tieneModulo("reservas") && esGestion() ? bloqueAvisosAlojamiento(recarga) : null,
    h("div", { class: "kpis" }, kpis),
    h("div", { class: "hoy" },
      h("div", { class: "columna-hoy" }, llegadas, salidas, limpiezas,
        gestion && filas.length ? h("section", { class: "tarjeta" }, h("div", { class: "titulo-bloque" }, h("h2", {}, "Agenda de hoy"), h("button", { type: "button", class: "enlace", onclick: () => { estado.dia = r.dia; muestra("agenda"); } }, "Ver agenda completa")), h("div", { class: "lista-hoy" }, filas)) : null),
      h("aside", {}, unidades, firmas, sinFactura,
        h("section", { class: "tarjeta" }, h("h2", {}, "Avisos"), otros.length ? h("ul", { class: "lista-visitas" }, otros) : null, avisos.length ? avisos : null,
          !otros.length && !avisos.length ? h("p", { class: "tenue" }, "Todo en orden. No hay nada pendiente.") : null))));
}

// ---------- clases (fit, F1: FT1 y FT2) ----------
// Semana de clases con sus plazas y su lista de espera; la clase se abre en una ventana con las reservas, la lista
// de espera y el pase de asistencia (botones grandes, para la tablet del monitor). El horario lo cambia dirección.
const MESES_CORTOS = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"];
function diaCorto(iso) { const d = new Date(iso.slice(0, 10) + "T12:00"); return `${d.toLocaleDateString("es-ES", { weekday: "long" })} ${d.getDate()}`; }
function cuandoClase(c) { return `${fechaLarga(c.inicio.slice(0, 10))} · ${c.inicio.slice(11, 16)}–${c.fin.slice(11, 16)}`; }
function pastillaClase(c) {
  if (c.estado === "anulada") return h("span", { class: "pastilla mal" }, "Anulada");
  if (c.estado === "terminada") return h("span", { class: "pastilla gris" }, c.vinieron ? `Vinieron ${c.vinieron}` : "Terminada");
  if (c.cierre) return h("span", { class: "pastilla mal", title: c.cierre }, "Día cerrado");
  if (c.espera) return h("span", { class: "pastilla aviso" }, `+${c.espera} en espera`);
  if (c.estado === "llena") return h("span", { class: "pastilla aviso" }, "Llena");
  return h("span", { class: "pastilla conf" }, c.libres === 1 ? "1 libre" : `${c.libres} libres`);
}

async function pintaClases() {
  if (!estado.semanaClases) estado.semanaClases = hoyISO();
  const monitor = estado.yo.rol === "profesional";
  const mias = monitor && estado.clasesMias !== false;
  const r = await api("GET", `/api/clases?desde=${estado.semanaClases}${mias ? "&mias=true" : ""}`);
  const dias = Array.from({ length: 7 }, (_, i) => sumarDias(r.desde, i)).filter((d, i) => i < 6 || r.clases.some((c) => c.inicio.startsWith(d)));
  const hoy = hoyISO();
  const tarjeta = (c) => h("button", { type: "button", class: `clase-tarjeta ${c.estado}`, onclick: () => dialogoClase(c.id), "aria-label": `${c.tipo} a las ${c.inicio.slice(11, 16)}, ${c.reservadas} de ${c.plazas} plazas` },
    h("span", { class: "hora" }, `${c.inicio.slice(11, 16)}–${c.fin.slice(11, 16)}`),
    h("strong", {}, c.tipo),
    h("span", { class: "tenue pequeno" }, `${c.sala} · ${c.monitor}`),
    h("span", { class: "ocupacion", "aria-hidden": "true" }, h("span", { style: `width:${Math.round(100 * Math.min(1, c.reservadas / c.plazas))}%` })),
    h("span", { class: "fila-clase-pie" }, h("span", {}, `${c.reservadas}/${c.plazas}`), pastillaClase(c)),
    c.sin_avisar ? h("span", { class: "aviso-mini" }, `● ${plural(c.sin_avisar, "subió de la lista: avisar", "subieron de la lista: avisar")}`) : null);
  const columnas = dias.map((d) => {
    const del = r.clases.filter((c) => c.inicio.startsWith(d));
    return h("div", { class: `dia-clases${d === hoy ? " es-hoy" : ""}` }, h("h3", {}, d === hoy ? `Hoy · ${diaCorto(d)}` : diaCorto(d)),
      del.length ? del.map(tarjeta) : h("p", { class: "tenue pequeno" }, "Sin clases"));
  });
  const a = new Date(r.desde + "T12:00"); const b = new Date(r.hasta + "T12:00");
  const titulo = `Semana del ${a.getDate()} ${MESES_CORTOS[a.getMonth()]} al ${b.getDate()} ${MESES_CORTOS[b.getMonth()]}`;
  const mover = (n) => { estado.semanaClases = sumarDias(r.desde, n); pintaClases(); };
  pinta(h("div", { class: "cabecera-vista" },
    h("div", {}, h("h1", {}, "Clases"), h("p", { class: "tenue" }, `${titulo} · ${plural(r.clases.filter((c) => c.estado !== "anulada").length, "clase", "clases")}, ${r.clases.reduce((s, c) => s + (c.estado === "anulada" ? 0 : c.reservadas), 0)} reservas`)),
    h("div", { class: "acciones-cabecera" },
      h("button", { type: "button", class: "secundario", "aria-label": "Semana anterior", onclick: () => mover(-7) }, "‹"),
      h("button", { type: "button", class: "secundario", onclick: () => { estado.semanaClases = hoyISO(); pintaClases(); } }, "Esta semana"),
      h("button", { type: "button", class: "secundario", "aria-label": "Semana siguiente", onclick: () => mover(7) }, "›"),
      monitor ? h("button", { type: "button", class: "secundario", onclick: () => { estado.clasesMias = !mias; pintaClases(); } }, mias ? "Ver todas las clases" : "Solo mis clases") : null,
      esDireccion() ? h("button", { type: "button", onclick: () => dialogoHorario() }, "Horario semanal") : null)),
    r.clases.length ? h("div", { class: "tarjeta" }, h("div", { class: "semana-clases", style: `--dias:${dias.length}` }, columnas))
      : h("div", { class: "tarjeta vacio-grande" }, h("strong", {}, mias ? "Esta semana no das ninguna clase" : "No hay clases esta semana"),
        h("span", {}, esDireccion() ? "Pon el horario semanal: cada clase con su sala, su monitor y sus plazas, y se repite sola cada semana." : "Cuando dirección ponga el horario, las clases saldrán aquí."),
        esDireccion() ? h("button", { type: "button", onclick: () => dialogoHorario() }, "Poner el horario") : null));
}

async function dialogoClase(id) {
  const c = await api("GET", `/api/clases/${id}`);
  const recarga = async () => { if (document.getElementById("dialogo").open) await dialogoClase(id); if (estado.vista === "clases") pintaClases(); else if (estado.vista === "hoy") pintaHoy(); };
  const avisarSubida = (rv) => rv.subio && !rv.avisado ? h("span", { class: "subio" }, h("span", { class: "pastilla aviso" }, "Subió de la lista"),
    rv.telefono ? h("a", { class: "boton whatsapp pequeno", href: enlaceWhatsApp(rv.telefono, rv.whatsapp), target: "_blank", rel: "noopener", onclick: () => { api("POST", `/api/reservas-clase/${rv.id}/avisado`).then(recarga).catch((e) => avisa(e.message, true)); } }, "Avisar por WhatsApp") : h("span", { class: "tenue pequeno" }, "Sin teléfono: avisa por otra vía")) : null;
  const marca = (rv, valor) => intenta(async () => {
    await api("POST", `/api/reservas-clase/${rv.id}/asistencia`, { asistencia: rv.asistencia === valor ? null : valor });
    await recarga();
  });
  const quitar = (rv, espera) => intenta(async () => {
    if (!await confirma(espera ? `¿Sacar a ${rv.cliente} de la lista de espera?` : `¿Quitar la reserva de ${rv.cliente}?`,
      espera ? ["Deja de estar en la lista de espera de esta clase."] : ["Su plaza queda libre.", c.espera && c.lista_sube_sola ? "La primera persona de la lista de espera sube sola y te saldrá para avisarla." : c.espera ? "Falta menos de una hora: la lista ya no sube sola. La plaza queda libre para quien la coja." : "Si alguien la reserva después, la tendrá."], espera ? "Sacar de la lista" : "Quitar la reserva", true)) return dialogoClase(id);
    const r = await api("POST", `/api/reservas-clase/${rv.id}/anular`);
    avisa(r.subidos.length ? `Reserva quitada. ${r.subidos.map((x) => x.nombre).join(", ")} sube de la lista de espera: avísala.` : "Reserva quitada.", r.subidos.length ? "atencion" : false);
    await dialogoClase(id); if (estado.vista === "clases") pintaClases();
  });
  const fila = (rv) => h("li", {},
    h("div", { class: "quien" }, h("button", { type: "button", class: "enlace", onclick: () => { cierraDialogo(); abreFicha(rv.cliente_id); } }, rv.cliente),
      rv.limitaciones ? h("span", { class: "aviso-mini" }, `⚠ ${rv.limitaciones}`) : null,
      h("span", { class: "tenue pequeno" }, rv.origen === "socio" ? "Reservó desde su móvil" : "Apuntada en el centro"), avisarSubida(rv),
      pagoClase(rv)),
    c.puede_pasar_lista ? h("div", { class: "botones-asistencia" },
      h("button", { type: "button", class: "secundario vino", "aria-pressed": String(rv.asistencia === "vino"), onclick: marca(rv, "vino") }, "✓ Vino"),
      h("button", { type: "button", class: "secundario no-vino", "aria-pressed": String(rv.asistencia === "no_vino"), onclick: marca(rv, "no_vino") }, "No vino"))
      : rv.asistencia ? h("span", { class: `pastilla ${rv.asistencia === "vino" ? "ok" : "mal"}` }, rv.asistencia === "vino" ? "Vino" : "No vino") : null,
    esGestion() && !c.empezada && !c.anulada ? h("button", { type: "button", class: "icono", title: "Quitar la reserva", "aria-label": `Quitar la reserva de ${rv.cliente}`, onclick: quitar(rv, false) }, "×") : null);
  const apuntar = !c.anulada && !c.cierre && !c.terminada && (!c.empezada || c.libres) ? h("div", { class: "apuntar-clase" }, h("h3", {}, c.empezada ? "Apuntar en la puerta (sin reserva)" : c.libres ? "Apuntar a alguien" : "Apuntar a la lista de espera"),
    selectorCliente(null, intenta(async (clienteId) => {
      const r = await api("POST", `/api/clases/${id}/reservas`, { cliente_id: clienteId });
      avisa(r.estado === "reservada" ? "Apuntada en la clase." : `Clase llena: queda en la lista de espera (n.º ${r.posicion}).`, r.estado === "reservada" ? false : "atencion");
      await recarga();
    }))) : null;
  abreDialogo(
    h("div", { class: "cabecera-bloque" }, h("div", {}, h("h2", {}, c.tipo), h("p", { class: "tenue" }, `${cuandoClase(c)} · ${c.sala} · ${c.monitor}`)), pastillaClase(c)),
    c.anulada ? h("div", { class: "aviso-hoy" }, h("span", { class: "punto rojo" }), h("div", {}, h("strong", {}, `Anulada: ${c.anulada}`),
      c.avisar_anulada.length ? h("span", { class: "tenue" }, "Avisa a quien tenía plaza o estaba en la lista:") : null,
      c.avisar_anulada.map((x) => h("span", {}, `${x.nombre} ${x.apellidos || ""} `, x.telefono ? h("a", { href: enlaceWhatsApp(x.telefono, x.whatsapp), target: "_blank", rel: "noopener" }, "WhatsApp") : h("span", { class: "tenue pequeno" }, "sin teléfono"))))) : null,
    c.cierre && !c.anulada && !c.empezada ? h("div", { class: "aviso-hoy" }, h("span", { class: "punto rojo" }), h("div", {}, h("strong", {}, `Ese día el centro cierra: ${c.cierre}`), h("span", { class: "tenue" }, "Anula la clase para avisar a quien tenía plaza."))) : null,
    c.anulada ? null : h("h3", {}, `Con plaza · ${c.reservadas} de ${c.plazas}${c.puede_pasar_lista ? ` · vinieron ${c.vinieron}` : ""}`),
    c.anulada ? null : c.reservas.length ? h("ul", { class: "lista-reservas" }, c.reservas.map(fila)) : h("p", { class: "tenue" }, "Nadie ha reservado todavía."),
    c.pasa_lista && !c.puede_pasar_lista ? h("p", { class: "tenue pequeno" }, `La lista la pasa ${c.monitor} (o dirección y recepción).`) : null,
    !c.anulada && c.espera ? h("h3", {}, `Lista de espera · ${c.espera}`) : null,
    !c.anulada && c.espera ? h("ol", { class: "lista-reservas" }, c.lista_espera.map((rv) => h("li", {},
      h("div", { class: "quien" }, h("strong", {}, `${rv.posicion}. ${rv.cliente}`), h("span", { class: "tenue pequeno" }, `Desde el ${fecha(rv.creada.slice(0, 16).replace(" ", "T"))}`)),
      // G1: con plaza libre a última hora (la lista ya no sube sola), recepción se la da a quien localice.
      esGestion() && !c.terminada && !c.cierre && c.libres > 0 ? h("button", { type: "button", class: "pequeno", onclick: intenta(async () => { await api("POST", `/api/clases/${c.id}/reservas`, { cliente_id: rv.cliente_id }); avisa(`${rv.cliente} tiene plaza.`); recarga(); }) }, "Darle la plaza") : null,
      esGestion() && !c.empezada ? h("button", { type: "button", class: "icono", title: "Sacar de la lista", "aria-label": `Sacar a ${rv.cliente} de la lista de espera`, onclick: quitar(rv, true) }, "×") : null))) : null,
    !c.anulada && c.espera ? h("p", { class: "tenue pequeno" }, c.lista_sube_sola
      ? "Si se libera una plaza, la primera persona de la lista sube sola y sale aquí y en «Hoy» para avisarla. A partir de una hora antes de la clase ya no sube nadie solo."
      : c.empezada ? "La clase ya ha empezado. Si queda una plaza y alguien de la lista está en la puerta, dale la plaza."
      : "Falta menos de una hora: la lista ya no sube sola, porque nadie se enteraría a tiempo. Si queda una plaza, llama a alguien de la lista y dale la plaza; desde su móvil también la puede coger.") : null,
    !c.anulada && c.anuladas.some((rv) => rv.tarde) ? h("p", { class: "tenue pequeno" }, `Anularon a última hora (menos de una hora antes): ${c.anuladas.filter((rv) => rv.tarde).map((rv) => rv.cliente).join(", ")}.`) : null,
    apuntar,
    h("div", { class: "acciones" },
      esGestion() && !c.empezada && !c.anulada ? h("button", { type: "button", class: "peligro", onclick: () => dialogoAnularClase(c, recarga) }, "Anular la clase") : null,
      h("button", { type: "button", class: "secundario", onclick: cierraDialogo }, "Cerrar")));
}

// Fit (F3): con cuota, con bono (cuántas clases le quedan) o a cobrar la clase suelta; y si debe recibos devueltos.
function pagoClase(rv) {
  const debe = rv.debe_cent ? h("span", { class: "pastilla mal" }, `Debe ${euros(rv.debe_cent)} de cuotas`) : null;
  const pago = rv.pago === "cuota" ? null
    : rv.gasto_bono ? h("span", { class: "pastilla ok" }, "Pagada con su bono de clases")
      : rv.pago === "bono" ? h("span", { class: "pastilla conf" }, `Bono de clases · quedan ${rv.quedan}`)
        : h("span", { class: "pastilla aviso" }, "Sin cuota ni bono: cobrar la clase suelta");
  return pago || debe ? h("span", { class: "pago-clase" }, pago, debe) : null;
}

function dialogoAnularClase(c, alTerminar) {
  const n = c.reservadas + c.espera;
  const form = h("form", {},
    h("p", {}, `${c.tipo}, ${cuandoClase(c)}.`),
    h("ul", { class: "efectos" }, h("li", {}, n ? `Se anulan sus ${plural(n, "reserva", "reservas")} (con plaza y en la lista de espera).` : "No tiene reservas."), n ? h("li", {}, "Te saldrá un WhatsApp ya escrito para avisar a cada socio.") : null, h("li", {}, "El resto del horario no cambia.")),
    h("label", {}, "Motivo (lo verán los socios)", h("input", { name: "motivo", required: true, maxlength: 200, placeholder: "Monitora de baja, avería en la sala…" })),
    h("div", { class: "acciones" }, h("button", { type: "button", class: "secundario", onclick: () => dialogoClase(c.id) }, "Volver"), h("button", { type: "submit", class: "peligro" }, "Anular la clase")));
  form.addEventListener("submit", intenta(async (ev) => {
    ev.preventDefault();
    await api("POST", `/api/clases/${c.id}/anular`, { motivo: valor(form, "motivo") });
    avisa("Clase anulada. Avisa a los socios desde la clase.", "atencion");
    await alTerminar();
  }));
  abreDialogo(h("h2", {}, "Anular la clase"), form);
}

function horas15() { const l = []; for (let m = 6 * 60; m <= 22 * 60; m += 15) l.push(hhmm(m)); return l; }

async function dialogoHorario() {
  const r = await api("GET", "/api/clases-horario");
  const tipos = r.tipos.filter((t) => t.activa);
  const monitores = estado.cat.personas.filter((p) => p.rol !== "recepcion" && p.tiene_agenda);
  const repinta = async () => { await dialogoHorario(); if (estado.vista === "clases") pintaClases(); };
  const plazas = h("input", { name: "plazas", type: "number", min: 1, max: 200, required: true, value: tipos[0] ? tipos[0].plazas : 10 });
  const tipo = h("select", { name: "tipo_id", onchange: () => { const t = tipos.find((x) => x.id === Number(tipo.value)); if (t) plazas.value = t.plazas; } }, opciones(tipos, null));
  const form = h("form", { class: "fila form-horario" },
    h("label", {}, "Clase", tipo),
    h("label", {}, "Día", h("select", { name: "dia" }, r.dias.map((d, i) => h("option", { value: String(i) }, mayus(d))))),
    h("label", {}, "Hora", h("select", { name: "hora" }, horas15().map((x) => h("option", { value: x, selected: x === "10:00" }, x)))),
    h("label", {}, mayus(estado.cat.perfil.sala.singular), h("select", { name: "sala" }, opciones(estado.cat.salas, null))),
    h("label", {}, "Monitor", h("select", { name: "monitor" }, opciones(monitores, null))),
    h("label", {}, "Plazas", plazas),
    h("button", { type: "submit" }, "Añadir"));
  form.addEventListener("submit", intenta(async (ev) => {
    ev.preventDefault();
    const r = await api("POST", "/api/clases-horario", { tipo_id: Number(tipo.value), dia_semana: Number(valor(form, "dia")), hora: valor(form, "hora"),
      sala_id: Number(valor(form, "sala")), persona_id: Number(valor(form, "monitor")), plazas: Number(plazas.value) });
    avisa(r.citas_que_pisa.length ? `Clase añadida. Ojo: ${r.citas_que_pisa[0].texto}${r.citas_que_pisa.length > 1 ? ` (y ${r.citas_que_pisa.length - 1} más)` : ""} a esa hora: mueve la cita desde la agenda.` : "Clase añadida al horario: se repite cada semana.", r.citas_que_pisa.length ? "atencion" : false);
    await repinta();
  }));
  const quitar = (x) => intenta(async () => {
    if (!await confirma(`¿Quitar ${x.tipo} de ${x.dia === "sábado" || x.dia === "domingo" ? "los " + x.dia + "s" : "los " + x.dia} a las ${x.hora}?`,
      ["Deja de salir en el horario desde hoy.", "Sus clases que aún no han empezado se anulan, también con sus reservas.", "Las clases que ya pasaron se quedan con su asistencia."], "Quitar del horario", true)) return dialogoHorario();
    const res = await api("POST", `/api/clases-horario/${x.id}/quitar`);
    avisa(res.reservas_anuladas ? `Quitada. Se han anulado ${plural(res.reservas_anuladas, "reserva", "reservas")}: avisa desde cada clase anulada.` : "Quitada del horario.", res.reservas_anuladas ? "atencion" : false);
    await repinta();
  });
  const tabla = r.horario.length ? h("div", { class: "tabla-desliza" }, h("table", { class: "tabla-tickets tabla-horario" },
    h("thead", {}, h("tr", {}, h("th", {}, "Día"), h("th", {}, "Hora"), h("th", {}, "Clase"), h("th", {}, mayus(estado.cat.perfil.sala.singular)), h("th", {}, "Monitor"), h("th", { class: "num" }, "Plazas"), h("th", {}, ""))),
    h("tbody", {}, r.horario.map((x) => h("tr", {}, h("td", {}, mayus(x.dia)), h("td", {}, `${x.hora}–${x.fin}`), h("td", {}, x.tipo), h("td", {}, x.sala), h("td", {}, x.monitor), h("td", { class: "num" }, String(x.plazas)),
      h("td", {}, h("button", { type: "button", class: "secundario pequeno", onclick: () => dialogoCambioHorario(x, monitores) }, "Cambiar"), " ",
        h("button", { type: "button", class: "peligro pequeno", onclick: quitar(x) }, "Quitar"))))))) : h("p", { class: "tenue" }, "Todavía no hay clases en el horario. Añade la primera abajo.");
  const nuevoTipo = h("form", { class: "fila" },
    h("label", {}, "Nombre", h("input", { name: "nombre", required: true, maxlength: 60, placeholder: "Pilates embarazadas" })),
    h("label", {}, "Minutos", h("input", { name: "duracion", type: "number", min: 15, max: 240, value: 50, required: true })),
    h("label", {}, "Plazas", h("input", { name: "plazas", type: "number", min: 1, max: 200, value: 10, required: true })),
    h("button", { type: "submit", class: "secundario" }, "Nuevo tipo de clase"));
  nuevoTipo.addEventListener("submit", intenta(async (ev) => {
    ev.preventDefault();
    await api("POST", "/api/clases-tipos", { nombre: valor(nuevoTipo, "nombre"), duracion_min: Number(valor(nuevoTipo, "duracion")), plazas: Number(valor(nuevoTipo, "plazas")) });
    avisa("Tipo de clase creado."); await repinta();
  }));
  abreDialogo(h("div", { class: "dialogo-ancho" },
    h("h2", {}, "Horario semanal de clases"),
    h("p", { class: "tenue" }, "Cada línea se repite todas las semanas. Una sala o un monitor no pueden tener dos clases a la vez."),
    tabla, h("h3", {}, "Añadir una clase al horario"), form,
    h("h3", {}, "Tipos de clase"),
    h("p", { class: "tenue pequeno" }, r.tipos.map((t) => `${t.nombre} (${t.duracion_min} min, ${t.plazas} plazas)${t.activa ? "" : " · de baja"}`).join(" · ")),
    r.nota ? h("p", { class: "tenue pequeno" }, r.nota) : null, nuevoTipo,
    h("div", { class: "acciones" }, h("button", { type: "button", class: "secundario", onclick: cierraDialogo }, "Cerrar"))));
}

function dialogoCambioHorario(x, monitores) {
  const form = h("form", {},
    h("p", { class: "tenue" }, `${x.tipo}, ${x.dia} a las ${x.hora}. El cambio vale para las clases que aún no han empezado; las pasadas no cambian.`),
    h("div", { class: "fila" },
      h("label", {}, "Plazas", h("input", { name: "plazas", type: "number", min: 1, max: 200, value: x.plazas, required: true })),
      h("label", {}, mayus(estado.cat.perfil.sala.singular), h("select", { name: "sala" }, opciones(estado.cat.salas, x.sala_id))),
      h("label", {}, "Monitor", h("select", { name: "monitor" }, opciones(monitores, x.persona_id)))),
    h("div", { class: "acciones" }, h("button", { type: "button", class: "secundario", onclick: () => dialogoHorario() }, "Volver"), h("button", { type: "submit" }, "Guardar")));
  form.addEventListener("submit", intenta(async (ev) => {
    ev.preventDefault();
    const r = await api("PATCH", `/api/clases-horario/${x.id}`, { plazas: Number(valor(form, "plazas")), sala_id: Number(valor(form, "sala")), persona_id: Number(valor(form, "monitor")) });
    const pisa = r.citas_que_pisa.length ? ` Ojo: ${r.citas_que_pisa[0].texto} a esa hora: mueve la cita desde la agenda.` : "";
    avisa((r.subidos.length ? `Guardado. Suben de la lista de espera: ${r.subidos.map((s) => s.nombre).join(", ")}. Avísales desde «Hoy».` : "Guardado.") + pisa, r.subidos.length || pisa ? "atencion" : false);
    await dialogoHorario(); if (estado.vista === "clases") pintaClases();
  }));
  abreDialogo(h("h2", {}, "Cambiar la clase del horario"), form);
}

// Ficha del socio (fit): acceso a la página de reservas, próximas clases y asistencia.
function bloqueClasesSocio(c) {
  const caja = h("div", {}, h("p", { class: "cargando" }, "Cargando…"));
  const carga = intenta(async () => {
    const r = await api("GET", `/api/clientes/${c.id}/clases`);
    const acceso = r.reserva_socios ? h("div", { class: "acceso-socio" },
      h("p", {}, r.acceso.codigo && r.acceso.con_pin ? ["Reserva desde su móvil con el código de socio ", h("strong", {}, r.acceso.codigo), "."] : "Todavía no reserva desde su móvil."),
      esGestion() ? h("div", { class: "acciones-fila" },
        h("button", { type: "button", class: "secundario pequeno", onclick: intenta(async () => { mostrarAcceso(c, await api("POST", `/api/clientes/${c.id}/acceso-socio`)); carga(); }) }, r.acceso.con_pin ? "Darle un PIN nuevo" : "Darle acceso"),
        r.acceso.con_pin ? h("button", { type: "button", class: "peligro pequeno", onclick: intenta(async () => {
          if (!await confirma(`¿Quitar el acceso de ${c.nombre}?`, ["Su PIN deja de valer y se cierra su sesión si la tiene abierta.", "Sus reservas se quedan como están."], "Quitar el acceso", true)) return;
          await api("POST", `/api/clientes/${c.id}/acceso-socio/quitar`); avisa("Acceso quitado."); carga();
        }) }, "Quitar el acceso") : null) : null) : null;
    const fila = (x) => h("li", {}, h("div", { class: "quien" }, h("strong", {}, x.tipo), h("span", { class: "tenue pequeno" }, `${fecha(x.inicio)} · ${x.sala} · ${x.monitor}`)),
      x.anulada ? h("span", { class: "pastilla mal" }, "Clase anulada") : x.estado === "espera" ? h("span", { class: "pastilla aviso" }, `En espera · n.º ${x.posicion}`)
        : x.asistencia ? h("span", { class: `pastilla ${x.asistencia === "vino" ? "ok" : "mal"}` }, x.asistencia === "vino" ? "Vino" : "No vino") : h("span", { class: "pastilla conf" }, "Con plaza"));
    caja.replaceChildren(...limpia([acceso,
      h("h3", {}, "Próximas clases"),
      r.proximas.length ? h("ul", { class: "lista-reservas" }, r.proximas.map(fila)) : h("p", { class: "tenue" }, "No tiene clases reservadas."),
      h("h3", {}, "Últimos 90 días"),
      r.pasadas.length ? [h("p", { class: "tenue pequeno" }, `Vino a ${plural(r.vino, "clase", "clases")}${r.no_vino ? ` · no vino a ${r.no_vino}` : ""}${r.anuladas_tarde ? ` · anuló a última hora ${plural(r.anuladas_tarde, "vez", "veces")}` : ""}.`), h("ul", { class: "lista-reservas" }, r.pasadas.slice(0, 10).map(fila))]
        : h("p", { class: "tenue" }, "Sin clases en los últimos 90 días.")]));
  });
  carga();
  return h("section", { class: "tarjeta" }, h("h2", {}, "Clases"), caja);
}

function mostrarAcceso(c, r) {
  const pagina = r.direccion ? `${r.direccion.replace(/\/$/, "")}/socios` : "la página «/socios» del programa (en la wifi del centro)";
  const texto = `Hola, ${c.nombre}: para reservar tus clases entra en ${pagina} con tu código de socio ${r.codigo} y tu PIN ${r.pin}. ${estado.cat.centro.nombre}`;
  abreDialogo(h("h2", {}, `Acceso de ${c.nombre}`),
    h("div", { class: "kpis" }, h("div", { class: "kpi" }, h("span", { class: "tenue" }, "Código de socio"), h("strong", {}, r.codigo)), h("div", { class: "kpi" }, h("span", { class: "tenue" }, "PIN"), h("strong", {}, r.pin))),
    h("p", {}, `Entra en ${pagina} con el móvil conectado a la wifi del centro.`),
    h("p", { class: "aviso-mini" }, "Dáselo ahora: el PIN no se vuelve a ver. Si lo olvida, dale uno nuevo."),
    h("div", { class: "acciones" },
      c.telefono ? h("a", { class: "boton whatsapp", href: enlaceWhatsApp(c.telefono, texto), target: "_blank", rel: "noopener" }, "Mandar por WhatsApp") : null,
      h("button", { type: "button", onclick: cierraDialogo }, "Hecho")));
}

// «Hoy» de un gimnasio: las clases del día con su ocupación, para abrirlas y pasar lista.
function tarjetaClasesHoy(r) {
  if (!r.clases) return null;
  return h("section", { class: "tarjeta" }, h("div", { class: "titulo-bloque" }, h("h2", {}, "Clases de hoy"), h("button", { type: "button", class: "enlace", onclick: () => { estado.semanaClases = hoyISO(); muestra("clases"); } }, "Ver la semana")),
    r.clases.length ? h("div", { class: "lista-hoy" }, r.clases.map((c) => h("div", { class: `fila-hoy${c.terminada || c.anulada ? " pasada" : ""}` },
      h("span", { class: "hora" }, c.inicio.slice(11, 16)),
      h("button", { type: "button", class: "quien", onclick: () => dialogoClase(c.id) }, h("strong", {}, c.tipo), h("span", { class: "tenue" }, `${c.sala} · ${c.monitor} · ${c.reservadas}/${c.plazas}`)),
      pastillaClase(c),
      h("div", { class: "acciones-fila" }, h("button", { type: "button", class: "secundario pequeno", onclick: () => dialogoClase(c.id) }, c.empezada && !c.terminada && !c.anulada ? "Pasar lista" : "Abrir")))))
      : h("p", { class: "tenue" }, "Hoy no hay clases."));
}

// ---------- buscador global y atajos ----------
function preparaBuscador() {
  if (document.getElementById("buscador")) return;
  const caja = h("div", { class: "buscador" });
  const resultados = h("div", { class: "resultados-globales", hidden: true });
  const conCoches = tieneModulo("vehiculos");  // taller: también por matrícula o bastidor (T2)
  const campo = h("input", { id: "buscador", type: "search", placeholder: conCoches ? "Cliente o matrícula" : "Buscar cliente", "aria-label": conCoches ? "Buscar cliente o matrícula (atajo /)" : "Buscar cliente (atajo /)", autocomplete: "off" });
  let elegido = 0; let lista = [];
  const pintaLista = () => {
    resultados.hidden = !lista.length && !campo.value.trim();
    resultados.replaceChildren(...(lista.length ? lista.map((c, i) => h("button", { type: "button", class: i === elegido ? "elegido" : "", onmousedown: (ev) => { ev.preventDefault(); abre(c); } },
      c.vehiculos ? c.vehiculos.slice(0, 2).map((v) => h("span", { class: "coche-encontrado" }, placa(v), h("span", {}, `${v.marca} ${v.modelo}${v.baja_texto ? ` · ${v.baja_texto.toLowerCase()}` : ""}`))) : null,
      h("strong", {}, `${c.nombre} ${c.apellidos || ""}`), c.telefono ? h("span", { class: "tenue" }, tel(c.telefono)) : null))
      : [h("div", { class: "tenue sin" }, "Sin resultados"), h("button", { type: "button", onmousedown: (ev) => { ev.preventDefault(); campo.blur(); pintaFicha(null); } }, h("strong", {}, "+ Crear cliente nuevo"))]));
  };
  const abre = (c) => {
    campo.value = ""; lista = []; resultados.hidden = true; campo.blur();
    if (c.vehiculos && c.vehiculos.length) { estado.vehiculoElegido = c.vehiculos[0].id; estado.pestanaFicha = "sector"; }  // directo a la ficha del coche
    abreFicha(c.id);
  };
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
    if (sinCitas()) { if (ev.key === "h" || ev.key === "H") { ev.preventDefault(); muestra("hoy"); } return; }
    if (ev.key === "/") { ev.preventDefault(); campo.focus(); }
    else if (ev.key === "n" || ev.key === "N") { ev.preventDefault(); dialogoCita({ inicio: `${estado.vista === "agenda" ? estado.dia : hoyISO()}T10:00` }); }
    else if ((ev.key === "p" || ev.key === "P") && tieneModulo("presupuestos") && esGestion()) { ev.preventDefault(); dialogoNuevoPres(null); }  // B1
    else if ((ev.key === "c" || ev.key === "C") && !sinCaja() && !tieneModulo("presupuestos")) { ev.preventDefault(); estado.pestanaCaja = "cobrar"; muestra("caja"); }  // R11 (F14)
    else if (ev.key === "h" || ev.key === "H") { ev.preventDefault(); muestra("hoy"); }
    else if (ev.key === "a" || ev.key === "A") { ev.preventDefault(); muestra("agenda"); }
  });
}

// ---------- informes, gastos e impuestos (C3): solo dirección ----------
const NOMBRE_FORMA_GASTO = { efectivo: "Efectivo", tarjeta: "Tarjeta", transferencia: "Transferencia", domiciliacion: "Domiciliación", bizum: "Bizum" };
const TIPOS_IVA_GASTO = [[2100, "21 %"], [1000, "10 %"], [400, "4 %"], [0, "Sin IVA (0 %)"]];

function periodoInicial() { const [d, hh] = rangoFacturas("mes"); return { clave: "mes", desde: d, hasta: hh }; }

// Chips de periodo y fechas desde/hasta; `alCambiar` recibe el rango nuevo.
function filtrosPeriodo(rg, alCambiar, ...extra) {
  const campo = (k) => campoFecha(null, rg[k], { etiqueta: k === "desde" ? "Desde" : "Hasta", clase: "compacta",
    alCambiar: (v) => { if (v) alCambiar({ ...rg, clave: null, [k]: v }); } });
  return h("div", { class: "filtros-agenda filtros-facturas no-imprimir" },
    h("div", { class: "chips" }, PERIODOS.map(([k, t]) =>
      h("button", { type: "button", class: `chip${rg.clave === k ? " activa" : ""}`, "aria-pressed": String(rg.clave === k),
        onclick: () => { const [d, hh] = rangoFacturas(k); alCambiar({ clave: k, desde: d, hasta: hh }); } }, t))),
    h("div", { class: "rango" }, campo("desde"), h("span", { class: "tenue" }, "a"), campo("hasta")), ...extra);
}

// Descarga un archivo de la API con la sesión (CSV o documento) sin dejarlo en la caché del navegador.
async function descargaApi(ruta, nombre, aviso) {
  const resp = await fetch(ruta, { headers: { Authorization: "Bearer " + estado.token } });
  if (!resp.ok) { let m = "No se ha podido descargar."; try { m = (await resp.json()).detalle || m; } catch { /* nada */ } throw new Error(m); }
  const url = URL.createObjectURL(await resp.blob());
  const a = h("a", { href: url, download: nombre });
  document.body.append(a); a.click(); a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
  if (aviso) avisa(aviso);
}
function botonCsv(ruta, nombre, texto = "CSV") {
  return h("button", { type: "button", class: "secundario pequeno-boton no-imprimir", title: "Descargar para la hoja de cálculo",
    onclick: intenta(() => descargaApi(ruta, nombre, "Descargado: ábrelo con la hoja de cálculo.")) }, texto);
}

// Redondea hacia arriba a 1, 2 o 5 por potencia de diez (para las líneas de la gráfica).
function maximoRedondo(v) {
  if (v <= 0) return 100;
  const p = 10 ** Math.floor(Math.log10(v));
  for (const m of [1, 2, 2.5, 5, 10]) if (m * p >= v) return m * p;
  return 10 * p;
}
function eurosRedondos(c) { return euros(c).replace(/,00\u00a0€$/, "\u00a0€"); }
function variacion(pct, texto) {
  if (pct === null || pct === undefined) return h("span", { class: "detalle" }, "Sin datos del periodo anterior");
  const sube = pct >= 0;
  const cifra = pct > 900 ? `▲ ${Math.floor(pct / 100 + 1)} veces más` : `${sube ? "▲ +" : "▼ "}${pct} %`; // +28.355 % no se lee: «284 veces más»
  return h("span", { class: "detalle" }, h("span", { class: sube ? "texto-ok" : "texto-aviso" }, cifra), ` ${texto}`);
}

// Gráfica de columnas en HTML (se ve nítida a cualquier ancho e imprime bien).
function graficaColumnas(puntos, por) {
  const max = maximoRedondo(Math.max(0, ...puntos.map((p) => p.total_cent)));
  const hoy = hoyISO();
  const etiqueta = (p) => por === "dia" ? fecha(p.clave) : `${mayus(MESES[Number(p.clave.slice(5, 7)) - 1])} ${p.clave.slice(0, 4)}`;
  const corta = (p, i) => {
    if (por === "mes") return mayus(MESES[Number(p.clave.slice(5, 7)) - 1].slice(0, 3));
    const paso = puntos.length > 35 ? 7 : puntos.length > 14 ? 3 : 1;
    return i % paso === 0 ? p.clave.slice(8, 10) + "/" + p.clave.slice(5, 7) : "";
  };
  const total = puntos.reduce((a, p) => a + p.total_cent, 0);
  const mejor = puntos.reduce((a, p) => (p.total_cent > a.total_cent ? p : a), puntos[0] || { total_cent: 0 });
  return h("div", { class: "grafica", role: "img", "aria-label": `Facturación ${por === "dia" ? "por día" : "por mes"}: ${euros(total)} en total; el mejor, ${mejor.total_cent ? etiqueta(mejor) + " con " + euros(mejor.total_cent) : "ninguno"}.` },
    h("div", { class: "grafica-ejes" }, [1, 0.5, 0].map((f) => h("span", { style: `bottom:${f * 100}%` }, eurosRedondos(Math.round(max * f))))),
    h("div", { class: `grafica-columnas${puntos.length > 40 ? " densa" : ""}` }, puntos.map((p, i) => h("div", { class: `col${p.clave === hoy ? " hoy" : ""}${p.total_cent === 0 ? " cero" : ""}`, title: `${etiqueta(p)}: ${euros(p.total_cent)} · ${plural(p.tickets, "ticket", "tickets")}` },
      h("span", { class: "barra-col", style: `height:${Math.max(p.total_cent ? 1.5 : 0, (100 * p.total_cent) / max)}%` }),
      h("span", { class: "eje-x" }, corta(p, i))))));
}

function barraHorizontal(partes, max) {
  return h("div", { class: "barra-h" }, partes.map(([v, clase]) => h("span", { class: clase, style: `width:${max ? (100 * v) / max : 0}%` })));
}

async function pintaInformes() {
  const cabecera = h("div", { class: "cabecera-vista" }, h("div", {}, h("h1", {}, "Informes"),
    h("p", { class: "tenue" }, `Cómo va ${elCentro()}: facturación, ${tieneModulo("coches") ? "coches vendidos y lo que dejan, " : tieneModulo("reservas") ? "ocupación de las unidades, " : `equipo, ${tieneModulo("obras") ? "" : "ocupación, "}`}${tieneModulo("coches") ? "" : "clientes, "}gastos e impuestos. Solo lo ve dirección.`)));
  if (!esDireccion()) return pinta(cabecera, h("div", { class: "tarjeta vacio-grande" }, h("strong", {}, "Solo para dirección"), h("span", {}, `Los informes y los gastos ${delCentro()} los ve quien dirige.`)));
  const pestanas = [["resumen", "Resumen"], ["gastos", "Gastos"], ["impuestos", "Impuestos (orientativo)"]];
  if (!pestanas.some((p) => p[0] === estado.pestanaInformes)) estado.pestanaInformes = "resumen";
  const barra = h("div", { class: "pestanas no-imprimir", role: "tablist" }, pestanas.map(([clave, titulo]) =>
    h("button", { type: "button", role: "tab", class: estado.pestanaInformes === clave ? "activa" : null, "aria-selected": String(estado.pestanaInformes === clave), onclick: () => { estado.pestanaInformes = clave; pintaInformes(); } }, titulo)));
  principal().setAttribute("aria-busy", "true");
  try {
    const vista = await { resumen: vistaResumenInformes, gastos: vistaGastos, impuestos: vistaImpuestos }[estado.pestanaInformes]();
    if (estado.vista === "informes") pinta(cabecera, barra, vista);
  } finally { principal().removeAttribute("aria-busy"); }
}

async function vistaResumenInformes() {
  if (!estado.rangoInformes) estado.rangoInformes = periodoInicial();
  const rg = estado.rangoInformes;
  const r = await api("GET", `/api/informes?desde=${rg.desde}&hasta=${rg.hasta}`);
  const q = `desde=${rg.desde}&hasta=${rg.hasta}`;
  const csv = (t) => botonCsv(`/api/informes/${t}.csv?${q}`, `informe-${t}-${rg.desde}-${rg.hasta}.csv`);
  const filtros = filtrosPeriodo(rg, (nuevo) => { estado.rangoInformes = nuevo; pintaInformes(); },
    h("button", { type: "button", class: "secundario", onclick: () => window.print() }, "Imprimir o guardar como PDF"));
  if (tieneModulo("coches")) return informeCoches(r, rg, filtros, csv);  // concesionario (K7, F2), en coches.js
  const ant = r.anterior.desde === r.anterior.hasta ? `frente al ${fecha(r.anterior.desde)}` : `frente al periodo ${rangoFechas(r.anterior.desde, r.anterior.hasta)}`;
  const cl = r.clientes;
  const kpis = h("div", { class: "kpis kpis-informe" },
    h("div", { class: "kpi estatico" }, h("span", { class: "tenue" }, "Facturado"), h("strong", {}, euros(r.total_cent)), variacion(r.variacion_total_pct, ant)),
    // Reformas, R11 (F2 y F7): lo facturado lleva las certificaciones de obra; sin ticket medio ni ocupación de agenda.
    // Alojamientos, A11 (F2): lo facturado lleva las facturas de estancia; la ocupación es de las unidades (noches).
    tieneModulo("reservas") ? h("div", { class: "kpi estatico" }, h("span", { class: "tenue" }, "Estancias facturadas"), h("strong", {}, String(r.estancias)), h("span", { class: "detalle" }, `${euros(r.estancias_cent)} con IVA${r.tickets ? ` · ${plural(r.tickets, "ticket", "tickets")} de caja` : ""}`))
    : tieneModulo("obras") ? h("div", { class: "kpi estatico" }, h("span", { class: "tenue" }, "Certificaciones facturadas"), h("strong", {}, String(r.certificaciones)), h("span", { class: "detalle" }, `${euros(r.certificaciones_cent)} con IVA${r.tickets ? ` · ${plural(r.tickets, "ticket", "tickets")} de caja` : ""}`))
    : tieneModulo("ordenes") ? h("div", { class: "kpi estatico" }, h("span", { class: "tenue" }, "Reparaciones facturadas"), h("strong", {}, String(r.facturas_aparte || 0)), h("span", { class: "detalle" }, `${euros(r.facturas_aparte_cent || 0)} con IVA${r.tickets ? ` · ${plural(r.tickets, "ticket", "tickets")} de caja` : ""}`))
      : h("div", { class: "kpi estatico" }, h("span", { class: "tenue" }, "Ticket medio"), h("strong", {}, euros(r.ticket_medio_cent)), h("span", { class: "detalle" }, plural(r.tickets, "ticket cobrado", "tickets cobrados"))),
    // Fit (repaso del 24/12): las cuotas de los socios se facturan en su recibo, no en la caja.
    tieneModulo("cuotas") && r.facturas_aparte ? h("div", { class: "kpi estatico" }, h("span", { class: "tenue" }, "Cuotas facturadas"), h("strong", {}, String(r.facturas_aparte)), h("span", { class: "detalle" }, `${euros(r.facturas_aparte_cent)} con IVA`)) : null,
    tieneModulo("reservas") && r.ocupacion_unidades ? h("div", { class: "kpi estatico" }, h("span", { class: "tenue" }, "Ocupación de las unidades"), h("strong", {}, `${r.ocupacion_unidades.ocupacion_pct} %`), h("span", { class: "detalle" }, `${r.ocupacion_unidades.noches_ocupadas} de ${r.ocupacion_unidades.noches_posibles} noches`))
    : tieneModulo("obras") || tieneModulo("reservas") ? null : h("div", { class: "kpi estatico" }, h("span", { class: "tenue" }, "Ocupación de la agenda"), h("strong", {}, r.ocupacion_pct === null ? "—" : `${r.ocupacion_pct} %`), h("span", { class: "detalle" }, "Horas con cita sobre las abiertas")),
    h("div", { class: "kpi estatico" }, h("span", { class: "tenue" }, "Clientes atendidos"), h("strong", {}, String(cl.atendidos)), h("span", { class: "detalle" }, `${plural(cl.nuevos, "nuevo", "nuevos")} · ${cl.recurrentes} que repiten`)));
  const vacio = r.total_cent === 0 && !r.serie.puntos.some((p) => p.tickets) && !(r.ocupacion_unidades && r.ocupacion_unidades.noches_ocupadas);
  const tituloPeriodo = h("p", { class: "solo-imprimir" }, `${estado.cat.centro.nombre} · Informe ${rangoFechas(r.desde, r.hasta)}`);
  if (vacio) {
    return h("div", {}, filtros, tituloPeriodo, kpis, h("div", { class: "tarjeta vacio-grande" }, h("strong", {}, tieneModulo("obras") || tieneModulo("reservas") ? "Sin facturas en estas fechas" : "Sin cobros en estas fechas"),
      h("span", {}, tieneModulo("reservas") ? "Los informes salen de las facturas de las estancias, de las reservas y de la caja. Elige otro periodo." : tieneModulo("obras") ? "Los informes salen de las facturas de las certificaciones de obra y de la caja. Elige otro periodo." : tieneModulo("ordenes") ? "Los informes salen de las facturas de las órdenes, de la caja y de la agenda. Elige otro periodo." : "Los informes salen de lo cobrado en caja y de la agenda. Elige otro periodo o cobra la primera cita."),
      tieneModulo("obras") || tieneModulo("reservas") ? null : h("button", { type: "button", onclick: () => muestra("caja") }, "Ir a la caja")));
  }
  const maxProf = Math.max(1, ...r.profesionales.map((p) => p.total_cent));
  const profesionales = h("section", { class: "tarjeta" },
    h("div", { class: "titulo-bloque" }, h("h2", {}, "Por profesional"), csv("profesionales")),
    (tieneModulo("ordenes") || tieneModulo("cuotas")) && r.facturas_aparte ? h("p", { class: "tenue pequeno" }, `Solo lo cobrado en la caja: ${tieneModulo("ordenes") ? "las reparaciones" : "las cuotas"} no se reparten por persona.`) : null,
    h("p", { class: "tenue pequeno" }, h("span", { class: "muestra muestra-servicio" }), " Servicios y bonos  ", h("span", { class: "muestra muestra-producto" }), " Producto"),
    h("div", { class: "lista-barras" }, r.profesionales.map((p) => h("div", { class: "fila-barra", style: colorPersona(p.persona_id) },
      h("span", { class: "nombre-barra" }, h("strong", {}, p.persona), p.persona_id === null ? h("span", { class: "tenue pequeno" }, "Bonos y ventas sueltas") : h("span", { class: "tenue pequeno" }, plural(p.citas_hechas, "cita hecha", "citas hechas"))),
      barraHorizontal([[p.servicios_cent, "servicio"], [p.productos_cent, "producto"]], maxProf),
      h("span", { class: "num importe" }, euros(p.total_cent))))));
  const ocupacion = h("section", { class: "tarjeta" },
    h("div", { class: "titulo-bloque" }, h("h2", {}, "Ocupación"), csv("ocupacion")),
    r.ocupacion.length ? h("div", { class: "lista-barras" }, r.ocupacion.map((o) => h("div", { class: "fila-barra" },
      h("span", { class: "nombre-barra" }, h("strong", {}, o.persona), h("span", { class: "tenue pequeno" }, `${(o.minutos_ocupados / 60).toFixed(1).replace(".", ",")} h de ${(o.minutos_abiertos / 60).toFixed(0)} h${o.no_vino ? ` · ${plural(o.no_vino, "no vino", "no vinieron")}` : ""}`)),
      h("div", { class: "barra-h pista", role: "progressbar", "aria-valuenow": o.ocupacion_pct, "aria-valuemin": 0, "aria-valuemax": 100, "aria-label": `Ocupación de ${o.persona}` }, h("span", { class: "servicio", style: `width:${Math.min(100, o.ocupacion_pct)}%` })),
      h("span", { class: "num importe" }, `${o.ocupacion_pct} %`))))
      : h("p", { class: "vacio" }, "Nadie del equipo tiene horario abierto en estas fechas."));
  const maxServ = Math.max(1, ...r.servicios.map((x) => x.total_cent));
  const servicios = h("section", { class: "tarjeta" },
    h("div", { class: "titulo-bloque" }, h("h2", {}, "Servicios"), csv("servicios")),
    h("div", { class: "tabla-desliza" }, h("table", { class: "tabla-gestion tabla-informe" },
      h("thead", {}, h("tr", {}, h("th", {}, "Servicio"), h("th", { class: "num" }, "Veces"), h("th", { class: "num" }, "Facturado"), h("th", { class: "col-barra" }, ""))),
      h("tbody", {}, r.servicios.slice(0, 12).map((x) => h("tr", {},
        h("td", {}, x.servicio), h("td", { class: "num" }, String(x.veces), x.con_bono ? h("span", { class: "tenue pequeno bloque" }, `${x.con_bono} con bono`) : null),
        h("td", { class: "num importe" }, euros(x.total_cent)), h("td", { class: "col-barra" }, barraHorizontal([[x.total_cent, "servicio"]], maxServ))))))),
    r.servicios.length > 12 ? h("p", { class: "tenue pequeno" }, `Y ${plural(r.servicios.length - 12, "servicio más", "servicios más")} en el CSV.`) : null);
  const productos = r.productos.length ? h("section", { class: "tarjeta" },
    h("div", { class: "titulo-bloque" }, h("h2", {}, "Producto vendido"), csv("productos")),
    h("table", { class: "tabla-gestion tabla-informe" },
      h("thead", {}, h("tr", {}, h("th", {}, "Producto"), h("th", { class: "num" }, "Unidades"), h("th", { class: "num" }, "Facturado"))),
      h("tbody", {}, r.productos.slice(0, 8).map((x) => h("tr", {}, h("td", {}, x.producto), h("td", { class: "num" }, String(x.unidades)), h("td", { class: "num importe" }, euros(x.total_cent))))))) : null;
  const pctNuevos = cl.atendidos ? Math.round((100 * cl.nuevos) / cl.atendidos) : 0;
  const clientes = h("section", { class: "tarjeta" },
    h("h2", {}, "Clientes"),
    h("div", { class: "cifras-dobles" },
      h("div", {}, h("strong", {}, String(cl.nuevos)), h("span", { class: "tenue" }, "Primera visita")),
      h("div", {}, h("strong", {}, String(cl.recurrentes)), h("span", { class: "tenue" }, "Ya habían venido"))),
    h("div", { class: "barra-h pista", role: "img", "aria-label": `${pctNuevos} % nuevos` }, h("span", { class: "producto", style: `width:${pctNuevos}%` }), h("span", { class: "servicio", style: `width:${100 - pctNuevos}%` })),
    h("p", { class: "tenue pequeno" }, `${variacion(r.variacion_clientes_pct, ant).textContent}. ${plural(cl.fichas_nuevas, "ficha nueva", "fichas nuevas")} en el periodo.`));
  const b = r.bonos;
  const bonos = tieneModulo("bonos") || b.vendidos || b.sesiones_gastadas ? h("section", { class: "tarjeta" },
    h("h2", {}, "Bonos"),
    h("div", { class: "cifras-dobles" },
      h("div", {}, h("strong", {}, String(b.vendidos)), h("span", { class: "tenue" }, `vendidos · ${euros(b.vendidos_cent)}`)),
      h("div", {}, h("strong", {}, String(b.sesiones_gastadas)), h("span", { class: "tenue" }, "sesiones gastadas"))),
    h("p", { class: "tenue pequeno" }, `Quedan ${plural(b.sesiones_pendientes, "sesión", "sesiones")} por gastar en bonos vigentes: es trabajo ya cobrado.`)) : null;
  return h("div", { class: "informe" }, filtros, tituloPeriodo, kpis,
    h("section", { class: "tarjeta" },
      h("div", { class: "titulo-bloque" }, h("div", {}, h("h2", {}, r.serie.por === "dia" ? "Facturación por día" : "Facturación por mes"),
        h("span", { class: "tenue" }, `${rangoFechas(r.desde, r.hasta)} · IVA incluido · ${tieneModulo("obras") ? "certificaciones por la fecha de su factura y tickets no anulados" : tieneModulo("reservas") ? "estancias por la fecha de su factura y tickets no anulados" : tieneModulo("ordenes") ? "reparaciones por la fecha de su factura y tickets no anulados" : tieneModulo("cuotas") ? "cuotas por la fecha de su factura y tickets no anulados" : "tickets no anulados"}`)), csv("dias")),
      graficaColumnas(r.serie.puntos, r.serie.por)),
    // Alojamientos (A11, F2): ni «Por profesional» (Limpieza no factura) ni servicios ni ocupación de la agenda.
    tieneModulo("reservas") ? h("div", { class: "columnas-informe" }, ocupacionUnidades(r), h("div", { class: "pila" }, clientes, productos))
      : h("div", { class: "columnas-informe" }, profesionales, tieneModulo("obras") ? null : ocupacion, servicios, h("div", { class: "pila" }, clientes, bonos, productos)));
}

// Alojamientos (A11, F2 de la auditoría A10): noches ocupadas por unidad (reservas confirmadas) sobre las del periodo.
function ocupacionUnidades(r) {
  const o = r.ocupacion_unidades;
  return h("section", { class: "tarjeta" },
    h("h2", {}, "Ocupación por unidad"),
    o && o.unidades.length ? h("div", { class: "lista-barras" }, o.unidades.map((u) => h("div", { class: "fila-barra" },
      h("span", { class: "nombre-barra" }, h("strong", {}, u.unidad), h("span", { class: "tenue pequeno" }, `${u.noches_ocupadas} de ${u.noches_posibles} noches`)),
      h("div", { class: "barra-h pista", role: "progressbar", "aria-valuenow": u.ocupacion_pct, "aria-valuemin": 0, "aria-valuemax": 100, "aria-label": `Ocupación de ${u.unidad}` }, h("span", { class: "servicio", style: `width:${Math.min(100, u.ocupacion_pct)}%` })),
      h("span", { class: "num importe" }, `${u.ocupacion_pct} %`))))
      : h("p", { class: "vacio" }, "No hay unidades de alta."),
    h("p", { class: "tenue pequeno" }, "De las reservas confirmadas, contadas por noches. Las unidades de alta hoy cuentan todo el periodo."));
}

// --- Gastos ---
async function vistaGastos() {
  if (!estado.rangoGastos) estado.rangoGastos = periodoInicial();
  const rg = estado.rangoGastos;
  const r = await api("GET", `/api/gastos?desde=${rg.desde}&hasta=${rg.hasta}${estado.gastosBorrados ? "&borrados=true" : ""}`);
  const repinta = () => { if (estado.vista === "informes") pintaInformes(); };
  const nuevo = h("button", { type: "button", onclick: () => dialogoGasto(null, r, repinta) }, "Apuntar gasto");
  const filtros = filtrosPeriodo(rg, (n) => { estado.rangoGastos = n; repinta(); },
    botonCsv(`/api/gastos.csv?desde=${rg.desde}&hasta=${rg.hasta}`, `libro-gastos-${rg.desde}-${rg.hasta}.csv`, "Libro de gastos (CSV)"), nuevo);
  const t = r.totales;
  const kpis = h("div", { class: "kpis" },
    [["Gastos", euros(t.total_cent), "IVA incluido"], ["IVA soportado", euros(t.cuota_cent), "De las facturas de proveedores"],
      ["Apuntes", String(t.numero), rangoFechas(r.desde, r.hasta)],
      ["Sin documento", String(r.sin_documento), r.sin_documento ? "Adjunta la factura: la pedirá la gestoría" : "Todos con su factura"]].map(([e, v, d], i) =>
      h("div", { class: `kpi estatico${i === 3 && r.sin_documento ? " kpi-aviso" : ""}` }, h("span", { class: "tenue" }, e), h("strong", {}, v), h("span", { class: "detalle" }, d))));
  const abrir = (g) => () => dialogoDetalleGasto(g, r, repinta);
  const tabla = r.gastos.length ? h("div", { class: "tabla-desliza" }, h("table", { class: "tabla-tickets tabla-gastos" },
    h("thead", {}, h("tr", {}, h("th", {}, "Fecha"), h("th", {}, "Proveedor"), h("th", {}, "Categoría"), h("th", { class: "num" }, "IVA"), h("th", { class: "num" }, "Total"), h("th", {}, "Factura"))),
    h("tbody", {}, r.gastos.map((g) => filaClicable({ class: g.borrado_en ? "rectificada" : null }, abrir(g),
      h("td", { class: "num nowrap" }, fecha(g.fecha)),
      h("td", { class: "concepto-ticket" }, h("strong", {}, g.proveedor), h("span", { class: "tenue" }, g.borrado_en ? `Borrado: ${g.motivo_borrado}` : (g.concepto || ""))),
      h("td", {}, h("span", { class: "pastilla gris" }, g.categoria_nombre)),
      h("td", { class: "num tenue" }, euros(g.cuota_cent)),
      h("td", { class: "num importe" }, euros(g.total_cent)),
      h("td", {}, g.tiene_adjunto ? h("span", { class: "pastilla ok" }, "Adjunta") : h("span", { class: "pastilla aviso" }, "Falta")))))))
    : h("div", { class: "vacio-grande" }, h("strong", {}, "No hay gastos apuntados en estas fechas"),
      h("span", { class: "tenue" }, "Apunta cada factura de proveedor (alquiler, luz, producto…) con su foto o PDF: el resumen de impuestos sale de aquí."),
      h("button", { type: "button", onclick: () => dialogoGasto(null, r, repinta) }, "Apuntar el primer gasto"));
  const maxCat = Math.max(1, ...r.por_categoria.map((c) => c.total_cent));
  const categorias = h("aside", { class: "tarjeta" }, h("h2", {}, "Por categoría"),
    r.por_categoria.length ? h("div", { class: "lista-barras" }, r.por_categoria.map((c) => h("div", { class: "fila-barra compacta" },
      h("span", { class: "nombre-barra" }, h("strong", {}, c.nombre), h("span", { class: "tenue pequeno" }, plural(c.numero, "apunte", "apuntes"))),
      barraHorizontal([[c.total_cent, "servicio"]], maxCat), h("span", { class: "num importe" }, euros(c.total_cent)))))
      : h("p", { class: "vacio" }, "Aún no hay gastos."),
    h("label", { class: "interruptor-fila no-imprimir" }, h("input", { type: "checkbox", checked: estado.gastosBorrados ? true : null, onchange: (ev) => { estado.gastosBorrados = ev.target.checked; repinta(); } }), " Ver también los borrados y corregidos"));
  return h("div", {}, filtros, kpis, h("div", { class: "caja-dia" }, h("section", { class: "tarjeta" }, tabla), categorias));
}

function dialogoGasto(g, r, alGuardar) {
  const categorias = r.categorias;
  const cat = h("select", { name: "categoria", required: true }, categorias.map((c) => h("option", { value: c.codigo, selected: g && g.categoria === c.codigo ? true : null }, c.nombre)));
  const iva = h("select", { name: "tipo_iva_bp" }, TIPOS_IVA_GASTO.map(([v, t]) => h("option", { value: String(v), selected: (g ? g.tipo_iva_bp : 2100) === v ? true : null }, t)));
  const total = h("input", { name: "total", inputmode: "decimal", required: true, autocomplete: "off", placeholder: "0,00", value: g ? euros(g.total_cent).replace(" €", "") : "" });
  const desglose = h("p", { class: "tenue pequeno desglose-gasto", "aria-live": "polite" });
  const calcula = () => {
    const c = aCent(total.value); const bp = Number(iva.value);
    if (!Number.isFinite(c) || c <= 0) { desglose.textContent = "Escribe el total que pone la factura, IVA incluido."; return; }
    const base = Math.floor((c * 10000 * 2 + (10000 + bp)) / (2 * (10000 + bp)));
    desglose.textContent = `Base ${euros(base)} + IVA ${euros(c - base)} = ${euros(c)}`;
  };
  total.addEventListener("input", calcula); iva.addEventListener("change", calcula);
  cat.addEventListener("change", () => { const c = categorias.find((x) => x.codigo === cat.value); if (c && !g) { iva.value = String(c.tipo_iva_bp); calcula(); } });
  if (!g) { const c = categorias.find((x) => x.codigo === cat.value); iva.value = String(c ? c.tipo_iva_bp : 2100); }
  calcula();
  const proveedores = [...new Set(r.gastos.map((x) => x.proveedor))].sort();
  const lista = h("datalist", { id: "proveedores-gasto" }, proveedores.map((p) => h("option", { value: p })));
  const archivo = h("input", { type: "file", name: "documento", accept: "application/pdf,image/jpeg,image/png,image/webp" });
  const forma = h("select", { name: "forma_pago" }, h("option", { value: "" }, "Sin indicar"), Object.entries(NOMBRE_FORMA_GASTO).map(([v, t]) => h("option", { value: v, selected: g && g.forma_pago === v ? true : null }, t)));
  const form = h("form", { class: "form-gasto" },
    h("h2", {}, g ? "Corregir gasto" : "Apuntar gasto"),
    g ? h("p", { class: "tenue pequeno" }, "Se apunta como gasto nuevo y el anterior queda borrado con su motivo: nada se pierde.") : null,
    h("div", { class: "fila fila-fecha" },
      h("div", { class: "campo" }, h("span", { class: "etiqueta-campo" }, "Fecha de la factura"), campoFecha("fecha", g ? g.fecha : hoyISO(), { etiqueta: "Fecha de la factura", hasta: hoyISO() })),
      h("label", {}, "Categoría", cat)),
    h("label", {}, "Proveedor", h("input", { name: "proveedor", required: true, maxlength: 120, list: "proveedores-gasto", autocomplete: "off", value: g ? g.proveedor : "" }), lista),
    h("label", {}, "Concepto", h("input", { name: "concepto", maxlength: 200, value: g && g.concepto ? g.concepto : "", placeholder: "Por ejemplo: pedido de tintes de noviembre" })),
    h("div", { class: "fila" }, h("label", {}, "Total con IVA (€)", total), h("label", {}, "IVA de la factura", iva)),
    desglose,
    h("div", { class: "fila" },
      h("label", {}, "Número de factura", h("input", { name: "numero_factura", maxlength: 40, value: g && g.numero_factura ? g.numero_factura : "" })),
      h("label", {}, "Forma de pago", forma)),
    r.puede_adjuntar ? h("label", {}, g && g.tiene_adjunto ? "Factura (PDF o foto; si no eliges otra, se queda la que tenía)" : "Factura (PDF o foto)", archivo)
      : h("p", { class: "tenue pequeno" }, "Para adjuntar facturas, el programa necesita su carpeta de archivos."),
    h("p", { class: "tenue pequeno" }, "Si la factura lleva dos tipos de IVA, apúntala en dos líneas."),
    h("div", { class: "acciones" }, h("button", { type: "button", class: "secundario", onclick: cierraDialogo }, "Cancelar"), h("button", { type: "submit" }, g ? "Guardar corrección" : "Apuntar gasto")));
  form.addEventListener("submit", intenta(async (ev) => {
    ev.preventDefault();
    const c = aCent(total.value);
    if (!Number.isFinite(c) || c <= 0) throw new Error("Escribe el total de la factura, por ejemplo 145,20.");
    const fich = archivo.files && archivo.files[0];
    if (fich && fich.size > 8 * 1024 * 1024) throw new Error("La factura pasa de 8 MB: haz la foto más pequeña o guarda el PDF de nuevo.");
    const cuerpo = { fecha: valor(form, "fecha"), categoria: cat.value, proveedor: valor(form, "proveedor"), concepto: valor(form, "concepto") || null,
      numero_factura: valor(form, "numero_factura") || null, total_cent: c, tipo_iva_bp: Number(iva.value), forma_pago: forma.value || null,
      adjunto_base64: fich ? await leeArchivo(fich) : null };
    await api("POST", g ? `/api/gastos/${g.id}/corregir` : "/api/gastos", cuerpo);
    cierraDialogo(); avisa(g ? "Gasto corregido." : `Gasto apuntado: ${euros(c)}.`); alGuardar();
  }));
  abreDialogo(form);
  form.elements.proveedor.focus();
}

async function dialogoDetalleGasto(g, r, alCambiar) {
  let vista = null;
  if (g.tiene_adjunto) {
    const resp = await fetch(`/api/gastos/${g.id}/documento`, { headers: { Authorization: "Bearer " + estado.token } });
    if (resp.ok) {
      const blob = await resp.blob();
      if (blob.type.startsWith("image/")) vista = h("img", { class: "documento-gasto", src: URL.createObjectURL(blob), alt: `Factura de ${g.proveedor}` });
    }
  }
  const datos = [["Fecha", fecha(g.fecha)], ["Categoría", g.categoria_nombre], ["Concepto", g.concepto || "—"], ["Número de factura", g.numero_factura || "—"],
    ["Base", euros(g.base_cent)], [`IVA (${porcentaje(g.tipo_iva_bp)})`, euros(g.cuota_cent)], ["Total", euros(g.total_cent)],
    ["Forma de pago", NOMBRE_FORMA_GASTO[g.forma_pago] || "—"], ["Apuntado", `${fechaHora(g.apuntado_en.slice(0, 16))} por ${g.apuntado_por}`]];
  abreDialogo(h("h2", {}, g.proveedor),
    g.borrado_en ? h("p", { class: "alerta" }, `Borrado el ${fechaHora(g.borrado_en.slice(0, 16))}: ${g.motivo_borrado}. No cuenta en los totales.`) : null,
    h("dl", { class: "cuenta-efectivo datos-gasto" }, datos.map(([k, v]) => h("div", {}, h("dt", {}, k), h("dd", {}, v)))),
    vista,
    h("div", { class: "acciones" },
      g.tiene_adjunto ? h("button", { type: "button", class: "secundario", onclick: intenta(() => descargaApi(`/api/gastos/${g.id}/documento`, `factura-gasto-${g.id}${vista ? "" : ".pdf"}`, "Factura descargada.")) }, "Descargar factura") : h("span", { class: "pastilla aviso" }, "Sin factura adjunta"),
      g.borrado_en ? null : h("button", { type: "button", class: "secundario peligro-suave", onclick: () => dialogoBorrarGasto(g, alCambiar) }, "Borrar"),
      g.borrado_en ? null : h("button", { type: "button", class: "secundario", onclick: () => dialogoGasto(g, r, alCambiar) }, "Corregir"),
      h("button", { type: "button", onclick: cierraDialogo }, "Cerrar")));
}

function dialogoBorrarGasto(g, alCambiar) {
  const form = h("form", {},
    h("h2", {}, "Borrar este gasto"),
    h("ul", { class: "efectos" }, h("li", {}, `${g.proveedor} · ${euros(g.total_cent)} del ${fecha(g.fecha)}`), h("li", {}, "Deja de contar en los totales y en el resumen de impuestos."), h("li", {}, "Queda guardado con el motivo: se puede ver con «Ver también los borrados».")),
    h("label", {}, "Motivo", h("input", { name: "motivo", required: true, minlength: 3, maxlength: 200, placeholder: "Por ejemplo: apuntado dos veces" })),
    h("div", { class: "acciones" }, h("button", { type: "button", class: "secundario", onclick: cierraDialogo }, "Volver"), h("button", { type: "submit", class: "peligro" }, "Borrar gasto")));
  form.addEventListener("submit", intenta(async (ev) => {
    ev.preventDefault();
    await api("POST", `/api/gastos/${g.id}/borrar`, { motivo: valor(form, "motivo") });
    cierraDialogo(); avisa("Gasto borrado. Sigue guardado con su motivo."); alCambiar();
  }));
  abreDialogo(form);
  form.elements.motivo.focus();
}

// --- Impuestos (orientativo) ---
async function vistaImpuestos() {
  const hoy = hoyISO();
  if (!estado.trimestre) estado.trimestre = trimestreDe(hoy);
  const tr = estado.trimestre;
  const r = await api("GET", `/api/impuestos?anio=${tr.anio}&trimestre=${tr.t}`);
  const repinta = () => { if (estado.vista === "informes") pintaInformes(); };
  const anioHoy = Number(hoy.slice(0, 4));
  const anios = h("select", { class: "anio-impuestos", "aria-label": "Año", onchange: (ev) => { estado.trimestre = { ...tr, anio: Number(ev.target.value) }; repinta(); } },
    [anioHoy, anioHoy - 1, anioHoy - 2].map((a) => h("option", { value: String(a), selected: a === tr.anio ? true : null }, String(a))));
  const filtros = h("div", { class: "filtros-agenda filtros-facturas no-imprimir" },
    h("div", { class: "chips" }, [1, 2, 3, 4].map((t) => h("button", { type: "button", class: `chip${tr.t === t ? " activa" : ""}`, "aria-pressed": String(tr.t === t), onclick: () => { estado.trimestre = { ...tr, t }; repinta(); } }, `${t}.º trimestre`))),
    anios,
    botonCsv(`/api/impuestos.csv?anio=${tr.anio}&trimestre=${tr.t}`, `resumen-${tr.anio}-${tr.t}T.csv`, "Para la gestoría (CSV)"),
    h("button", { type: "button", class: "secundario", onclick: () => window.print() }, "Imprimir o guardar como PDF"));
  const fila = (k, v, clase = "") => h("div", { class: clase }, h("dt", {}, k), h("dd", {}, v));
  const exenta = r.situacion_iva === "exenta";
  const iva = h("section", { class: "tarjeta" },
    h("h2", {}, "IVA del trimestre"),
    h("p", { class: `aviso-impuestos ${r.situacion_iva === "con_iva" ? "" : "ambar"}` }, r.aviso),
    h("dl", { class: "cuenta-efectivo cuenta-impuestos" },
      // R11 (F2): con certificaciones de obra hay ventas al 10 % y al 21 %: una fila por tipo, y aparte las de
      // inversión del sujeto pasivo (Ley 37/1992, art. 84.Uno.2.º f), sin cuota.
      (r.ventas.por_tipo || []).length > 1 ? r.ventas.por_tipo.map((x) => fila(`Ventas con IVA (base, al ${porcentaje(x.tipo_iva_bp)})`, euros(x.base_cent)))
        : fila(`Ventas con IVA (base, al ${porcentaje((r.ventas.por_tipo || [])[0]?.tipo_iva_bp ?? r.ventas.tipo_iva_bp)})`, euros(r.ventas.base_cent)),
      r.ventas.inversion_sp_cent ? fila("Con inversión del sujeto pasivo (base, sin cuota: la declara quien la recibe)", euros(r.ventas.inversion_sp_cent)) : null,
      fila("IVA de tus ventas (repercutido)", euros(r.iva_repercutido_cent)),
      r.ventas.exento_cent ? fila("Ventas exentas de IVA", euros(r.ventas.exento_cent)) : null,
      r.ventas.coches && r.ventas.coches.rebu_cent ? fila("Coches vendidos en REBU (su IVA es solo el del margen)", euros(r.ventas.coches.rebu_cent)) : null,  // K3
      fila(r.ventas.coches ? "IVA de tus gastos, compras y gastos de coches (soportado)" : "IVA de tus gastos (soportado)", euros(r.iva_soportado_cent)),
      exenta ? null : fila(r.situacion_iva === "mixta" ? "Resultado sin aplicar la prorrata" : "Resultado orientativo", euros(r.resultado_iva_cent), "total")),
    h("p", { class: "tenue pequeno" }, `Plazo habitual del modelo 303 de este trimestre: ${r.plazo_303}.`));
  const cuentas = h("section", { class: "tarjeta" },
    h("h2", {}, "Ingresos y gastos"),
    h("dl", { class: "cuenta-efectivo cuenta-impuestos" },
      fila("Ingresos sin IVA", euros(r.ingresos_cent)),
      fila(exenta ? "Gastos (con su IVA, que no se recupera)" : "Gastos sin IVA", euros(r.gastos_cent)),
      fila("Diferencia del trimestre", euros(r.diferencia_cent), `total ${r.diferencia_cent < 0 ? "negativo" : ""}`),
      fila(`Acumulado del año (${rangoFechas(r.acumulado.desde, r.acumulado.hasta)})`, euros(r.acumulado.diferencia_cent))),
    h("p", { class: "tenue pequeno" }, "La diferencia acumulada es la base que suele mirar la gestoría para el pago fraccionado si el centro es de un autónomo; aquí no se calcula."));
  const maxCat = Math.max(1, ...r.gastos_por_categoria.map((c) => c.total_cent));
  const cats = h("section", { class: "tarjeta" },
    h("div", { class: "titulo-bloque" }, h("h2", {}, "Gastos del trimestre"), h("button", { type: "button", class: "secundario no-imprimir", onclick: () => { estado.pestanaInformes = "gastos"; estado.rangoGastos = { clave: null, desde: r.desde, hasta: r.hasta < hoy ? r.hasta : hoy }; pintaInformes(); } }, "Ver los gastos")),
    r.gastos_por_categoria.length ? h("div", { class: "lista-barras" }, r.gastos_por_categoria.map((c) => h("div", { class: "fila-barra compacta" },
      h("span", { class: "nombre-barra" }, h("strong", {}, c.nombre), h("span", { class: "tenue pequeno" }, `IVA ${euros(c.cuota_cent)}`)),
      barraHorizontal([[c.total_cent, "producto"]], maxCat), h("span", { class: "num importe" }, euros(c.total_cent)))))
      : h("div", { class: "vacio-grande" }, h("strong", {}, "Sin gastos apuntados en este trimestre"), h("span", { class: "tenue" }, "Sin gastos, el resumen solo cuenta las ventas."),
        h("button", { type: "button", onclick: () => { estado.pestanaInformes = "gastos"; pintaInformes(); } }, "Apuntar gastos")));
  return h("div", { class: "informe" }, filtros,
    h("p", { class: "solo-imprimir" }, `${estado.cat.centro.nombre} · Resumen del ${tr.t}.º trimestre de ${tr.anio}`),
    h("div", { class: "aviso-orientativo" }, h("strong", {}, r.nota.split(":")[0] + ":"), r.nota.slice(r.nota.indexOf(":") + 1)),
    avisoSinFactura(r.sin_factura, true),
    h("div", { class: "columnas-informe" }, iva, cuentas), cats);
}


// ---------- cuotas (fit, F2: FT3) ----------
// Caja › Cuotas: los recibos del mes con su factura, generar las cuotas, preparar la remesa SEPA (el fichero se
// descarga; nada se manda al banco), tarifas y datos de cobro del centro. En la ficha: cuota, mandato y recibos.
function mesISO(desplaza = 0) { const d = new Date(hoyISO() + "T12:00"); d.setDate(1); d.setMonth(d.getMonth() + desplaza); return d.toISOString().slice(0, 7); }
function nombreMes(p) { return `${MESES[Number(p.slice(5, 7)) - 1]} de ${p.slice(0, 4)}`; }

async function descargaArchivo(ruta, nombre) {
  const resp = await fetch(ruta, { headers: { Authorization: "Bearer " + estado.token } });
  if (!resp.ok) { let m = "No se ha podido descargar."; try { m = (await resp.json()).detalle || m; } catch { /* nada */ } throw new Error(m); }
  const url = URL.createObjectURL(await resp.blob());
  const a = h("a", { href: url, download: nombre });
  document.body.append(a); a.click(); a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

function pastillaRecibo(r) {
  if (r.rectificado && (r.estado === "pendiente" || (r.estado === "devuelto" && !r.deuda_cobrada_en))) return h("span", { class: "pastilla gris" }, "Factura rectificada: no se cobra");
  if (r.estado === "devuelto") return r.deuda_cobrada_en ? h("span", { class: "pastilla conf", title: r.motivo_texto || "" }, "Devuelto · pagado en recepción")
    : h("span", { class: "pastilla mal", title: r.motivo_texto || "" }, `Devuelto${r.motivo_texto ? ` · ${r.motivo_texto.toLowerCase()}` : ""}`);
  if (r.estado === "remesado") return r.cargado ? h("span", { class: "pastilla ok" }, `Cargado el ${fecha(r.fecha_cobro)}`) : h("span", { class: "pastilla conf" }, `En remesa · cargo el ${fecha(r.fecha_cobro)}`);
  return r.mandato_revocado ? h("span", { class: "pastilla mal" }, "Sin mandato") : h("span", { class: "pastilla aviso" }, "Por remesar");
}

async function vistaCuotas() {
  if (!estado.periodoCuotas) estado.periodoCuotas = mesISO(0);
  const r = await api("GET", `/api/cuotas?periodo=${estado.periodoCuotas}`);
  const recarga = () => { if (estado.vista === "caja") pintaCaja(); };
  const chips = h("div", { class: "chips" }, [[mesISO(-1), "Mes pasado"], [mesISO(0), "Este mes"], [mesISO(1), "Mes que viene"]].map(([p, t]) =>
    h("button", { type: "button", class: `chip${estado.periodoCuotas === p ? " activa" : ""}`, "aria-pressed": String(estado.periodoCuotas === p), onclick: () => { estado.periodoCuotas = p; pintaCaja(); } }, t)));
  const t = r.totales;
  const cifras = h("div", { class: "kpis kpis-facturas" },
    [["Socios con cuota", String(r.socios_con_cuota)], [`Recibos de ${r.nombre_mes}`, String(t.recibos)], ["Importe del mes", euros(t.importe_cent)], ["Por remesar (todos los meses)", `${r.remesables.recibos} · ${euros(r.remesables.importe_cent)}`]].map(([e, v]) =>
      h("div", { class: "kpi estatico" }, h("span", { class: "tenue" }, e), h("strong", {}, v))));
  const generar = r.por_generar ? h("button", { type: "button", onclick: intenta(async () => {
    if (!await confirma(`¿Generar las cuotas de ${r.nombre_mes}?`, [`Se crean ${plural(r.por_generar, "recibo", "recibos")}, cada uno con su factura simplificada de la serie C.`, "Lo que ya está generado no se repite."], "Generar cuotas")) return;
    const g = await api("POST", "/api/cuotas/generar", { periodo: r.periodo });
    avisa(`${plural(g.creados, "recibo generado", "recibos generados")} por ${euros(g.total_cent)}.`); recarga();
  }) }, `Generar las cuotas de ${r.nombre_mes} (${r.por_generar})`) : null;
  const sinMandato = r.sin_mandato.length ? h("div", { class: "alerta" },
    h("strong", {}, `${plural(r.sin_mandato.length, "socio", "socios")} con cuota y sin mandato vigente: no se le puede cobrar por el banco.`),
    h("div", { class: "acciones-fila" }, r.sin_mandato.map((x) => h("button", { type: "button", class: "enlace", onclick: () => abreFicha(x.cliente_id) }, x.cliente)))) : null;
  const abrir = (x) => intenta(async () => muestraFactura(await api("GET", `/api/facturas/${x.factura_id}`), recarga));
  const tabla = r.recibos.length ? h("table", { class: "tabla-tickets tabla-recibos" },
    h("thead", {}, h("tr", {}, h("th", {}, "Socio"), h("th", {}, "Tarifa"), h("th", {}, "Factura"), h("th", { class: "num" }, "Importe"), h("th", {}, "Estado"))),
    h("tbody", {}, r.recibos.map((x) => h("tr", { tabindex: "0", onclick: abrir(x), onkeydown: (ev) => { if (ev.key === "Enter") abrir(x)(); } },
      h("td", { class: "concepto-ticket" }, h("strong", {}, x.cliente)),
      h("td", {}, x.tarifa),
      h("td", {}, h("span", { class: "codigo" }, x.factura)),
      h("td", { class: "num importe" }, euros(x.importe_cent)),
      h("td", {}, pastillaRecibo({ ...x, motivo_texto: r.motivos_devolucion[x.motivo_devolucion] }),
        x.cargado ? h("button", { type: "button", class: "enlace pequeno accion-al-pasar", onclick: (ev) => { ev.stopPropagation(); dialogoDevolucion(x, r.motivos_devolucion, recarga); } }, "El banco lo devolvió") : null)))))
    : h("div", { class: "vacio-grande" }, h("strong", {}, `Aún no hay recibos de ${r.nombre_mes}`),
      h("span", { class: "tenue" }, r.por_generar ? "Genera las cuotas del mes: cada socio con su recibo y su factura." : "Da de alta la cuota de un socio desde su ficha (con su mandato SEPA firmado) y aparecerá aquí."));
  const deudas = r.deudas.length ? h("div", { class: "alerta" },
    h("strong", {}, `${plural(r.deudas.length, "socio debe", "socios deben")} recibos devueltos: ${euros(r.deudas.reduce((t, x) => t + x.debe_cent, 0))}`),
    h("ul", { class: "lista-deudas" }, r.deudas.map((x) => h("li", {},
      h("button", { type: "button", class: "enlace", onclick: () => abreFicha(x.cliente_id) }, x.cliente),
      ` · ${x.recibos.map((y) => `${nombreMes(y.periodo)} (${y.motivo_texto.toLowerCase()})`).join(", ")} · ${euros(x.debe_cent)} `,
      x.telefono ? h("a", { href: enlaceWhatsApp(x.telefono, x.whatsapp), target: "_blank", rel: "noopener" }, "WhatsApp") : null, " ",
      h("button", { type: "button", class: "enlace", onclick: () => dialogoCobrarDeuda(x, recarga) }, "Cobrar"))))) : null;
  return h("div", {},
    h("div", { class: "filtros-agenda filtros-facturas" }, chips, generar),
    cifras, deudas, sinMandato,
    h("div", { class: "caja-dia" }, h("section", { class: "tarjeta" }, h("h2", {}, `Recibos de ${r.nombre_mes}`), tabla),
      h("div", { class: "columna-cuotas" }, panelRemesa(r, recarga), panelTarifas(r, recarga), panelAcreedor(r, recarga))));
}

// Fit (F3, FT4): el banco devolvió un recibo. Se apunta con el motivo que da el banco; la deuda sale en la ficha,
// en el pase de lista y en «Hoy», y se cobra en recepción.
function dialogoDevolucion(x, motivos, alTerminar) {
  const form = h("form", {},
    h("p", {}, `${x.cliente} · ${x.factura || ""} · ${euros(x.importe_cent)}`),
    h("label", {}, "Motivo que da el banco", h("select", { name: "motivo", required: true }, Object.entries(motivos).map(([k, v]) => h("option", { value: k }, `${v} (${k})`)))),
    h("label", {}, "Nota (opcional)", h("input", { name: "nota", maxlength: 200, placeholder: "Ha cambiado de banco, llamará…" })),
    h("ul", { class: "efectos" }, h("li", {}, "El recibo queda devuelto y el socio, con esa deuda en su ficha."), h("li", {}, "Sale en «Hoy» con un WhatsApp escrito para avisarle (lo mandas tú)."), h("li", {}, "La factura del mes no cambia: el socio la paga en recepción.")),
    h("div", { class: "acciones" }, h("button", { type: "button", class: "secundario", onclick: cierraDialogo }, "Volver"), h("button", { type: "submit", class: "peligro" }, "Apuntar devolución")));
  form.addEventListener("submit", intenta(async (ev) => {
    ev.preventDefault();
    const r = await api("POST", `/api/recibos/${x.id}/devuelto`, { motivo: valor(form, "motivo"), nota: valor(form, "nota") || null });
    cierraDialogo();
    avisa(`Recibo devuelto apuntado: debe ${euros(r.debe_cent)}.${r.revisar_mandato ? " Con ese motivo el próximo también fallará: pídele otra cuenta y apunta un mandato nuevo." : ""}`, "atencion");
    await alTerminar();
  }));
  abreDialogo(h("h2", {}, "El banco devolvió el recibo"), form);
}

function dialogoCobrarDeuda(x, alTerminar) {
  const pendientes = x.recibos;
  const form = h("form", {},
    h("p", {}, `${x.cliente} debe ${euros(x.debe_cent)}.`),
    h("fieldset", { class: "lista-check" }, h("legend", {}, "Qué paga"), pendientes.map((y) => h("label", { class: "check" }, h("input", { type: "checkbox", name: "recibo", value: String(y.id), checked: true }), ` ${nombreMes(y.periodo)} · ${euros(y.importe_cent)}`))),
    h("label", {}, "Cómo paga", h("select", { name: "forma" }, ["efectivo", "tarjeta", "bizum", "transferencia"].map((f) => h("option", { value: f }, NOMBRE_FORMA[f])))),
    h("p", { class: "tenue pequeno" }, "Entra en la caja de hoy por su forma de pago. No se hace otro ticket: la factura de ese mes ya existe."),
    h("div", { class: "acciones" }, h("button", { type: "button", class: "secundario", onclick: cierraDialogo }, "Volver"), h("button", { type: "submit" }, "Cobrar")));
  form.addEventListener("submit", intenta(async (ev) => {
    ev.preventDefault();
    const ids = [...form.querySelectorAll("input[name=recibo]:checked")].map((i) => Number(i.value));
    if (!ids.length) throw new Error("Marca al menos un recibo.");
    let r = null;
    for (const id of ids) r = await api("POST", `/api/recibos/${id}/cobrar`, { forma: valor(form, "forma") });
    cierraDialogo();
    avisa(r.debe_cent ? `Cobrado. Aún debe ${euros(r.debe_cent)}.` : "Cobrado: ya no debe nada.");
    await alTerminar();
  }));
  abreDialogo(h("h2", {}, "Cobrar recibos devueltos"), form);
}

// G2: con el esquema oficial y el validador (D-049) cada remesa se comprueba antes de prepararse y de descargarse;
// sin ellos, el aviso lo dice y no se rompe nada.
function avisoValidacionSepa(v) {
  if (v && v.estado === "listo") return h("p", { class: "aviso-mini ok" }, v.texto);
  return h("p", { class: "alerta" }, h("strong", {}, "Remesa sin validar con el esquema oficial. "),
    "El fichero sigue la estructura de pain.008.001.02, pero no se ha comprobado con el esquema oficial de ISO 20022: no lo subas a un banco de verdad.",
    v && v.texto ? h("span", { class: "tenue pequeno bloque" }, v.texto.replace(/^Remesa sin validar con el esquema oficial: /, "Motivo: ")) : null);
}

function panelRemesa(r, recarga) {
  const listo = r.acreedor.configurado;
  let form = null;
  if (r.remesables.recibos && listo) {
    form = h("form", { class: "form-mandato" },
      h("span", { class: "tenue pequeno" }, "Fecha de cargo en la cuenta de los socios"),
      campoFecha("fecha", sumarDias(hoyISO(), 5), { etiqueta: "Fecha de cargo en la cuenta de los socios", desde: sumarDias(hoyISO(), 1) }),
      h("p", { class: "tenue pequeno" }, "Tu banco te dice con cuántos días de antelación tienes que subirle la remesa."),
      h("button", { type: "submit", class: r.por_generar ? "secundario" : null }, `Preparar remesa · ${plural(r.remesables.recibos, "recibo", "recibos")}`));
    form.addEventListener("submit", intenta(async (ev) => {
      ev.preventDefault();
      const f = valor(form, "fecha");
      if (!await confirma("¿Preparar la remesa?", [`${plural(r.remesables.recibos, "recibo", "recibos")} por ${euros(r.remesables.importe_cent)}, con cargo el ${fecha(f)}.`, "Se descarga el fichero en este ordenador: súbelo tú a la banca de empresa. El programa no se conecta con ningún banco."], "Preparar y descargar")) return;
      const rem = await api("POST", "/api/remesas", { fecha_cobro: f });
      await descargaArchivo(`/api/remesas/${rem.id}.xml`, rem.nombre);
      avisa(rem.validacion === "valida" ? `Remesa descargada: ${rem.nombre}. Cumple el esquema oficial.` : `Remesa descargada: ${rem.nombre}. Remesa sin validar con el esquema oficial: no la subas a un banco de verdad.`); recarga();
    }));
  }
  const lista = r.remesas.length ? h("ul", { class: "lista-remesas" }, r.remesas.map((x) => h("li", {},
    h("div", { class: "quien" }, h("strong", {}, `Cargo el ${fecha(x.fecha_cobro)}`), h("span", { class: "tenue pequeno" }, `${plural(x.recibos, "recibo", "recibos")} · ${euros(x.total_cent)} · ${x.creada_por}`)),
    x.anulada_en ? h("span", { class: "pastilla gris" }, "Anulada")
      : h("div", { class: "acciones-fila" },
        x.fecha_cobro <= hoyISO() ? h("span", { class: "pastilla ok" }, "Cargada") : h("span", { class: "pastilla conf" }, "Por cargar"),
        h("button", { type: "button", class: "secundario pequeno", onclick: intenta(async () => { await descargaArchivo(`/api/remesas/${x.id}.xml`, `remesa-${String(x.id).padStart(5, "0")}-cargo-${x.fecha_cobro}.xml`); avisa("Fichero descargado."); }) }, "Descargar"),
        x.fecha_cobro > hoyISO() ? h("button", { type: "button", class: "peligro pequeno", onclick: intenta(async () => {
          if (!await confirma("¿Anular esta remesa?", ["Hazlo solo si no la has subido al banco.", `Sus ${plural(x.recibos, "recibo vuelve", "recibos vuelven")} a quedar por remesar.`], "Seguir", true)) return;
          const motivo = await pideTexto("Motivo de la anulación", "Queda apuntado en la remesa.", "Motivo");
          if (!motivo) return;
          await api("POST", `/api/remesas/${x.id}/anular`, { motivo }); avisa("Remesa anulada."); recarga();
        }) }, "Anular") : null)))) : h("p", { class: "tenue" }, "Todavía no has preparado ninguna remesa.");
  return h("section", { class: "tarjeta" }, h("h2", {}, "Remesa al banco"),
    !listo ? h("p", { class: "alerta" }, "Faltan el identificador de acreedor y el IBAN del centro (abajo). Sin ellos no se prepara la remesa.") : null,
    form || (listo ? h("p", { class: "tenue" }, "No hay recibos por remesar.") : null),
    avisoValidacionSepa(r.validacion_sepa),
    h("h3", {}, "Últimas remesas"), lista);
}

// Pide un texto en una ventana (motivo de anular). Devuelve el texto o null.
function pideTexto(titulo, explicacion, etiqueta) {
  return new Promise((resolver) => {
    const form = h("form", {}, h("h2", {}, titulo), h("p", {}, explicacion),
      h("label", {}, etiqueta, h("input", { name: "texto", required: true, minlength: 5, maxlength: 200 })),
      h("div", { class: "acciones" }, h("button", { type: "button", class: "secundario", onclick: () => { cierraDialogo(); resolver(null); } }, "Cancelar"), h("button", { type: "submit", class: "peligro" }, "Anular")));
    form.addEventListener("submit", (ev) => { ev.preventDefault(); const v = valor(form, "texto"); cierraDialogo(); resolver(v); });
    abreDialogo(form);
  });
}

function panelTarifas(r, recarga) {
  const filas = r.tarifas.length ? h("ul", { class: "lista-remesas" }, r.tarifas.map((x) => h("li", {},
    h("div", { class: "quien" }, h("strong", {}, x.nombre), h("span", { class: "tenue pequeno" }, `${euros(x.importe_cent)} al mes · ${plural(x.socios, "socio", "socios")}`)),
    x.activa ? null : h("span", { class: "pastilla gris" }, "No se ofrece"),
    esDireccion() ? h("button", { type: "button", class: "enlace pequeno", onclick: intenta(async () => {
      await api("PATCH", `/api/tarifas/${x.id}`, { activa: !x.activa }); recarga();
    }) }, x.activa ? "Dejar de ofrecer" : "Volver a ofrecer") : null)))
    : h("p", { class: "tenue" }, esDireccion() ? "Crea la primera tarifa: por ejemplo «Ilimitada»." : "Dirección todavía no ha puesto las tarifas.");
  let nueva = null;
  if (esDireccion()) {
    nueva = h("details", { class: "bloque-caja" }, h("summary", {}, "Nueva tarifa"),
      h("form", { class: "fila" },
        h("label", {}, "Nombre", h("input", { name: "nombre", required: true, maxlength: 60 })),
        h("label", {}, "Cuota al mes (€)", h("input", { name: "importe", required: true, inputmode: "decimal" })),
        h("button", { type: "submit", class: "secundario" }, "Crear tarifa")));
    const f = nueva.querySelector("form");
    f.addEventListener("submit", intenta(async (ev) => {
      ev.preventDefault();
      const c = aCent(valor(f, "importe"));
      if (!(c > 0)) throw new Error("Escribe la cuota en euros, por ejemplo 49,00.");
      await api("POST", "/api/tarifas", { nombre: valor(f, "nombre"), importe_cent: c }); avisa("Tarifa creada."); recarga();
    }));
  }
  return h("section", { class: "tarjeta" }, h("h2", {}, "Tarifas"), filas, nueva,
    h("p", { class: "tenue pequeno" }, "Cambiar el precio de una tarifa vale para las altas nuevas; quien ya está dado de alta sigue pagando lo suyo."));
}

function panelAcreedor(r, recarga) {
  const a = r.acreedor;
  if (!esDireccion()) {
    return h("section", { class: "tarjeta" }, h("h2", {}, "Datos de cobro del centro"),
      a.configurado ? h("dl", { class: "cuenta-efectivo" }, h("div", {}, h("dt", {}, "Identificador de acreedor"), h("dd", {}, a.identificador)), h("div", {}, h("dt", {}, "Cuenta"), h("dd", {}, a.iban)))
        : h("p", { class: "tenue" }, "Los pone dirección."));
  }
  const form = h("form", {},
    h("label", {}, "Identificador de acreedor SEPA", h("input", { name: "identificador", value: a.identificador || "", required: true, maxlength: 40, placeholder: a.sugerido || "ES00000B00000000" })),
    a.sugerido && !a.configurado ? h("p", { class: "tenue pequeno" }, `Calculado con el NIF del centro: ${a.sugerido}. Confírmalo con tu banco (algunos usan otro sufijo).`) : null,
    h("label", {}, "IBAN donde cobra el centro", h("input", { name: "iban", value: a.iban || "", required: true, maxlength: 42, inputmode: "text", autocomplete: "off" })),
    h("label", {}, "BIC (si te lo pide tu banco)", h("input", { name: "bic", value: a.bic || "", maxlength: 11 })),
    h("button", { type: "submit", class: "secundario" }, "Guardar datos de cobro"));
  if (a.sugerido && !a.configurado) form.elements.identificador.value = a.sugerido;
  form.addEventListener("submit", intenta(async (ev) => {
    ev.preventDefault();
    await api("PUT", "/api/sepa/acreedor", { identificador: valor(form, "identificador"), iban: valor(form, "iban"), bic: valor(form, "bic") || null });
    avisa("Datos de cobro guardados."); recarga();
  }));
  return h("section", { class: "tarjeta" }, h("h2", {}, "Datos de cobro del centro"), form);
}

// Ficha del socio: su cuota, su mandato SEPA (IBAN tapado) y sus últimos recibos.
function bloqueCuotaSocio(c) {
  const caja = h("div", {}, h("p", { class: "cargando" }, "Cargando…"));
  const carga = intenta(async () => {
    const r = await api("GET", `/api/clientes/${c.id}/cuota`);
    const partes = [];
    const pendientes = r.recibos.filter((x) => x.estado === "devuelto" && !x.deuda_cobrada_en && !x.rectificado);
    if (r.debe_cent) partes.push(h("div", { class: "alerta deuda" }, h("strong", {}, `Debe ${euros(r.debe_cent)} de recibos devueltos`),
      h("span", {}, pendientes.map((x) => `${nombreMes(x.periodo)} (${(x.motivo_texto || "").toLowerCase()})`).join(", ")),
      h("button", { type: "button", class: "enlace", onclick: () => dialogoCobrarDeuda({ cliente: `${c.nombre} ${c.apellidos || ""}`.trim(), debe_cent: r.debe_cent, recibos: pendientes }, carga) }, "Cobrar en recepción")));
    if (r.mandato) {
      partes.push(h("dl", { class: "cuenta-efectivo" },
        h("div", {}, h("dt", {}, "Mandato"), h("dd", {}, h("span", { class: "codigo" }, r.mandato.referencia), ` · firmado el ${fecha(r.mandato.fecha_firma)}`)),
        h("div", {}, h("dt", {}, "Cuenta"), h("dd", {}, `${r.mandato.iban} · ${r.mandato.titular}`))),
      h("div", { class: "acciones-fila" }, h("button", { type: "button", class: "peligro pequeno", onclick: intenta(async () => {
        if (!await confirma(`¿Retirar la domiciliación de ${c.nombre}?`, ["El mandato queda revocado y sus recibos pendientes no entran en ninguna remesa.", "Para volver a domiciliar hace falta un mandato nuevo firmado."], "Revocar mandato", true)) return;
        await api("POST", `/api/clientes/${c.id}/mandato/revocar`); avisa("Mandato revocado."); carga();
      }) }, "Revocar mandato")));
    } else {
      const f = h("form", { class: "form-mandato" },
        h("p", { class: "tenue" }, "Para cobrarle la cuota por el banco, el socio firma la orden de domiciliación (mandato SEPA) y la apuntas aquí."),
        h("label", {}, "Titular de la cuenta", h("input", { name: "titular", required: true, maxlength: 70, value: `${c.nombre} ${c.apellidos || ""}`.trim() })),
        h("label", {}, "IBAN", h("input", { name: "iban", required: true, maxlength: 42, autocomplete: "off", placeholder: "ES00 0000 0000 0000 0000 0000" })),
        h("span", { class: "tenue pequeno" }, "Fecha de firma"),
        campoFecha("firma", hoyISO(), { etiqueta: "Fecha de firma", hasta: hoyISO() }),
        h("button", { type: "submit", class: "secundario" }, "Apuntar mandato"));
      f.addEventListener("submit", intenta(async (ev) => {
        ev.preventDefault();
        const m = await api("POST", `/api/clientes/${c.id}/mandato`, { titular: valor(f, "titular"), iban: valor(f, "iban"), fecha_firma: valor(f, "firma") });
        avisa(`Mandato ${m.referencia} apuntado.`); carga();
      }));
      partes.push(f);
    }
    const cu = r.cuota;
    if (cu && (!cu.hasta || cu.hasta >= hoyISO())) {
      partes.push(h("div", { class: "cuota-actual" }, h("div", { class: "quien" }, h("strong", {}, `${cu.tarifa} · ${euros(cu.importe_cent)}/mes`),
        cu.motivo_especial ? h("span", { class: "tenue pequeno" }, `Precio especial (la tarifa es ${euros(cu.importe_tarifa_cent)}): ${cu.motivo_especial}`) : null,
        h("span", { class: "tenue pequeno" }, cu.hasta ? `Desde el ${fecha(cu.desde)} · de baja después del ${fecha(cu.hasta)}` : `Desde el ${fecha(cu.desde)}`)),
        cu.hasta ? h("span", { class: "pastilla aviso" }, "Baja pedida") : h("button", { type: "button", class: "secundario pequeno", onclick: intenta(async () => {
          const ultimo = mesISO(0);
          if (!await confirma(`¿Dar de baja la cuota de ${c.nombre}?`, [`Paga hasta ${nombreMes(ultimo)} incluido; desde el mes siguiente ya no se le genera recibo.`], "Dar de baja")) return;
          await api("POST", `/api/clientes/${c.id}/cuota/baja`, { ultimo_mes: ultimo }); avisa("Baja apuntada."); carga();
        }) }, "Dar de baja")));
    } else if (r.mandato && r.tarifas.length) {
      const f = h("form", { class: "fila" },
        h("label", {}, "Tarifa", h("select", { name: "tarifa" }, r.tarifas.map((t) => h("option", { value: t.id }, `${t.nombre} · ${euros(t.importe_cent)}/mes`)))),
        campoFecha("desde", hoyISO().slice(0, 8) + "01", { etiqueta: "Desde" }),
        r.puede_precio_especial ? h("details", { class: "bloque-plegable" }, h("summary", {}, "Precio especial"),
          h("label", {}, "Importe al mes (€)", h("input", { name: "especial", inputmode: "decimal", placeholder: "39,00" })),
          h("label", {}, "Motivo", h("input", { name: "motivo", maxlength: 120, placeholder: "Familiar de otro socio, estudiante…" }))) : null,
        h("button", { type: "submit" }, "Dar de alta la cuota"));
      f.addEventListener("submit", intenta(async (ev) => {
        ev.preventDefault();
        const especial = r.puede_precio_especial ? valor(f, "especial") : "";
        const importe = especial ? aCent(especial) : null;
        if (especial && !(importe > 0)) throw new Error("El precio especial no es un importe válido.");
        await api("POST", `/api/clientes/${c.id}/cuota`, { tarifa_id: Number(valor(f, "tarifa")), desde: valor(f, "desde"), importe_cent: importe, motivo_especial: importe ? valor(f, "motivo") : null }); avisa("Cuota dada de alta."); carga();
      }));
      partes.push(f);
    } else if (!r.tarifas.length) partes.push(h("p", { class: "tenue" }, "No hay tarifas: las pone dirección en Caja › Cuotas."));
    partes.push(h("h3", {}, "Recibos"), r.recibos.length ? h("ul", { class: "lista-reservas" }, r.recibos.map((x) => h("li", {},
      h("div", { class: "quien" }, h("strong", {}, nombreMes(x.periodo)), h("span", { class: "tenue pequeno" }, `${x.factura} · ${euros(x.importe_cent)}`)),
      pastillaRecibo({ ...x, cargado: x.estado === "remesado" && x.fecha_cobro <= hoyISO() }),
      x.estado === "remesado" && x.fecha_cobro <= hoyISO() ? h("button", { type: "button", class: "enlace pequeno", onclick: () => dialogoDevolucion({ ...x, cliente: c.nombre }, r.motivos_devolucion, carga) }, "El banco lo devolvió") : null,
      x.estado === "devuelto" && !x.deuda_cobrada_en ? h("button", { type: "button", class: "enlace pequeno", onclick: intenta(async () => {
        if (!await confirma("¿Deshacer la devolución?", ["Solo si se apuntó por error: el recibo vuelve a estar cargado y la deuda desaparece."], "Deshacer")) return;
        await api("POST", `/api/recibos/${x.id}/deshacer-devolucion`); avisa("Devolución deshecha."); carga();
      }) }, "Deshacer") : null)))
      : h("p", { class: "tenue" }, "Todavía no tiene recibos."));
    caja.replaceChildren(...partes);
  });
  carga();
  return h("section", { class: "tarjeta" }, h("h2", {}, "Cuota y domiciliación"), caja);
}

// ---------- reformas (R1): obras y banco de precios ----------
// Obras (RE10): cada una con su cliente, dirección, tipo, estado y fechas. El dueño y la oficina las dan de alta y las
// cambian; el jefe de obra las ve todas y las mueve en el día a día (empezar, parar, seguir, terminar). Banco de
// precios (RE8): solo el dueño y la oficina (son importes), con el descompuesto de cada partida. El IVA de la obra lo
// comprueba la certificación (R3); la ficha solo dice lo que ya se sabe del art. 91.Uno.2.10.º de la Ley del IVA.
function clasePastillaObra(e) { return { presupuesto: "", aceptada: "conf", en_obra: "en", parada: "mal", terminada: "ok", cerrada: "gris", anulada: "gris" }[e] || ""; }
function pastillaObra(o) {
  return [h("span", { class: `pastilla ${clasePastillaObra(o.estado)}` }, o.estado_texto),
    o.retrasada ? h("span", { class: "pastilla mal", title: `Fin previsto el ${fecha(o.fin_previsto)}` }, " Retrasada") : null];
}
function lugarObra(o) { return [o.direccion, [o.codigo_postal, o.municipio].filter(Boolean).join(" ")].filter(Boolean).join(" · "); }
function fechasObra(o) {
  if (o.fin_real) return `${fecha(o.inicio)} → terminada el ${fecha(o.fin_real)}`;
  if (o.inicio) return `Desde el ${fecha(o.inicio)}${o.fin_previsto ? ` · fin previsto ${fecha(o.fin_previsto)}` : ""}`;
  return o.fin_previsto ? `Fin previsto ${fecha(o.fin_previsto)}` : "Sin fechas";
}

async function pintaObras() {
  if (!esGestion()) estado.subObras = "obras";
  estado.subObras ||= "obras";
  const opciones = esGestion() ? [["obras", "Obras"], ["banco", "Banco de precios"]] : [];
  const barra = opciones.length ? h("div", { class: "pestanas", role: "tablist", "aria-label": "Obras o banco de precios" }, opciones.map(([clave, texto]) =>
    h("button", { type: "button", role: "tab", class: estado.subObras === clave ? "activa" : "", "aria-selected": String(estado.subObras === clave), onclick: () => { estado.subObras = clave; pintaObras().catch((e) => avisa(e.message, true)); } }, texto))) : null;
  return estado.subObras === "banco" ? pintaBanco(barra) : pintaListaObras(barra);
}

async function pintaListaObras(barra) {
  const f = estado.filtroObras || (estado.filtroObras = { estado: "abiertas", q: "" });
  let r = await api("GET", `/api/obras?estado=${encodeURIComponent(f.estado)}&q=${encodeURIComponent(f.q)}`);
  estado.jefesObra = r.jefes; estado.tiposObra = r.tipos;
  const cuerpo = h("div", {});
  const recarga = async () => { if (estado.vista !== "obras") return; r = await api("GET", `/api/obras?estado=${encodeURIComponent(f.estado)}&q=${encodeURIComponent(f.q)}`); dibuja(); };
  const filtros = [["abiertas", "Abiertas"], ...Object.entries(r.estados), ["", "Todas"]];
  const chips = h("div", { class: "chips", role: "group", "aria-label": "Filtrar por estado" }, filtros.map(([k, t]) =>
    h("button", { type: "button", class: `chip${f.estado === k ? " activa" : ""}`, "aria-pressed": String(f.estado === k), onclick: intenta(async () => { f.estado = k; await pintaObras(); }) }, t)));
  let espera = null;
  const buscador = h("input", { type: "search", value: f.q, placeholder: "Buscar por número, obra, cliente o dirección", "aria-label": "Buscar obras", oninput: (ev) => { clearTimeout(espera); espera = setTimeout(() => { f.q = ev.target.value; recarga().catch((e) => avisa(e.message, true)); }, 250); } });
  const dibuja = () => {
    if (!r.obras.length) {
      cuerpo.replaceChildren(h("div", { class: "tarjeta vacio-grande" }, h("strong", {}, f.q || f.estado ? "Ninguna obra con ese filtro" : "Todavía no hay obras"),
        h("span", {}, esGestion() ? "Da de alta la obra desde aquí o desde la ficha del cliente: con su dirección, su tipo y sus fechas." : "Cuando la oficina dé de alta una obra, sale aquí."),
        esGestion() ? h("button", { type: "button", onclick: () => dialogoObra(null, null, abreObraNueva) }, "Nueva obra") : null));
      return;
    }
    cuerpo.replaceChildren(h("div", { class: "tarjeta" }, h("div", { class: "tabla-desliza" }, h("table", { class: "tabla-tickets tabla-obras" },
      h("thead", {}, h("tr", {}, h("th", {}, "Obra"), h("th", {}, "Cliente"), h("th", {}, "Tipo"), h("th", {}, "Estado"), h("th", {}, "Fechas"), h("th", {}, "Jefe de obra"))),
      h("tbody", {}, r.obras.map((o) => h("tr", { tabindex: 0, onclick: () => dialogoFichaObra(o.id, recarga), onkeydown: (ev) => { if (ev.key === "Enter") dialogoFichaObra(o.id, recarga); } },
        h("td", {}, h("strong", {}, o.nombre), h("span", { class: "tenue pequeno bloque" }, `${o.numero} · ${lugarObra(o)}`)),
        h("td", {}, o.cliente, o.telefono ? h("span", { class: "tenue pequeno bloque" }, tel(o.telefono)) : null),  // R11 (F10)
        h("td", { class: "tenue pequeno" }, o.tipo_texto),
        h("td", {}, pastillaObra(o)),
        h("td", { class: "pequeno" }, fechasObra(o)),
        h("td", { class: "pequeno" }, o.jefe || h("span", { class: "tenue" }, "Sin asignar")))))))));
  };
  const abreObraNueva = (res) => { recarga(); dialogoFichaObra(res.id, recarga); };
  dibuja();
  pinta(h("div", { class: "cabecera-vista" }, h("div", {}, h("h1", {}, "Obras"), h("p", { class: "tenue" }, esGestion() ? "Todas las obras de la empresa, por estado." : "Las obras de la empresa: dónde son y en qué punto están.")),
    esGestion() ? h("button", { type: "button", onclick: () => dialogoObra(null, null, abreObraNueva) }, "Nueva obra") : null),
  barra, avisoDesvios(r.desvios, recarga), h("div", { class: "filtros-obras" }, chips, buscador), cuerpo);
}

// R5 (RE4): obras abiertas con desvío de coste, solo para el dueño y la oficina.
function avisoDesvios(desvios, recarga) {
  if (!desvios || !desvios.length) return null;
  return h("section", { class: "tarjeta alerta-desvio", "aria-label": "Obras con desvío de coste" },
    h("h2", {}, desvios.length === 1 ? "Una obra se está desviando del presupuesto" : `${desvios.length} obras se están desviando del presupuesto`),
    h("ul", {}, desvios.map((d) => h("li", {}, h("button", { type: "button", class: "enlace", onclick: intenta(() => dialogoCosteObra(d.obra_id, recarga)) }, h("strong", {}, d.nombre)), ` · ${d.numero}: ${d.avisos.length > 1 ? `${d.avisos[0].replace(/\.$/, "")} (y ${d.avisos.length - 1} aviso más).` : d.avisos[0]}`))));
}

function bloqueObrasCliente(c) {
  const lista = h("div", {}, h("p", { class: "cargando" }, "Cargando…"));
  const carga = intenta(async () => {
    const r = await api("GET", `/api/clientes/${c.id}/obras`);
    estado.tiposObra = r.tipos;
    if (!estado.jefesObra) estado.jefesObra = (await api("GET", "/api/obras?estado=abiertas")).jefes;
    lista.replaceChildren(r.obras.length ? h("ul", { class: "lista-visitas lista-obras" }, r.obras.map((o) => h("li", {},
      h("button", { type: "button", class: "enlace", onclick: () => dialogoFichaObra(o.id, carga) }, h("strong", {}, `${o.numero} · ${o.nombre}`)),
      h("span", { class: "tenue pequeno" }, ` ${lugarObra(o)} · ${fechasObra(o)} `), pastillaObra(o))))
      : h("div", { class: "vacio-grande" }, h("strong", {}, "Sin obras"), h("span", {}, "Da de alta su obra con la dirección y el tipo: el tipo y el año de la vivienda hacen falta para el IVA."),
        h("button", { type: "button", onclick: () => dialogoObra(c, null, (res) => { carga(); dialogoFichaObra(res.id, carga); }) }, "Dar de alta la primera")));
  });
  carga();
  return h("section", { class: "tarjeta" }, h("div", { class: "cabecera-bloque" }, h("h2", {}, "Obras"),
    h("button", { type: "button", class: "pequeno", onclick: () => dialogoObra(c, null, (res) => { carga(); dialogoFichaObra(res.id, carga); }) }, "Nueva obra")), lista);
}

async function dialogoFichaObra(obraId, alCambiar) {
  const r = await api("GET", `/api/obras/${obraId}`);
  const mueve = (paso) => intenta(async () => {
    // Repaso 22/12: el cliente aún puede desistir y no pidió que se empezara antes: se escribe cómo lo ha pedido.
    const antes = paso.estado === "en_obra" && !!r.esperar_hasta;
    const pideNota = antes || ["parada", "anulada"].includes(paso.estado);
    if (!pideNota && !await confirma(`¿Pasar la obra a «${paso.texto.toLowerCase()}»?`, [paso.estado === "en_obra" && !r.inicio ? "El inicio de la obra será hoy." : paso.estado === "terminada" ? "El fin real será hoy." : "Queda en la historia de la obra con tu nombre."], paso.texto)) return;
    if (pideNota) return dialogoNotaObra(r, paso, alCambiar);
    await api("POST", `/api/obras/${obraId}/estado`, { estado: paso.estado });
    avisa(`${r.nombre}: ${paso.texto.toLowerCase()}.`);
    if (alCambiar) alCambiar();
    dialogoFichaObra(obraId, alCambiar);
  });
  const dos = r.dos_anios;
  const claseDos = { cumple: "ok", no_cumple: "mal", falta: "aviso", no_aplica: "gris" }[dos.estado];
  const ficha = h("article", { class: "ficha-obra" },
    h("div", { class: "cabecera-dialogo" }, h("div", {}, h("span", { class: "tenue pequeno" }, `${r.numero} · ${r.cliente}`), h("h2", {}, r.nombre, " ", pastillaObra(r)))),
    h("dl", { class: "datos-animal-lista" },
      [h("dt", {}, "Dirección"), h("dd", {}, lugarObra(r))],
      [h("dt", {}, "Cliente"), h("dd", {}, r.cliente, r.telefono ? ` · ${tel(r.telefono)}` : "")],  // R11 (F10)
      [h("dt", {}, "Tipo"), h("dd", {}, r.tipo_texto)],
      r.es_vivienda ? [h("dt", {}, "Vivienda terminada"), h("dd", {}, r.vivienda_terminada ? (r.vivienda_terminada.length === 4 ? `En ${r.vivienda_terminada}` : `El ${fecha(r.vivienda_terminada)}`) : h("span", { class: "tenue" }, "Sin apuntar"))] : null,
      [h("dt", {}, "Fechas"), h("dd", {}, fechasObra(r), r.esperar_hasta ? [" ", h("span", { class: "pastilla aviso", title: "El cliente puede desistir hasta ese día y al firmar no pidió que se empezara antes (RDLeg 1/2007, art. 99.3)" }, `No empieces hasta después del ${fecha(r.esperar_hasta)}`)] : null)],
      [h("dt", {}, "Jefe de obra"), h("dd", {}, r.jefe || h("span", { class: "tenue" }, "Sin asignar"))],
      r.notas ? [h("dt", {}, "Notas"), h("dd", {}, r.notas)] : null),
    esGestion() ? h("section", { class: "caja-iva" }, h("h3", {}, "Para el IVA"),
      h("p", {}, h("span", { class: `pastilla ${claseDos}` }, { cumple: "Cumple", no_cumple: "No cumple", falta: "Falta un dato", no_aplica: "No aplica" }[dos.estado]), " ", dos.texto),
      h("p", { class: "tenue pequeno" }, "El 10 % de las obras en vivienda pide además el destinatario y el uso (a), que los materiales no pasen del 40 % de la base (c) y, desde el 1/12/2026, cobrar con tarjeta, transferencia, cheque nominativo o ingreso en cuenta (Ley 37/1992, art. 91.Uno.2.10.º). Lo comprueba cada certificación; lo confirma tu asesor fiscal.")) : null,
    h("h3", {}, "Historia"),
    r.historia.length ? h("ol", { class: "lista-visitas" }, r.historia.map((x) => h("li", {}, h("strong", {}, `${x.desde_texto} → ${x.hasta_texto}`),
      h("span", { class: "tenue pequeno" }, ` ${fechaHora(x.momento)} · ${x.persona}${x.nota ? ` · ${x.nota}` : ""}`))))
      : h("p", { class: "tenue" }, "Dada de alta en presupuesto. Todavía no ha cambiado de estado."),
    h("div", { class: "acciones" },
      h("button", { type: "button", class: "secundario", onclick: intenta(() => dialogoPresupuestoObra(obraId, alCambiar)) }, esGestion() ? "Presupuesto" : "Qué se hace"),  // R2
      esGestion() && ["en_obra", "parada", "terminada", "cerrada"].includes(r.estado) ? h("button", { type: "button", class: "secundario", onclick: intenta(() => dialogoCertificaciones(obraId, alCambiar)) }, "Certificaciones") : null,  // R3
      ["en_obra", "parada", "terminada", "cerrada"].includes(r.estado) ? h("button", { type: "button", class: "secundario", onclick: intenta(() => dialogoPartes(obraId, alCambiar)) }, "Partes de trabajo") : null,  // R4
      esGestion() && ["aceptada", "en_obra", "parada", "terminada", "cerrada"].includes(r.estado) ? h("button", { type: "button", class: "secundario", onclick: intenta(() => dialogoCosteObra(obraId, alCambiar)) }, "Coste real") : null,  // R5
      ["aceptada", "en_obra", "parada", "terminada", "cerrada"].includes(r.estado) ? h("button", { type: "button", class: "secundario", onclick: intenta(() => dialogoPedidosObra(obraId, alCambiar)) }, "Pedidos") : null,  // R4
      ["aceptada", "en_obra", "parada", "terminada", "cerrada"].includes(r.estado) ? h("button", { type: "button", class: "secundario", onclick: intenta(() => dialogoSubcontratasObra(obraId, alCambiar)) }, "Subcontratas") : null,  // R7
      r.pasos.map((p) => h("button", { type: "button", class: ["anulada", "presupuesto"].includes(p.estado) || (r.estado === "terminada" && p.estado === "en_obra") ? "secundario" : null, onclick: mueve(p) },
        { aceptada: "Aceptada por el cliente", en_obra: r.estado === "parada" ? "Seguir la obra" : r.estado === "terminada" ? "Volver a obra (repasos)" : "Empezar la obra", parada: "Parar la obra", terminada: "Terminar la obra", cerrada: "Cerrar la obra", anulada: "Anular", presupuesto: "Volver a presupuesto" }[p.estado] || p.texto)),
      esGestion() && !["cerrada", "anulada"].includes(r.estado) ? h("button", { type: "button", class: "secundario", onclick: () => dialogoObra({ id: r.cliente_id, nombre: r.cliente }, r, () => { if (alCambiar) alCambiar(); dialogoFichaObra(obraId, alCambiar); }) }, "Cambiar datos") : null,
      h("button", { type: "button", class: "secundario", onclick: cierraDialogo }, "Cerrar")));
  abreDialogo(ficha);
}

function dialogoNotaObra(r, paso, alCambiar) {
  const antes = paso.estado === "en_obra";
  const form = h("form", {},
    h("div", { class: "cabecera-dialogo" }, h("div", {}, h("span", { class: "tenue pequeno" }, `${r.numero} · ${r.nombre}`), h("h2", {}, antes ? "Empezar antes de que acabe su plazo" : paso.estado === "parada" ? "Parar la obra" : "Anular la obra"))),
    antes ? h("p", { class: "alerta" }, `El cliente puede echarse atrás hasta el ${fecha(r.esperar_hasta)} y al firmar no pidió que se empezara antes. Si desiste, no paga lo hecho (RDLeg 1/2007, arts. 99.3 y 108.5.a). Empieza solo si te lo ha pedido por escrito.`) : null,
    h("label", {}, antes ? "¿Cómo lo ha pedido? (se queda en la historia de la obra)" : "¿Por qué? (se queda en la historia de la obra)", h("input", { name: "nota", required: true, maxlength: 300, placeholder: antes ? "Por ejemplo: correo del 22/12 pidiendo empezar ya" : paso.estado === "parada" ? "Por ejemplo: esperando material" : "Por ejemplo: el cliente no sigue adelante" })),
    h("div", { class: "acciones" }, h("button", { type: "button", class: "secundario", onclick: () => dialogoFichaObra(r.id, alCambiar) }, "Volver"), h("button", { type: "submit", class: paso.estado === "anulada" ? "peligro" : null }, antes ? "Empezar" : paso.estado === "parada" ? "Parar" : "Anular")));
  form.addEventListener("submit", intenta(async (ev) => {
    ev.preventDefault();
    await api("POST", `/api/obras/${r.id}/estado`, { estado: paso.estado, nota: valor(form, "nota") });
    avisa(`${r.nombre}: ${paso.texto.toLowerCase()}.`);
    if (alCambiar) alCambiar();
    dialogoFichaObra(r.id, alCambiar);
  }));
  abreDialogo(form);
  form.elements.nota.focus();
}

function dialogoObra(c, r, alGuardar) {
  const o = r || {};
  const tipos = estado.tiposObra || {};
  const anioHoy = Number(hoyISO().slice(0, 4));
  const esVivienda = (t) => ["vivienda_particular", "comunidad", "vivienda_alquilada"].includes(t);
  const campoVivienda = h("label", { hidden: !esVivienda(o.tipo || "vivienda_particular") }, "Cuándo terminó la construcción o la última rehabilitación de la vivienda",
    h("input", { name: "vivienda_terminada", maxlength: 12, value: o.vivienda_terminada && o.vivienda_terminada.length > 4 ? fecha(o.vivienda_terminada) : o.vivienda_terminada || "", placeholder: "El año (2004) o la fecha (30/06/2004)", inputmode: "numeric" }),
    h("span", { class: "tenue pequeno" }, "Para el 10 % tiene que haber terminado al menos dos años antes de empezar la obra (art. 91.Uno.2.10.º b). Si no se sabe, déjalo en blanco."));
  const tipo = h("select", { name: "tipo", required: true, onchange: () => { campoVivienda.hidden = !esVivienda(tipo.value); } },
    Object.entries(tipos).map(([k, t]) => h("option", { value: k, selected: k === (o.tipo || "vivienda_particular") }, t)));
  const form = h("form", { class: "form-animal" },
    h("div", { class: "cabecera-dialogo" }, h("div", {}, h("span", { class: "tenue pequeno" }, r ? `${o.numero} · ${o.cliente}` : c ? `Obra nueva de ${c.nombre}` : "Obra nueva"), h("h2", {}, r ? o.nombre : "Alta de obra"))),
    !c && !r ? selectorCliente(null) : null,
    h("label", {}, "Obra", h("input", { name: "nombre", required: true, maxlength: 120, value: o.nombre || "", placeholder: "Por ejemplo: Reforma de baño" })),
    h("label", {}, "Dirección de la obra", h("input", { name: "direccion", maxlength: 200, value: o.direccion || "", placeholder: r ? "" : "Si se deja en blanco, la de los datos fiscales del cliente" })),
    h("div", { class: "fila" },
      h("label", {}, "Código postal", h("input", { name: "codigo_postal", maxlength: 5, inputmode: "numeric", value: o.codigo_postal || "" })),
      h("label", {}, "Municipio", h("input", { name: "municipio", maxlength: 80, value: o.municipio || "" }))),
    h("label", {}, "Tipo de obra", tipo),
    h("p", { class: "tenue pequeno" }, "El tipo sale de la Ley del IVA (art. 91.Uno.2.10.º a): el 10 % solo vale para la vivienda de un particular para su uso, una comunidad de propietarios o una vivienda alquilada como vivienda habitual."),
    campoVivienda,
    h("div", { class: "fila" },
      h("div", { class: "campo" }, h("span", { class: "etiqueta-campo" }, "Inicio"), campoFecha("inicio", o.inicio || "", { etiqueta: "Inicio", vacia: true, desde: anioHoy - 3, hasta: `${anioHoy + 3}-12-31` })),
      h("div", { class: "campo" }, h("span", { class: "etiqueta-campo" }, "Fin previsto"), campoFecha("fin_previsto", o.fin_previsto || "", { etiqueta: "Fin previsto", vacia: true, desde: anioHoy - 3, hasta: `${anioHoy + 3}-12-31` }))),
    h("label", {}, "Jefe de obra", h("select", { name: "jefe_id" }, opciones(estado.jefesObra || [], o.jefe_id, "Sin asignar"))),
    h("label", {}, "Notas", h("textarea", { name: "notas", rows: 2, maxlength: 1000 }, o.notas || "")),
    h("div", { class: "acciones" }, h("button", { type: "button", class: "secundario", onclick: cierraDialogo }, "Cancelar"), h("button", { type: "submit" }, r ? "Guardar" : "Dar de alta")));
  form.addEventListener("submit", intenta(async (ev) => {
    ev.preventDefault();
    const datos = { nombre: valor(form, "nombre"), tipo: tipo.value, jefe_id: valor(form, "jefe_id") ? Number(valor(form, "jefe_id")) : null };
    for (const k of ["direccion", "codigo_postal", "municipio", "inicio", "fin_previsto", "notas"]) datos[k] = valor(form, k) || null;
    datos.vivienda_terminada = esVivienda(tipo.value) ? valor(form, "vivienda_terminada") || null : null;
    if (r && !datos.direccion) throw new Error("Escribe la dirección de la obra.");
    if (!r && !datos.direccion) delete datos.direccion;
    const clienteId = c ? c.id : Number(valor(form, "cliente_id"));
    if (!clienteId) throw new Error("Elige el cliente de la obra.");
    const res = r ? await api("PATCH", `/api/obras/${o.id}`, { ...datos, huella_vista: o.huella }) : await api("POST", `/api/clientes/${clienteId}/obras`, datos);
    cierraDialogo();
    avisa(r ? "Datos de la obra guardados." : `Obra ${res.numero} dada de alta.`);
    alGuardar(res);
  }));
  abreDialogo(form);
  form.elements.nombre.focus();
}

async function pintaBanco(barra) {
  const f = estado.filtroBanco || (estado.filtroBanco = { q: "", capitulo: "", bajas: false });
  const consulta = () => `/api/partidas?q=${encodeURIComponent(f.q)}&capitulo=${encodeURIComponent(f.capitulo)}&bajas=${f.bajas}`;
  let r = await api("GET", consulta());
  const cuerpo = h("div", {});
  const recarga = async () => { if (estado.vista !== "obras" || estado.subObras !== "banco") return; r = await api("GET", consulta()); dibuja(); };
  const pct = (bp) => (bp === null ? "—" : `${(bp / 100).toLocaleString("es-ES", { maximumFractionDigits: 1 })} %`);
  const parte = (c) => (c === null ? h("span", { class: "tenue" }, "—") : euros(c));
  const dibuja = () => {
    const res = r.resumen;
    const grupos = [];
    for (const p of r.partidas) { const g = grupos.find((x) => x.cap === p.capitulo); if (g) g.lista.push(p); else grupos.push({ cap: p.capitulo, lista: [p] }); }
    cuerpo.replaceChildren(
      h("p", { class: "tenue" }, `${plural(res.total, "partida de alta", "partidas de alta")}`, res.sin_descompuesto ? ` · ${plural(res.sin_descompuesto, "sin descompuesto", "sin descompuesto")} (sin él no se puede comprobar el 40 % de materiales del 10 %)` : "", res.de_ejemplo ? ` · ${plural(res.de_ejemplo, "con precio de ejemplo", "con precio de ejemplo")}: pon los tuyos` : ""),
      r.partidas.length ? h("div", { class: "tarjeta" }, h("div", { class: "tabla-desliza" }, h("table", { class: "tabla-tickets tabla-banco" },
        h("thead", {}, h("tr", {}, h("th", {}, "Código"), h("th", {}, "Partida"), h("th", {}, "Ud"), h("th", { class: "num" }, "Precio sin IVA"), h("th", { class: "num" }, "Mano de obra"), h("th", { class: "num" }, "Material"), h("th", { class: "num" }, "Maquinaria"), h("th", { class: "num" }, "Subcontrata"), h("th", { class: "num", title: "Material sobre el precio" }, "% material"))),
        grupos.map((g) => h("tbody", {}, h("tr", { class: "fila-capitulo" }, h("th", { colspan: 9, scope: "colgroup" }, g.cap || "Sin capítulo")),
          g.lista.map((p) => h("tr", { tabindex: 0, class: p.activa ? null : "de-baja", onclick: () => dialogoPartida(p, r, recarga), onkeydown: (ev) => { if (ev.key === "Enter") dialogoPartida(p, r, recarga); } },
            h("td", { class: "cifra-chip" }, p.codigo),
            h("td", {}, p.descripcion, !p.activa ? h("span", { class: "pastilla gris" }, " De baja") : null, p.precio_ejemplo ? h("span", { class: "pastilla gris", title: "Precio inventado de la demo o del perfil: pon el tuyo" }, " Ejemplo") : null, !p.con_descompuesto ? h("span", { class: "pastilla aviso" }, " Sin descompuesto") : null),
            h("td", {}, p.unidad), h("td", { class: "num" }, h("strong", {}, euros(p.precio_cent))),
            h("td", { class: "num" }, parte(p.mano_obra_cent)), h("td", { class: "num" }, parte(p.material_cent)), h("td", { class: "num" }, parte(p.maquinaria_cent)), h("td", { class: "num" }, parte(p.subcontrata_cent)),
            h("td", { class: "num" }, pct(p.material_bp)))))))))
        : h("div", { class: "tarjeta vacio-grande" }, h("strong", {}, f.q || f.capitulo ? "Ninguna partida con ese filtro" : "El banco de precios está vacío"),
          h("span", {}, "Da de alta tus partidas con su precio sin IVA y su descompuesto, o impórtalas de un Excel o CSV de tu programa anterior."),
          h("button", { type: "button", onclick: () => dialogoPartida(null, r, recarga) }, "Nueva partida")));
  };
  dibuja();
  let espera = null;
  const buscador = h("input", { type: "search", value: f.q, placeholder: "Buscar por código o descripción", "aria-label": "Buscar partidas", oninput: (ev) => { clearTimeout(espera); espera = setTimeout(() => { f.q = ev.target.value; recarga().catch((e) => avisa(e.message, true)); }, 250); } });
  const capitulo = h("select", { "aria-label": "Capítulo", onchange: intenta(async (ev) => { f.capitulo = ev.target.value; await recarga(); }) },
    h("option", { value: "" }, "Todos los capítulos"), r.capitulos.map((x) => h("option", { value: x.capitulo, selected: x.capitulo === f.capitulo }, `${x.capitulo} (${x.partidas})`)));
  const bajas = interruptor("Ver las de baja", f.bajas, intenta(async (ev) => { f.bajas = ev.target.checked; await recarga(); }));
  const descarga = h("button", { type: "button", class: "secundario", onclick: intenta(async () => {
    const resp = await fetch("/api/partidas.csv", { headers: { Authorization: "Bearer " + estado.token } });
    if (!resp.ok) throw new Error("No se ha podido descargar el banco de precios.");
    const url = URL.createObjectURL(await resp.blob());
    const a = h("a", { href: url, download: "banco-de-precios.csv" }); document.body.append(a); a.click(); a.remove();
    setTimeout(() => URL.revokeObjectURL(url), 10000);
  }) }, "Descargar (CSV)");
  const importa = esDireccion() ? h("button", { type: "button", class: "secundario", onclick: () => { estado.pestanaGestion = "importar"; muestra("gestion"); } }, "Importar") : null;
  pinta(h("div", { class: "cabecera-vista" }, h("div", {}, h("h1", {}, "Banco de precios"), h("p", { class: "tenue" }, "Tus partidas con su precio por unidad sin IVA y su descompuesto. El presupuesto copia el precio: cambiarlo aquí no cambia presupuestos hechos.")),
    h("div", { class: "acciones-cabecera" }, importa, descarga, h("button", { type: "button", onclick: () => dialogoPartida(null, r, recarga) }, "Nueva partida"))),
  barra, h("div", { class: "filtros-obras" }, buscador, capitulo, bajas), cuerpo);
}

function dialogoPartida(p, r, alGuardar) {
  const x = p || {};
  const enEuros = (c) => (c === null || c === undefined ? "" : (c / 100).toLocaleString("es-ES", { minimumFractionDigits: 2, maximumFractionDigits: 2, useGrouping: false }));
  const partes = [["mano_obra_cent", "Mano de obra"], ["material_cent", "Material"], ["maquinaria_cent", "Maquinaria"], ["subcontrata_cent", "Subcontrata"]];
  const total = h("strong", {});
  const sinDesc = h("input", { type: "checkbox", name: "sin_descompuesto", checked: !!p && !x.con_descompuesto });
  const precio = h("input", { name: "precio", inputmode: "decimal", value: enEuros(x.precio_cent), autocomplete: "off" });
  const cajaPartes = h("div", { class: "fila" }, partes.map(([k, t]) => h("label", {}, t, h("input", { name: k, inputmode: "decimal", value: enEuros(x[k]), autocomplete: "off", placeholder: "0,00", oninput: () => suma() }))));
  const form = h("form", { class: "form-animal" },
    h("div", { class: "cabecera-dialogo" }, h("div", {}, h("span", { class: "tenue pequeno" }, p ? "Partida del banco de precios" : "Banco de precios"), h("h2", {}, p ? x.codigo : "Nueva partida"))),
    h("div", { class: "fila" },
      h("label", {}, "Código", h("input", { name: "codigo", required: true, maxlength: 20, value: x.codigo || "", autocapitalize: "characters", autocomplete: "off", placeholder: "Por ejemplo: ALB-012" })),
      h("label", {}, "Capítulo", h("input", { name: "capitulo", maxlength: 60, value: x.capitulo || "", list: "capitulos-banco", placeholder: "Por ejemplo: Albañilería" })),
      h("label", {}, "Unidad", h("input", { name: "unidad", required: true, maxlength: 10, value: x.unidad || "", list: "unidades-banco", placeholder: "ud, m, m²…" }))),
    h("datalist", { id: "capitulos-banco" }, (r.capitulos || []).map((cp) => h("option", { value: cp.capitulo }))),
    h("datalist", { id: "unidades-banco" }, (r.unidades || []).map((u) => h("option", { value: u }))),
    h("label", {}, "Descripción", h("textarea", { name: "descripcion", required: true, rows: 2, maxlength: 500 }, x.descripcion || "")),
    h("h3", {}, "Descompuesto (por unidad, sin IVA)"),
    cajaPartes,
    h("p", {}, "Precio por unidad sin IVA: ", total),
    h("label", { class: "casilla" }, sinDesc, "No sé el descompuesto: solo el precio"),
    h("label", { hidden: true }, "Precio por unidad sin IVA", precio),
    h("p", { class: "tenue pequeno" }, "El descompuesto dice cuánto del precio es material. Hace falta para el 10 % de las obras en vivienda: los materiales que pone la empresa no pueden pasar del 40 % de la base (Ley 37/1992, art. 91.Uno.2.10.º c)."),
    h("div", { class: "acciones" },
      p ? h("button", { type: "button", class: "secundario", onclick: intenta(async () => { await api("PATCH", `/api/partidas/${x.id}`, { activa: !x.activa }); cierraDialogo(); avisa(x.activa ? `${x.codigo} dada de baja: ya no sale al presupuestar.` : `${x.codigo} de alta otra vez.`); alGuardar(); }) }, x.activa ? "Dar de baja" : "Dar de alta") : null,
      h("button", { type: "button", class: "secundario", onclick: cierraDialogo }, "Cancelar"), h("button", { type: "submit" }, p ? "Guardar" : "Dar de alta")));
  const leer = (nombre) => { const t = valor(form, nombre); if (!t) return null; const c = aCent(t); if (!Number.isInteger(c) || c < 0) throw new Error(`${nombre === "precio" ? "Precio" : partes.find((q) => q[0] === nombre)[1]}: escribe un importe (por ejemplo, 12,50).`); return c; };
  const suma = () => {
    const desc = !sinDesc.checked;
    cajaPartes.hidden = !desc; precio.parentElement.hidden = desc;
    if (!desc) { total.textContent = "el que escribas abajo"; return; }
    let s = 0; for (const [k] of partes) { const c = aCent(valor(form, k) || "0"); if (Number.isFinite(c)) s += c; }
    total.textContent = euros(s);
  };
  sinDesc.addEventListener("change", suma);
  form.addEventListener("submit", intenta(async (ev) => {
    ev.preventDefault();
    const datos = { codigo: valor(form, "codigo"), capitulo: valor(form, "capitulo") || null, descripcion: valor(form, "descripcion"), unidad: valor(form, "unidad") };
    if (sinDesc.checked) {
      datos.precio_cent = leer("precio");
      if (datos.precio_cent === null) throw new Error("Escribe el precio por unidad sin IVA.");
      for (const [k] of partes) datos[k] = null;
    } else {
      for (const [k] of partes) datos[k] = leer(k) || 0;
      datos.precio_cent = partes.reduce((s, [k]) => s + datos[k], 0);
    }
    const res = p ? await api("PATCH", `/api/partidas/${x.id}`, { ...datos, huella_vista: x.huella }) : await api("POST", "/api/partidas", datos);
    cierraDialogo();
    avisa(p ? `${res.codigo} guardada.` : `${res.codigo} dada de alta en el banco de precios.`);
    alGuardar();
  }));
  abreDialogo(form);
  suma();
  form.elements.codigo.focus();
}

// ---------- Reformas (R2, RE9): presupuesto de obra por capítulos, partidas y mediciones ----------
// Cantidades en milésimas: «2,5» son 2500. Mismo formato que el documento: 2 decimales como poco, 3 si hacen falta.
function aMil(texto) {
  let t = String(texto).replace(/\s/g, "");
  if (t.includes(",")) t = t.replace(/\./g, "").replace(",", ".");
  const n = Number(t);
  return t !== "" && Number.isFinite(n) ? Math.round(n * 1000) : NaN;
}
function numMil(mil) {
  if (mil === null || mil === undefined) return "";
  const a = Math.abs(mil), entero = String(Math.floor(a / 1000)).replace(/\B(?=(\d{3})+(?!\d))/g, ".");
  let dec = String(a % 1000).padStart(3, "0"); if (dec.endsWith("0")) dec = dec.slice(0, 2);
  return `${mil < 0 ? "-" : ""}${entero},${dec}`;
}
function textoMedicion(m) {
  const partes = [["uds_mil", "uds"], ["largo_mil", "largo"], ["ancho_mil", "ancho"], ["alto_mil", "alto"]].filter(([k]) => m[k] !== null && m[k] !== undefined);
  return `${partes.map(([k]) => numMil(m[k])).join(" × ")} (${partes.map(([, n]) => n).join(" × ")})`;
}
const ESTADO_REQUISITO = { cumple: ["ok", "Cumple"], no_cumple: ["mal", "No cumple"], falta: ["aviso", "Falta un dato"], pendiente: ["gris", "Al cobrar"] };

async function dialogoPresupuestoObra(obraId, alCambiar) {
  const v = await api("GET", `/api/obras/${obraId}/presupuesto`);
  if (v.sin_importes) return dialogoQueSeHace(obraId, v, alCambiar);
  pintaPresupuestoObra(obraId, v, alCambiar);
}

// El jefe de obra: partidas y mediciones de lo aceptado, sin importes.
function dialogoQueSeHace(obraId, v, alCambiar) {
  abreDialogo(h("article", { class: "dialogo-ancho presupuesto-obra" },
    h("div", { class: "cabecera-dialogo" }, h("div", {}, h("span", { class: "tenue pequeno" }, v.numero ? `Presupuesto ${v.numero}, aceptado` : "Sin presupuesto aceptado"), h("h2", {}, "Qué se hace"))),
    v.capitulos.length ? v.capitulos.map((c) => h("section", { class: "capitulo-obra" }, h("h3", {}, `${String(c.numero).padStart(2, "0")} ${c.nombre}`),
      h("ul", { class: "lista-visitas" }, c.lineas.map((l) => h("li", {}, h("strong", {}, l.descripcion), h("span", { class: "tenue pequeno" }, ` ${numMil(l.cantidad_mil)} ${l.unidad}`),
        l.mediciones.length ? h("ul", { class: "mediciones-obra" }, l.mediciones.map((m) => h("li", { class: "tenue pequeno" }, `${m.comentario ? m.comentario + ": " : ""}${textoMedicion(m)} = ${numMil(m.parcial_mil)}`))) : null)))))
      : h("p", { class: "tenue" }, "Cuando el cliente acepte y firme el presupuesto, aquí salen las partidas con sus mediciones."),
    h("div", { class: "acciones" }, h("button", { type: "button", class: "secundario", onclick: () => dialogoFichaObra(obraId, alCambiar) }, "Volver a la obra"))));
}

function pintaPresupuestoObra(obraId, v, alCambiar) {
  const vuelve = (r) => { if (alCambiar) alCambiar(); pintaPresupuestoObra(obraId, r, alCambiar); };
  const llama = (metodo, ruta, cuerpo, aviso) => intenta(async () => { const r = await api(metodo, ruta, cuerpo); if (aviso) avisa(aviso); vuelve(r); });
  const ed = v.editable;
  const capitulos = v.capitulos.map((c, i) => {
    const filas = [];
    for (const l of c.lineas) {
      filas.push(h("tr", {},
        h("td", { class: "cifra-chip" }, l.numero),
        h("td", {}, l.codigo ? h("span", { class: "tenue pequeno bloque" }, l.codigo) : null, l.descripcion, l.falta ? h("span", { class: "pastilla aviso" }, ` ${l.falta}`) : null, !l.con_descompuesto ? h("span", { class: "pastilla gris", title: "Sin descompuesto no se sabe cuánto es material (40 % del 10 %)" }, " Sin descompuesto") : null),
        h("td", { class: "num" }, l.cantidad_calculada_mil ? `${numMil(l.cantidad_calculada_mil)} ${l.unidad}` : "—"),
        h("td", { class: "num" }, euros(l.precio_cent)),
        h("td", { class: "num" }, h("strong", {}, euros(l.importe_cent))),
        h("td", { class: "acciones-fila" }, ed ? [
          h("button", { type: "button", class: "pequeno secundario", onclick: () => dialogoLineaObra(obraId, v, l, alCambiar) }, "Medir o cambiar"),
          h("button", { type: "button", class: "pequeno secundario", "aria-label": `Quitar ${l.descripcion}`, onclick: intenta(async () => {
            if (!await confirma(`¿Quitar ${l.numero} ${l.descripcion}?`, [l.mediciones.length ? `Se quitan también sus ${l.mediciones.length} mediciones.` : "Sale del presupuesto que estás montando.", "Lo ya presentado no cambia."], "Quitar", true)) return vuelve(v);
            const r = await api("DELETE", `/api/lineas-obra/${l.id}`); avisa("Partida quitada."); vuelve(r);
          }) }, "Quitar")] : null)));
      for (const m of l.mediciones) filas.push(h("tr", { class: "fila-medicion" }, h("td", {}), h("td", { colspan: 2, class: "tenue pequeno" }, `${m.comentario ? m.comentario + ": " : ""}${textoMedicion(m)}`), h("td", { class: "num tenue pequeno" }, "= " + numMil(m.parcial_mil)), h("td", {}), h("td", {})));
    }
    return h("section", { class: "capitulo-obra" },
      h("div", { class: "cabecera-bloque" }, h("h3", {}, `${String(c.numero).padStart(2, "0")} ${c.nombre}`),
        h("span", {}, h("strong", {}, euros(c.base_cent)),
          ed ? [h("button", { type: "button", class: "pequeno secundario", "aria-label": "Subir el capítulo", disabled: i === 0, onclick: llama("PATCH", `/api/capitulos-obra/${c.id}`, { mover: "arriba" }) }, "↑"),
            h("button", { type: "button", class: "pequeno secundario", "aria-label": "Bajar el capítulo", disabled: i === v.capitulos.length - 1, onclick: llama("PATCH", `/api/capitulos-obra/${c.id}`, { mover: "abajo" }) }, "↓"),
            h("button", { type: "button", class: "pequeno secundario", onclick: () => dialogoTexto("Nombre del capítulo", c.nombre, 80, (t) => api("PATCH", `/api/capitulos-obra/${c.id}`, { nombre: t }).then(vuelve), () => pintaPresupuestoObra(obraId, v, alCambiar)) }, "Renombrar"),
            !c.lineas.length ? h("button", { type: "button", class: "pequeno secundario", onclick: intenta(async () => {
              if (!await confirma(`¿Quitar el capítulo «${c.nombre}»?`, ["Está vacío: no se pierde ninguna partida."], "Quitar", true)) return vuelve(v);
              vuelve(await api("DELETE", `/api/capitulos-obra/${c.id}`));
            }) }, "Quitar") : null] : null)),
      c.lineas.length ? h("div", { class: "tabla-desliza" }, h("table", { class: "tabla-tickets tabla-presupuesto-obra" },
        h("thead", {}, h("tr", {}, h("th", {}, "Nº"), h("th", {}, "Partida"), h("th", { class: "num" }, "Cantidad"), h("th", { class: "num" }, "Precio sin IVA"), h("th", { class: "num" }, "Importe"), h("th", {}))),
        h("tbody", {}, filas))) : h("p", { class: "tenue pequeno" }, "Capítulo sin partidas."));
  });
  const iva = v.iva;
  const tipo = h("select", { name: "tipo_iva_bp", "aria-label": "Tipo de IVA" }, Object.entries(v.tipos_iva).map(([k, t]) => h("option", { value: k, selected: Number(k) === iva.propuesto_bp }, `${t}${Number(k) === iva.propuesto_bp ? " (propuesto)" : ""}`)));
  const motivo = h("label", { hidden: true }, "Por qué otro tipo que el propuesto (sale en el presupuesto)", h("input", { name: "motivo_iva", maxlength: 300, placeholder: "Por ejemplo: contrato con el promotor (art. 91.Uno.3)" }));
  const validez = h("input", { name: "validez", inputmode: "numeric", value: String(v.validez_dias), class: "corto", "aria-label": "Validez en días" });
  const unSolo = Object.keys(v.contratos).length === 1;
  const contrato = h("select", { name: "contrato" }, unSolo ? null : h("option", { value: "" }, "Elige…"), Object.entries(v.contratos).map(([k, t]) => h("option", { value: k }, t)));
  const plazo = h("p", { class: "tenue pequeno" });
  const ponPlazo = () => {
    plazo.textContent = { fuera: "El documento le cuenta que tiene 14 días para echarse atrás y lleva el formulario (RDLeg 1/2007, arts. 97, 99 y 102).", visita: "El documento le cuenta que tiene 30 días para echarse atrás y lleva el formulario (RDLeg 1/2007, art. 102.1).", urgente: "Sobre lo urgente no puede desistir; sobre lo que se añada, sí: el documento se lo dice (RDLeg 1/2007, art. 103.h).", sustancial: "Sin derecho a desistir solo si la obra transforma de forma sustancial el edificio (RDLeg 1/2007, art. 93.f). Un baño o una cocina no lo parecen: pregúntalo a tu abogado." }[contrato.value] || "";
  };
  contrato.addEventListener("change", ponPlazo); ponPlazo();
  const totales = h("p", { class: "total-presupuesto-obra" });
  const ponTotal = () => {
    const bp = Number(tipo.value), cuota = Math.round(v.base_cent * bp / 10000);
    motivo.hidden = bp === iva.propuesto_bp;
    totales.replaceChildren("Base ", h("strong", {}, euros(v.base_cent)), ` · IVA del ${v.tipos_iva[tipo.value]} ${euros(cuota)} · Total `, h("strong", {}, euros(v.base_cent + cuota)));
  };
  tipo.addEventListener("change", ponTotal); ponTotal();
  const presentar = intenta(async () => {
    const d = Number(validez.value);
    if (!Number.isInteger(d) || d < 1 || d > 365) throw new Error("La validez va de 1 a 365 días.");
    const bp = Number(tipo.value);
    const m = motivo.querySelector("input").value.trim();
    if (bp !== iva.propuesto_bp && m.length < 5) throw new Error(`La propuesta es el ${v.tipos_iva[iva.propuesto_bp]}: escribe por qué eliges el ${v.tipos_iva[bp]}.`);
    if (!contrato.value) { contrato.focus(); throw new Error("Di quién contrata y dónde firma: decide si puede echarse atrás."); }
    const previo = v.presupuestos.find((p) => p.estado === "presentado");
    if (!await confirma("¿Presentar el presupuesto?", [`Recibe número y vale ${d} días. Total con IVA: ${euros(v.base_cent + Math.round(v.base_cent * bp / 10000))}.`, "Lo presentado ya no cambia: si hay que cambiar algo, se presenta otro.", previo ? `Sustituye al ${previo.numero}, que queda sin efecto.` : "Después lo imprimes o lo firma el cliente en la tablet."], "Presentar")) return pintaPresupuestoObra(obraId, v, alCambiar);
    const r = await api("POST", `/api/obras/${obraId}/presupuestos`, { tipo_iva_bp: bp, validez_dias: d, motivo_iva: bp === iva.propuesto_bp ? null : m, contrato: contrato.value, huella_vista: v.huella }).catch(async (e) => { pintaPresupuestoObra(obraId, e.cambiado ? await api("GET", `/api/obras/${obraId}/presupuesto`) : v, alCambiar); throw e; });
    if (alCambiar) alCambiar();
    avisa(`Presupuesto ${r.documento.numero} presentado.`);
    verPresupuestoObra(r.documento, alCambiar);
  });
  const lista = v.presupuestos.length ? h("ul", { class: "lista-visitas" }, v.presupuestos.map((p) => h("li", {},
    h("button", { type: "button", class: "enlace", onclick: intenta(async () => verPresupuestoObra(await api("GET", `/api/presupuestos-obra/${p.id}/documento`), alCambiar)) }, h("strong", {}, p.numero)),
    h("span", { class: "tenue pequeno" }, ` ${fecha(p.presentado_en.slice(0, 10))} · ${euros(p.total_cent)} con IVA del ${v.tipos_iva[p.tipo_iva_bp]}${p.estado === "aceptado" && p.aceptado_total_cent !== p.total_cent ? ` · aceptado ${euros(p.aceptado_total_cent)}` : ""} `),
    h("span", { class: `pastilla ${{ aceptado: "ok", presentado: p.caducado ? "mal" : "conf", rechazado: "gris", sustituido: "gris" }[p.estado]}` }, p.estado_texto)))) : h("p", { class: "tenue" }, "Todavía no se ha presentado ninguno.");
  abreDialogo(h("article", { class: "dialogo-ancho presupuesto-obra" },
    h("div", { class: "cabecera-dialogo" }, h("div", {}, h("span", { class: "tenue pequeno" }, `${v.obra.numero} · ${v.obra.estado_texto}`), h("h2", {}, `Presupuesto de ${v.obra.nombre}`))),
    v.faltan.length ? h("p", { class: "alerta" }, "Para presentarlo falta: ", v.faltan.join(" ")) : null,
    !ed ? h("p", { class: "tenue" }, v.motivo_no_editable) : h("p", { class: "tenue pequeno" }, "Precios por unidad sin IVA, copiados del banco de precios: cambiar el banco no cambia este presupuesto. La cantidad de cada partida es la suma de sus mediciones."),
    // R11 (F5 de la auditoría R10): con muchas partidas, «Añadir partida del banco» también arriba (no hay que bajar).
    ed && v.capitulos.some((c) => c.lineas.length) ? h("div", { class: "acciones" }, h("button", { type: "button", onclick: () => dialogoElegirPartida(obraId, v, alCambiar) }, "Añadir partida del banco")) : null,
    capitulos.length ? capitulos : h("div", { class: "vacio-grande" }, h("strong", {}, "Sin partidas"), h("span", {}, "Añade partidas del banco de precios: cada una va a su capítulo.")),
    ed ? h("div", { class: "acciones" },
      h("button", { type: "button", onclick: () => dialogoElegirPartida(obraId, v, alCambiar) }, "Añadir partida del banco"),
      h("button", { type: "button", class: "secundario", onclick: () => dialogoLineaObra(obraId, v, null, alCambiar) }, "Partida escrita"),
      h("button", { type: "button", class: "secundario", onclick: () => dialogoTexto("Nuevo capítulo", "", 80, (t) => api("POST", `/api/obras/${obraId}/capitulos`, { nombre: t }).then(vuelve), () => pintaPresupuestoObra(obraId, v, alCambiar)) }, "Nuevo capítulo")) : null,
    v.capitulos.length ? h("section", { class: "caja-iva" }, h("h3", {}, "IVA propuesto"),
      h("ul", { class: "requisitos-iva" }, iva.requisitos.map((q) => h("li", {}, h("span", { class: `pastilla ${ESTADO_REQUISITO[q.estado][0]}` }, ESTADO_REQUISITO[q.estado][1]), " ", q.texto))),
      h("p", { class: "tenue pequeno" }, `Propuesta: ${v.tipos_iva[iva.propuesto_bp]}. El IVA de cada factura se vuelve a comprobar al certificar; lo confirma tu asesor fiscal (Ley 37/1992, art. 91.Uno.2.10.º y 90.Uno).`)) : null,
    ed && v.capitulos.length ? h("section", { class: "seccion-dialogo" }, h("h3", {}, "Presentar"),
      h("div", { class: "fila" }, h("label", {}, "IVA", tipo), h("label", {}, "Validez (días)", validez)), motivo,
      h("label", {}, "Quién contrata y dónde firma", contrato), plazo, totales,
      h("p", { class: "tenue pequeno" }, "Ninguna norma leída fija la validez de un presupuesto de obra: la decides tú."),
      h("div", { class: "acciones" }, h("button", { type: "button", disabled: !!v.faltan.length, onclick: presentar }, "Presentar presupuesto"))) : null,
    h("section", { class: "seccion-dialogo" }, h("h3", {}, "Presentados"), lista),
    h("div", { class: "acciones" }, h("button", { type: "button", class: "secundario", onclick: () => dialogoFichaObra(obraId, alCambiar) }, "Volver a la obra"))));
}

function dialogoTexto(titulo, inicial, maximo, alGuardar, alVolver) {
  const form = h("form", {}, h("h2", {}, titulo), h("label", {}, "Nombre", h("input", { name: "t", required: true, maxlength: maximo, value: inicial })),
    h("div", { class: "acciones" }, h("button", { type: "button", class: "secundario", onclick: alVolver }, "Cancelar"), h("button", { type: "submit" }, "Guardar")));
  form.addEventListener("submit", intenta(async (ev) => { ev.preventDefault(); await alGuardar(valor(form, "t")); }));
  abreDialogo(form);
  form.elements.t.focus();
}

async function dialogoElegirPartida(obraId, v, alCambiar) {
  const lista = h("div", { class: "lista-partidas" });
  const busca = async (q) => {
    const r = await api("GET", `/api/partidas?q=${encodeURIComponent(q)}`);
    lista.replaceChildren(r.partidas.length ? h("ul", { class: "lista-visitas" }, r.partidas.map((p) => h("li", {},
      h("button", { type: "button", class: "enlace", onclick: intenta(async () => {
        const res = await api("POST", `/api/obras/${obraId}/lineas`, { partida_id: p.id });
        avisa(`${p.codigo} añadida a «${p.capitulo || "Varios"}». Ahora mídela.`);
        if (alCambiar) alCambiar();
        const l = res.capitulos.flatMap((c) => c.lineas).find((x) => x.id === res.id);
        dialogoLineaObra(obraId, res, l, alCambiar, true);
      }) }, h("strong", {}, `${p.codigo} · ${p.descripcion}`)),
      h("span", { class: "tenue pequeno" }, ` ${p.capitulo || "Sin capítulo"} · ${euros(p.precio_cent)}/${p.unidad}`)))) : h("p", { class: "tenue" }, "Ninguna partida con ese texto."));
  };
  let espera = null;
  // R11 (F5): la búsqueda se recuerda al volver a por otra partida (cinco seguidas del mismo capítulo, por ejemplo).
  const buscador = h("input", { type: "search", value: estado.buscaPartida || "", placeholder: "Buscar por código o descripción", "aria-label": "Buscar partidas", oninput: (ev) => { estado.buscaPartida = ev.target.value; clearTimeout(espera); espera = setTimeout(() => busca(ev.target.value).catch((e) => avisa(e.message, true)), 250); } });
  abreDialogo(h("div", { class: "dialogo-ancho" }, h("h2", {}, "Añadir partida del banco"), buscador, lista,
    h("div", { class: "acciones" }, h("button", { type: "button", class: "secundario", onclick: () => pintaPresupuestoObra(obraId, v, alCambiar) }, "Volver"))));
  await busca(estado.buscaPartida || "");
  buscador.focus();
  buscador.select();
}

// Una línea: sus mediciones (añadir y quitar) y sus datos. Sin línea, una partida escrita a mano. `otra`: la línea
// viene del banco y el diálogo ofrece «Guardar y añadir otra» (R11, F5), que vuelve al buscador en vez de al presupuesto.
function dialogoLineaObra(obraId, v, l, alCambiar, otra = false) {
  const volver = (r) => pintaPresupuestoObra(obraId, r || v, alCambiar);
  const enEuros = (c) => (c === null || c === undefined ? "" : (c / 100).toLocaleString("es-ES", { minimumFractionDigits: 2, maximumFractionDigits: 2, useGrouping: false }));
  const leeMil = (t, nombre) => { if (!t) return null; const n = aMil(t); if (!Number.isInteger(n)) throw new Error(`${nombre}: escribe un número (por ejemplo, 2,35).`); return n; };
  const caps = v.capitulos;
  const form = h("form", { class: "form-animal" },
    h("div", { class: "cabecera-dialogo" }, h("div", {}, h("span", { class: "tenue pequeno" }, l ? `${l.numero}${l.codigo ? " · " + l.codigo : ""}` : "Partida escrita"), h("h2", {}, l ? l.descripcion : "Nueva partida"))),
    h("label", {}, "Capítulo", h("select", { name: "capitulo_id", required: true }, caps.length ? caps.map((c) => h("option", { value: c.id, selected: l ? c.id === l.capitulo_id : false }, c.nombre)) : h("option", { value: "" }, "Crea antes un capítulo"))),
    h("label", {}, "Descripción", h("textarea", { name: "descripcion", required: true, rows: 2, maxlength: 500 }, l ? l.descripcion : "")),
    h("div", { class: "fila" },
      h("label", {}, "Unidad", h("input", { name: "unidad", required: true, maxlength: 10, value: l ? l.unidad : "", placeholder: "ud, m, m²…" })),
      h("label", {}, "Precio por unidad sin IVA", h("input", { name: "precio", inputmode: "decimal", value: l ? enEuros(l.precio_cent) : "" })),
      h("label", {}, "Cantidad (sin mediciones)", h("input", { name: "cantidad", inputmode: "decimal", value: l && !l.mediciones.length && l.cantidad_mil ? numMil(l.cantidad_mil) : "", disabled: !!(l && l.mediciones.length) }))),
    l && l.con_descompuesto ? h("p", { class: "tenue pequeno" }, "Si cambias el precio, la partida pierde su descompuesto (ya no sumaría) y no se puede comprobar el 40 % de materiales del 10 %.") : null,
    h("div", { class: "acciones" }, h("button", { type: "button", class: "secundario", onclick: () => volver() }, "Volver"), h("button", { type: "submit", class: otra ? "secundario" : null }, l ? "Guardar" : "Añadir"),
      otra && l ? h("button", { type: "submit", "data-otra": "1" }, "Guardar y añadir otra") : null));
  form.addEventListener("submit", intenta(async (ev) => {
    ev.preventDefault();
    const yOtra = !!(ev.submitter && ev.submitter.dataset.otra);
    const capitulo = Number(valor(form, "capitulo_id"));
    if (!capitulo) throw new Error("Crea antes un capítulo.");
    const datos = { capitulo_id: capitulo, descripcion: valor(form, "descripcion"), unidad: valor(form, "unidad") };
    const precio = valor(form, "precio") ? aCent(valor(form, "precio")) : null;
    if (precio !== null && (!Number.isInteger(precio) || precio < 0)) throw new Error("Precio: escribe un importe (por ejemplo, 12,50).");
    if (!l || precio !== l.precio_cent) datos.precio_cent = precio;
    if (!l || !l.mediciones.length) datos.cantidad_mil = leeMil(valor(form, "cantidad"), "Cantidad");
    let r;
    try { r = l ? await api("PATCH", `/api/lineas-obra/${l.id}`, { ...datos, huella_vista: l.huella }) : await api("POST", `/api/obras/${obraId}/lineas`, datos); } catch (e) {
      if (e.cambiado) v = await api("GET", `/api/obras/${obraId}/presupuesto`);  // «Volver» enseña lo de ahora
      throw e;
    }
    avisa(l ? "Partida guardada." : "Partida añadida.");
    if (alCambiar) alCambiar();
    if (yOtra) return dialogoElegirPartida(obraId, r, alCambiar);
    volver(r);
  }));
  let medir = null;
  if (l) {
    const medForm = h("form", { class: "fila form-medicion" },
      h("label", { class: "ancho-2" }, "Comentario", h("input", { name: "comentario", maxlength: 120, placeholder: "Pared norte" })),
      ...[["uds", "Uds"], ["largo", "Largo"], ["ancho", "Ancho"], ["alto", "Alto"]].map(([k, t]) => h("label", {}, t, h("input", { name: k, inputmode: "decimal", class: "corto", autocomplete: "off" }))),
      h("button", { type: "submit" }, "Añadir medición"));
    medForm.addEventListener("submit", intenta(async (ev) => {
      ev.preventDefault();
      const cuerpo = { comentario: valor(medForm, "comentario") || null };
      for (const k of ["uds", "largo", "ancho", "alto"]) cuerpo[`${k}_mil`] = leeMil(valor(medForm, k), k[0].toUpperCase() + k.slice(1));
      if (["uds_mil", "largo_mil", "ancho_mil", "alto_mil"].every((k) => cuerpo[k] === null)) throw new Error("Escribe al menos las unidades, el largo, el ancho o el alto.");
      const r = await api("POST", `/api/lineas-obra/${l.id}/mediciones`, cuerpo);
      if (alCambiar) alCambiar();
      dialogoLineaObra(obraId, r, r.capitulos.flatMap((c) => c.lineas).find((x) => x.id === l.id), alCambiar, otra);
    }));
    medir = h("section", { class: "seccion-dialogo" }, h("h3", {}, "Mediciones"),
      l.mediciones.length ? h("table", { class: "tabla-tickets tabla-mediciones" },
        h("thead", {}, h("tr", {}, h("th", {}, "Comentario"), h("th", { class: "num" }, "Uds"), h("th", { class: "num" }, "Largo"), h("th", { class: "num" }, "Ancho"), h("th", { class: "num" }, "Alto"), h("th", { class: "num" }, "Parcial"), h("th", {}))),
        h("tbody", {}, l.mediciones.map((m) => h("tr", {}, h("td", {}, m.comentario || ""), ...["uds_mil", "largo_mil", "ancho_mil", "alto_mil"].map((k) => h("td", { class: "num" }, numMil(m[k]))), h("td", { class: "num" }, h("strong", {}, numMil(m.parcial_mil))),
          h("td", {}, h("button", { type: "button", class: "pequeno secundario", onclick: intenta(async () => { if (!await confirma("¿Quitar esta medición?", [`${m.comentario ? m.comentario + ": " : ""}${textoMedicion(m)} = ${numMil(m.parcial_mil)}`], "Quitar", true)) return dialogoLineaObra(obraId, v, l, alCambiar); const r = await api("DELETE", `/api/mediciones-obra/${m.id}`); if (alCambiar) alCambiar(); dialogoLineaObra(obraId, r, r.capitulos.flatMap((c) => c.lineas).find((x) => x.id === l.id), alCambiar); }) }, "Quitar"))))),
        h("tfoot", {}, h("tr", {}, h("th", { colspan: 5 }, "Total"), h("th", { class: "num" }, `${numMil(l.cantidad_calculada_mil)} ${l.unidad}`), h("th", {}))))
        : h("p", { class: "tenue pequeno" }, "Sin mediciones: la cantidad es la que escribas arriba. Con mediciones, la cantidad es su suma (unas unidades negativas restan, como un hueco)."),
      medForm,
      h("p", { class: "tenue pequeno" }, `Importe: ${l.cantidad_calculada_mil ? numMil(l.cantidad_calculada_mil) : "0,00"} ${l.unidad} × ${euros(l.precio_cent)} = ${euros(l.importe_cent)}`));
  }
  abreDialogo(h("div", { class: "dialogo-ancho" }, form, medir));
  // R11 (F5): una partida del banco ya trae descripción y precio: el cursor va a la cantidad (o a la medición).
  const primero = otra ? (form.elements.cantidad.disabled ? (medir && medir.querySelector("input")) : form.elements.cantidad) : null;
  (primero || form.elements.descripcion).focus();
}

// Presupuesto para el cliente: hoja A4 imprimible con capítulos, partidas y mediciones, y la firma si la hay.
function verPresupuestoObra(doc, alCambiar) {
  const filas = [];
  for (const c of doc.capitulos) {
    const n = String(c.numero).padStart(2, "0");
    filas.push(h("tr", { class: "fila-fase" }, h("th", { colspan: 4 }, `${n} ${c.nombre}`, doc.estado === "aceptado" && !c.aceptado ? h("span", { class: "pastilla gris" }, " No aceptado") : null)));
    for (const l of c.lineas) {
      filas.push(h("tr", {}, h("td", {}, h("span", { class: "tenue pequeno" }, `${n}.${String(l.numero).padStart(2, "0")}${l.codigo ? " · " + l.codigo : ""} `), l.descripcion,
        l.mediciones.length ? h("ul", { class: "mediciones-obra" }, l.mediciones.map((m) => h("li", {}, `${m.comentario ? m.comentario + ": " : ""}${textoMedicion(m)} = ${numMil(m.parcial_mil)}`))) : null),
        h("td", { class: "num" }, `${numMil(l.cantidad_mil)} ${l.unidad}`), h("td", { class: "num" }, euros(l.precio_cent)), h("td", { class: "num" }, euros(l.importe_cent))));
    }
    filas.push(h("tr", { class: "fila-subtotal" }, h("td", { colspan: 3 }, `Total del capítulo ${n}`), h("td", { class: "num" }, h("strong", {}, euros(c.base_cent)))));
  }
  const tipo = { 1000: "10 %", 2100: "21 %" }[doc.tipo_iva_bp];
  const totales = h("dl", { class: "totales-factura" },
    doc.capitulos.map((c) => [h("dt", {}, `${String(c.numero).padStart(2, "0")} ${c.nombre}`), h("dd", {}, euros(c.base_cent))]),
    h("dt", {}, "Base imponible (sin IVA)"), h("dd", {}, euros(doc.base_cent)),
    h("dt", {}, `IVA del ${tipo}`), h("dd", {}, euros(doc.cuota_cent)),
    h("dt", { class: "total" }, "Total con IVA"), h("dd", { class: "total" }, euros(doc.total_cent)),
    doc.estado === "aceptado" && doc.aceptado_total_cent !== doc.total_cent ? [h("dt", {}, "Aceptado por el cliente"), h("dd", {}, euros(doc.aceptado_total_cent))] : null);
  const firma = doc.estado === "aceptado"
    ? h("section", { class: "firma-doc" },
      h("div", {}, h("span", { class: "tenue" }, "Firma de quien acepta"), h("img", { src: doc.firma_cliente, alt: "Firma de quien acepta" })),
      h("p", {}, `Aceptado y firmado por ${doc.firmante_nombre}${doc.firmante_autorizado ? ` en nombre de ${doc.cliente_nombre}` : ""} el ${fechaHora(doc.decidido_en)}.`),
      h("p", { class: doc.integro ? "aviso-ok" : "alerta" }, doc.integro ? "✓ Comprobado: el presupuesto, la aceptación y la firma no han cambiado desde que se firmaron." : "⚠ El documento o la firma no coinciden con lo que se firmó. Avisa al dueño."))
    : doc.estado === "presentado" ? h("section", { class: "firma-papel" },
      h("div", {}, h("span", { class: "tenue" }, "Firma del cliente (acepta el presupuesto)"), h("div", { class: "hueco-firma" })),
      h("div", {}, h("span", { class: "tenue" }, "Fecha"), h("div", { class: "hueco-firma corto" })))
      : h("p", { class: "nota-factura" }, doc.estado === "rechazado" ? `El cliente no aceptó este presupuesto (${fecha(doc.decidido_en.slice(0, 10))}${doc.nota_decision ? ": " + doc.nota_decision : ""}).` : `${doc.nota_decision || "Sustituido"}: sin efecto.`);
  const acciones = [h("button", { type: "button", class: "secundario", onclick: () => window.print() }, "Imprimir o guardar como PDF"),
    h("button", { type: "button", class: "secundario", onclick: () => dialogoPresupuestoObra(doc.obra_id, alCambiar) }, "Volver al presupuesto")];
  if (doc.estado === "presentado" && !doc.caducado) acciones.push(
    h("button", { type: "button", class: "secundario", onclick: () => dialogoRechazoObra(doc, alCambiar) }, "No lo acepta"),
    h("button", { type: "button", onclick: () => dialogoAceptarObra(doc, alCambiar) }, "Aceptar y firmar en la tablet"));
  abreDialogo(h("article", { class: "documento-factura documento-presupuesto documento-obra" },
    h("div", { class: "cabecera-doc" },
      h("div", { class: "emisor" }, h("strong", {}, doc.empresa_nombre), h("span", {}, "NIF " + doc.empresa_nif), h("span", {}, doc.empresa_domicilio)),
      h("div", { class: "titulo-factura" }, h("span", { class: "tenue" }, "Presupuesto"), h("strong", {}, doc.numero), h("span", {}, "Fecha " + fecha(doc.presentado_en.slice(0, 10))), h("span", {}, `Válido hasta el ${fecha(doc.valido_hasta)}`), doc.caducado ? h("span", { class: "pastilla mal" }, "Caducado") : null)),
    h("section", { class: "destinatario" }, h("span", { class: "tenue" }, "Cliente"), h("strong", {}, doc.cliente_nombre), doc.cliente_nif ? h("span", {}, "NIF " + doc.cliente_nif) : null,
      h("span", {}, `Obra ${doc.obra_numero}: ${doc.obra_nombre}`), h("span", {}, doc.obra_lugar)),
    h("table", { class: "lineas-factura" }, h("thead", {}, h("tr", {}, h("th", {}, "Partida y medición"), h("th", { class: "num" }, "Cantidad"), h("th", { class: "num" }, "Precio sin IVA"), h("th", { class: "num" }, "Importe"))), h("tbody", {}, filas)),
    totales,
    doc.iva_motivo ? h("p", { class: "nota-factura" }, `Tipo de IVA elegido por la empresa: ${doc.iva_motivo}`) : null,
    doc.tipo_iva_bp === 1000 ? h("p", { class: "nota-factura" }, "IVA del 10 % (Ley 37/1992, art. 91.Uno.2.10.º): exige pagar con tarjeta, transferencia, cheque nominativo o ingreso en cuenta.") : null,
    h("p", { class: "nota-factura" }, "Las mediciones son las previstas. Se factura lo que se ejecuta de cada partida, al precio de este presupuesto, en certificaciones con su factura. El IVA de cada factura es el que corresponda según la ley el día que se emite."),
    h("p", { class: "nota-factura" }, `Presentado por ${doc.presentado_por}. Huella del documento: ${doc.documento_sha256.slice(0, 16)}…`),
    firma,
    doc.estado === "aceptado" && doc.desistir_hasta ? h("p", { class: "nota-factura" }, doc.empezar_antes ? `Puede desistir hasta el ${fecha(doc.desistir_hasta)}. Pidió que la obra empezara antes: si desiste, paga la parte hecha.` : `Puede desistir hasta el ${fecha(doc.desistir_hasta)}. No pidió que la obra empezara antes.`) : null,
    doc.desistimiento.length ? h("section", { class: "desistimiento-doc" }, doc.desistimiento.map((x, i) => h("p", { class: i === 0 || x.startsWith("MODELO") ? "titulo-desistimiento" : null }, x))) : null),
  h("div", { class: "acciones no-imprimir" }, acciones));
}

function dialogoAceptarObra(doc, alCambiar) {
  const marcados = new Set(doc.capitulos.map((c) => c.numero));
  const total = h("strong", {});
  const ponTotal = () => {
    const base = doc.capitulos.filter((c) => marcados.has(c.numero)).reduce((t, c) => t + c.base_cent, 0);
    total.textContent = euros(base + Math.round(base * doc.tipo_iva_bp / 10000));
  };
  ponTotal();
  const zona = lienzoFirma();
  const nombre = h("input", { name: "firmante", required: true, maxlength: 120, value: doc.cliente_nombre, autocomplete: "off" });
  const autorizado = h("input", { type: "checkbox" });
  const empieza = h("input", { type: "radio", name: "empezar" }), espera = h("input", { type: "radio", name: "empezar" });
  abreDialogo(h("div", { class: "dialogo-plan" },
    h("h2", {}, `Aceptar el presupuesto ${doc.numero}`),
    h("p", { class: "tenue" }, "El cliente marca los capítulos que acepta. Lo que no marque no se hace."),
    h("div", { class: "lista-aceptar" }, doc.capitulos.map((c) => h("label", { class: "casilla linea-aceptar" },
      h("input", { type: "checkbox", checked: true, onchange: (ev) => { if (ev.target.checked) marcados.add(c.numero); else marcados.delete(c.numero); ponTotal(); } }),
      h("span", {}, h("strong", {}, `${String(c.numero).padStart(2, "0")} ${c.nombre}`)), h("span", { class: "num" }, euros(c.base_cent))))),
    h("p", { class: "total-aceptar" }, "Acepta ", total, ` con IVA, de ${euros(doc.total_cent)} presupuestados`),
    h("label", {}, "Quién firma", nombre),
    h("label", { class: "casilla" }, autorizado, "Firma en nombre del cliente (persona autorizada)"),
    doc.desistir_hasta ? h("fieldset", { class: "pregunta-empezar" }, h("legend", {}, "¿Quiere que la obra empiece ya?"),
      h("p", { class: "tenue pequeno" }, `Si contrata hoy, puede echarse atrás hasta el ${fecha(doc.desistir_hasta)}. Para empezar antes tiene que pedirlo él: queda escrito en lo que firma (RDLeg 1/2007, art. 99.3).`),
      h("label", { class: "casilla" }, empieza, "Sí, pide que se empiece antes y sabe que al terminar pierde ese derecho"),
      h("label", { class: "casilla" }, espera, "No, se espera")) : null,
    zona,
    h("p", { class: "tenue pequeno" }, `Al guardar se apuntan la fecha, la hora y quién lo recoge (${estado.yo.nombre}). La obra pasa a «aceptada».`),
    h("div", { class: "acciones" },
      h("button", { type: "button", class: "secundario", onclick: () => zona.lienzo.borrar() }, "Borrar firma"),
      h("button", { type: "button", class: "secundario", onclick: () => verPresupuestoObra(doc, alCambiar) }, "Volver"),
      h("button", { type: "button", onclick: intenta(async () => {
        if (!marcados.size) throw new Error("Marca al menos un capítulo. Si no acepta ninguno, vuelve y pulsa «No lo acepta».");
        if (!nombre.value.trim()) throw new Error("Escribe quién firma.");
        if (doc.desistir_hasta && !empieza.checked && !espera.checked) throw new Error("Pregúntale si quiere que la obra empiece ya o se espera.");
        if (zona.lienzo.trazos < 5) throw new Error("Falta la firma.");
        const todos = marcados.size === doc.capitulos.length;
        const r = await api("POST", `/api/presupuestos-obra/${doc.id}/aceptar`, { empezar_antes: doc.desistir_hasta ? empieza.checked : null, firma_png_base64: zona.lienzo.toDataURL("image/png"), firmante_nombre: nombre.value.trim(), autorizado: autorizado.checked, capitulos: todos ? null : [...marcados] });
        if (alCambiar) alCambiar();
        avisa("Presupuesto aceptado y firmado. La obra está aceptada.");
        verPresupuestoObra(r.documento, alCambiar);
      }) }, "Guardar firmado"))));
}

// ---------- Reformas (R3, RE2, RE11 y RE12): certificaciones a origen con su factura y sus cobros ----------
// Dueño y oficina. Lo de esta certificación es lo ejecutado a origen menos lo ya certificado. La factura es completa
// (RD 1619/2012, art. 4.1) y el IVA sale con la propuesta del art. 91.Uno.2.10.º de la Ley 37/1992 a la vista.
async function dialogoCertificaciones(obraId, alCambiar) {
  pintaCertificaciones(obraId, await api("GET", `/api/obras/${obraId}/certificaciones`), alCambiar);
}

function estadoCertificacion(c) {
  if (c.anulada) return h("span", { class: "pastilla gris" }, `Anulada (${c.rectificada_por})`);
  if (!c.pendiente_cent) return h("span", { class: "pastilla ok" }, "Cobrada");
  return h("span", { class: "pastilla aviso" }, c.cobrado_cent ? `Faltan ${euros(c.pendiente_cent)}` : "Por cobrar");
}

function pintaCertificaciones(obraId, v, alCambiar) {
  const sig = v.siguiente;
  const lista = v.certificaciones.length ? h("div", { class: "tabla-desliza" }, h("table", { class: "tabla-tickets" },
    h("thead", {}, h("tr", {}, h("th", {}, "N.º"), h("th", {}, "Factura"), h("th", {}, "Periodo"), h("th", { class: "num" }, "Sin IVA"), h("th", { class: "num" }, "Total"), h("th", {}, ""))),
    h("tbody", {}, v.certificaciones.map((c) => h("tr", {},
      h("td", {}, String(c.numero)),
      h("td", {}, h("button", { type: "button", class: "enlace", onclick: intenta(async () => verCertificacion(await api("GET", `/api/certificaciones-obra/${c.id}`), alCambiar)) }, h("strong", {}, c.factura))),
      h("td", { class: "pequeno" }, `${fecha(c.periodo_desde)} – ${fecha(c.periodo_hasta)}`),
      h("td", { class: "num" }, euros(c.base_cent)),
      h("td", { class: "num" }, euros(c.total_cent), h("span", { class: "tenue pequeno bloque" }, c.inversion_sp ? "Inversión del sujeto pasivo" : `IVA ${v.nombres_iva[c.tipo_iva_bp]}`)),
      h("td", {}, estadoCertificacion(c), c.fuera_de_condicion ? h("span", { class: "pastilla mal", title: "Al 10 % y cobrada de una forma que no nombra el art. 91.Uno.2.10.º a)" }, " Cobro fuera de la condición del 10 %") : null))))))
    : h("p", { class: "tenue" }, "Todavía no se ha certificado nada de esta obra.");
  const cuerpo = [];
  if (!v.puede) cuerpo.push(h("p", { class: "alerta" }, v.motivo));
  else if (sig && sig.lineas.every((l) => l.anterior_mil === l.presupuestado_mil)) cuerpo.push(h("p", { class: "aviso-ok" }, "✓ Todo lo aceptado está certificado."));
  else if (sig) cuerpo.push(formularioCertificacion(obraId, v, sig, alCambiar));
  abreDialogo(h("article", { class: "dialogo-ancho presupuesto-obra" },
    h("div", { class: "cabecera-dialogo" }, h("div", {}, h("span", { class: "tenue pequeno" }, `${v.obra.numero} · ${v.obra.estado_texto}`), h("h2", {}, `Certificaciones de ${v.obra.nombre}`))),
    h("p", { class: "total-presupuesto-obra" }, "Certificado sin IVA ", h("strong", {}, euros(v.certificado_cent)), sig ? ` de ${euros(sig.presupuestado_cent)} aceptados` : "", " · Por cobrar ", h("strong", {}, euros(v.pendiente_cent))),
    h("section", { class: "seccion-dialogo" }, h("h3", {}, "Emitidas"), lista),
    v.isp.puede || v.isp.historia.length ? seccionInversion(obraId, v, alCambiar) : null,
    cuerpo,
    h("div", { class: "acciones" }, h("button", { type: "button", class: "secundario", onclick: () => dialogoFichaObra(obraId, alCambiar) }, "Volver a la obra"))));
}

// R6 (RE13): inversión del sujeto pasivo (Ley 37/1992, art. 84.Uno.2.º f). La apunta el dueño o la oficina con lo que
// comunicó el destinatario (Reglamento del IVA, art. 24 quater); vale para las certificaciones siguientes.
function seccionInversion(obraId, v, alCambiar) {
  const i = v.isp, ultimo = i.historia[0];
  const estado = !ultimo ? h("p", { class: v.obra.tipo === "otra_constructora" ? "alerta" : "tenue" }, v.obra.tipo === "otra_constructora" ? "Sin apuntar: antes de certificar, di si esta obra va con inversión del sujeto pasivo." : "Sin apuntar: la obra se factura con IVA.")
    : ultimo.aplica ? h("p", { class: "aviso-ok" }, `✓ Va con inversión del sujeto pasivo: factura sin cuota, con el NIF del cliente y la mención «inversión del sujeto pasivo». ${i.relaciones[ultimo.relacion]} · ${i.objetos[ultimo.objeto]} · comunicado el ${fecha(ultimo.comunicado_el)} (${i.formas[ultimo.forma].charAt(0).toLowerCase() + i.formas[ultimo.forma].slice(1)}${ultimo.nota ? ": " + ultimo.nota : ""}).`)
      : h("p", { class: "tenue" }, `No va con inversión del sujeto pasivo: ${ultimo.nota}`);
  const historia = i.historia.length > 1 ? h("details", {}, h("summary", { class: "tenue pequeno" }, "Lo apuntado antes"),
    h("ul", { class: "lista-visitas pequeno" }, i.historia.slice(1).map((x) => h("li", {}, `${fechaHora(x.creado)} · ${x.persona} · ${x.aplica ? "Con inversión" : "Sin inversión: " + x.nota}`)))) : null;
  return h("section", { class: "seccion-dialogo" }, h("h3", {}, "Inversión del sujeto pasivo"), estado, historia,
    h("p", { class: "tenue pequeno" }, `Va sin IVA en la factura cuando trabajas para un promotor, el contratista principal u otro subcontratista en una urbanización, construcción o rehabilitación, y el destinatario, que es empresa, te lo ha comunicado antes o a la vez (${i.norma}). Lo confirma tu asesor fiscal.`),
    i.puede ? h("div", { class: "acciones" }, h("button", { type: "button", class: "secundario", onclick: () => dialogoInversion(obraId, v, alCambiar) }, ultimo ? "Cambiar lo apuntado" : "Apuntar")) : null);
}

function dialogoInversion(obraId, v, alCambiar) {
  const i = v.isp;
  const opciones = (o) => Object.entries(o).map(([k, t]) => h("option", { value: k }, t));
  const aplicaSel = h("select", { name: "aplica" }, h("option", { value: "si" }, "Sí, va con inversión del sujeto pasivo"), h("option", { value: "no" }, "No va: se factura con IVA"));
  const relacion = h("select", { name: "relacion" }, opciones(i.relaciones)), objeto = h("select", { name: "objeto" }, opciones(i.objetos));
  const forma = h("select", { name: "forma" }, opciones(i.formas));
  const comunicado = h("input", { type: "date", name: "comunicado_el", max: hoyISO(), value: hoyISO() });
  const nota = h("input", { name: "nota", maxlength: 300 });
  const conSi = h("div", {}, h("label", {}, "Trabajas para", relacion), h("label", {}, "La obra es", objeto),
    h("label", {}, "El destinatario te lo comunicó el día", comunicado), h("label", {}, "Cómo", forma));
  const pon = () => { conSi.hidden = aplicaSel.value !== "si"; };
  aplicaSel.addEventListener("change", pon);
  const form = h("form", {}, h("h2", {}, "Inversión del sujeto pasivo"),
    h("p", { class: "tenue pequeno" }, "Vale para las certificaciones siguientes. Lo ya emitido no cambia."),
    h("label", {}, "¿Va con inversión del sujeto pasivo?", aplicaSel), conSi,
    h("label", {}, "Nota (obligatoria si no va, o si la comunicación no es una declaración firmada)", nota),
    h("div", { class: "acciones" }, h("button", { type: "button", class: "secundario", onclick: intenta(() => dialogoCertificaciones(obraId, alCambiar)) }, "Volver"), h("button", { type: "submit" }, "Apuntar")));
  form.addEventListener("submit", intenta(async (e) => {
    e.preventDefault();
    const aplica = aplicaSel.value === "si", n = nota.value.trim() || null;
    const r = await api("POST", `/api/obras/${obraId}/inversion-sujeto-pasivo`, aplica
      ? { aplica, relacion: relacion.value, objeto: objeto.value, comunicado_el: comunicado.value, forma: forma.value, nota: n }
      : { aplica, nota: n });
    for (const a of r.avisos) avisa(a);
    pintaCertificaciones(obraId, r, alCambiar);
  }));
  abreDialogo(form);
}

function formularioCertificacion(obraId, v, sig, alCambiar) {
  const entradas = new Map();
  const hasta = h("input", { type: "date", value: sig.periodo_hasta, min: sig.periodo_desde, max: hoyISO() });
  const filas = sig.lineas.map((l) => {
    const campo = h("input", { class: "corto", inputmode: "decimal", value: numMil(l.anterior_mil), "aria-label": `A origen de ${l.descripcion}` });
    entradas.set(l.linea_id, campo);
    return h("tr", {},
      h("td", { class: "cifra-chip" }, l.numero),
      h("td", {}, l.descripcion, h("span", { class: "tenue pequeno bloque" }, `${euros(l.precio_cent)}/${l.unidad} sin IVA`)),
      h("td", { class: "num" }, `${numMil(l.presupuestado_mil)} ${l.unidad}`),
      h("td", { class: "num" }, numMil(l.anterior_mil)),
      h("td", { class: "num" }, campo),
      h("td", {}, h("button", { type: "button", class: "pequeno secundario", onclick: () => { campo.value = numMil(l.presupuestado_mil); } }, "Todo")));
  });
  const resultado = h("div", {});
  const origen = () => {
    const o = {};
    for (const l of sig.lineas) {
      const mil = aMil(entradas.get(l.linea_id).value || "0");
      if (!Number.isInteger(mil) || mil < 0) throw new Error(`${l.numero} ${l.descripcion}: escribe una cantidad (por ejemplo, 2,5).`);
      if (mil !== l.anterior_mil) o[l.linea_id] = mil;
    }
    return o;
  };
  const calcular = intenta(async () => {
    const cuerpo = { hasta: hasta.value, origen: origen() };
    const c = await api("POST", `/api/obras/${obraId}/certificaciones/calcular`, cuerpo);
    const iva = c.iva;
    const tipo = h("select", {}, Object.entries(v.tipos_iva).map(([bp, t]) => h("option", { value: bp, selected: Number(bp) === iva.propuesto_bp }, t + (Number(bp) === iva.propuesto_bp ? " (propuesto)" : ""))));
    const motivo = h("label", { hidden: true }, "Por qué eliges otro tipo (sale en la factura)", h("input", { maxlength: 300, placeholder: "Por ejemplo: lo ha dicho el asesor" }));
    const totales = h("p", { class: "total-presupuesto-obra" });
    const pon = () => { const bp = Number(tipo.value), q = c.cuotas[tipo.value] ?? 0; motivo.hidden = bp === iva.propuesto_bp; totales.replaceChildren("Esta certificación: ", h("strong", {}, euros(c.base_cent)), iva.inversion_sp ? " sin IVA · Sin cuota: inversión del sujeto pasivo · Total " : ` sin IVA · IVA del ${v.tipos_iva[tipo.value]} ${euros(q)} · Total `, h("strong", {}, euros(c.base_cent + q))); };
    tipo.addEventListener("change", pon); pon();
    const emitir = intenta(async () => {
      const bp = Number(tipo.value), m = motivo.querySelector("input").value.trim();
      if (bp !== iva.propuesto_bp && m.length < 5) throw new Error(`La propuesta es el ${v.tipos_iva[iva.propuesto_bp]}: escribe por qué eliges el ${v.tipos_iva[bp]}.`);
      if (!await confirma(`¿Emitir la certificación n.º ${c.numero} y su factura?`, [iva.inversion_sp ? `Del ${fecha(c.periodo_desde)} al ${fecha(c.periodo_hasta)}: ${euros(c.base_cent)}, sin cuota de IVA (inversión del sujeto pasivo).` : `Del ${fecha(c.periodo_desde)} al ${fecha(c.periodo_hasta)}: ${euros(c.base_cent)} sin IVA, ${euros(c.base_cent + (c.cuotas[tipo.value] ?? 0))} con IVA.`, "La factura sale completa, en la serie de la caja, y no cambia: si hay un error, se anula con una rectificativa."], "Emitir")) return;
      const r = await api("POST", `/api/obras/${obraId}/certificaciones`, { ...cuerpo, tipo_iva_bp: bp, motivo_iva: bp === iva.propuesto_bp ? null : m });
      if (alCambiar) alCambiar();
      avisa(`Certificación n.º ${r.documento.numero} emitida: factura ${r.documento.factura}.`);
      verCertificacion(r.documento, alCambiar);
    });
    resultado.replaceChildren(h("div", {},
      c.errores.length ? h("p", { class: "alerta" }, c.errores.join(" ")) : null,
      h("section", { class: "caja-iva" }, h("h3", {}, iva.inversion_sp ? "Inversión del sujeto pasivo" : "IVA propuesto para esta factura"),
        h("ul", { class: "requisitos-iva" }, iva.requisitos.map((q) => h("li", {}, h("span", { class: `pastilla ${ESTADO_REQUISITO[q.estado][0]}` }, ESTADO_REQUISITO[q.estado][1]), " ", q.texto))),
        h("p", { class: "tenue pequeno" }, iva.inversion_sp ? `Sin cuota de IVA (${v.isp.norma}). Lo confirma tu asesor fiscal.` : `Propuesta: ${v.tipos_iva[iva.propuesto_bp]} (Ley 37/1992, arts. 91.Uno.2.10.º y 90.Uno). El presupuesto iba al ${v.nombres_iva[c.tipo_presupuesto_bp]}. Lo confirma tu asesor fiscal.`)),
      c.puede ? [h("div", { class: "fila" }, h("label", {}, "IVA de la factura", tipo)), motivo, totales,
        h("div", { class: "acciones" }, h("button", { type: "button", onclick: emitir }, "Emitir certificación y factura"))] : null));
  });
  return h("section", { class: "seccion-dialogo" }, h("h3", {}, `Nueva certificación (n.º ${sig.numero})`),
    h("p", { class: "tenue pequeno" }, `Escribe lo ejecutado de cada partida hasta el día que elijas, a origen (desde el principio de la obra). Se factura lo de a origen menos lo ya certificado. Periodo desde el ${fecha(sig.periodo_desde)}.`),
    h("div", { class: "fila" }, h("label", {}, "Hasta el día", hasta)),
    h("div", { class: "tabla-desliza" }, h("table", { class: "tabla-tickets tabla-presupuesto-obra" },
      h("thead", {}, h("tr", {}, h("th", {}, ""), h("th", {}, "Partida"), h("th", { class: "num" }, "Presupuestado"), h("th", { class: "num" }, "Certificado"), h("th", { class: "num" }, "A origen"), h("th", {}, ""))),
      h("tbody", {}, filas))),
    h("div", { class: "acciones" }, h("button", { type: "button", class: "secundario", onclick: calcular }, "Calcular")),
    resultado);
}

function verCertificacion(doc, alCambiar) {
  const tipo = { 1000: "10 %", 2100: "21 %" }[doc.tipo_iva_bp];
  const filas = doc.lineas.map((l) => h("tr", {},
    h("td", {}, h("span", { class: "tenue pequeno" }, `${l.numero}${l.codigo ? " · " + l.codigo : ""} `), l.descripcion),
    h("td", { class: "num" }, `${euros(l.precio_cent)}/${l.unidad}`),
    h("td", { class: "num" }, numMil(l.origen_mil)), h("td", { class: "num" }, numMil(l.anterior_mil)),
    h("td", { class: "num" }, numMil(l.esta_mil)), h("td", { class: "num" }, euros(l.importe_cent))));
  // Repaso (15/12): un cobro apuntado por error se anula con el motivo (no se borra) y deja de contar.
  const cobros = doc.cobros.length ? h("ul", { class: "lista-visitas" }, doc.cobros.map((x) => h("li", {}, h("strong", {}, euros(x.importe_cent)), ` ${NOMBRE_FORMA[x.forma] || x.forma} · ${fechaHora(x.momento)} · ${x.persona}`,
    x.fuera_de_condicion && !x.anulado ? h("span", { class: "pastilla mal" }, " Fuera de la condición del 10 %") : null,
    x.anulado ? h("span", { class: "pastilla gris", title: `${x.anulado_por}, ${fechaHora(x.anulado_en)}` }, ` Anulado: ${x.anulado_motivo}`) : null,
    !x.anulado && !doc.anulada ? h("button", { type: "button", class: "enlace", onclick: () => dialogoAnularCobroObra(doc, x, alCambiar) }, "Anular este cobro") : null))) : null;
  const acciones = [h("button", { type: "button", class: "secundario", onclick: () => window.print() }, "Imprimir o guardar como PDF"),
    h("button", { type: "button", class: "secundario", onclick: intenta(() => dialogoCertificaciones(doc.obra_id, alCambiar)) }, "Volver a las certificaciones")];
  if (!doc.anulada && doc.pendiente_cent) acciones.push(h("button", { type: "button", onclick: () => dialogoCobroCertificacion(doc, alCambiar) }, "Apuntar cobro"));
  if (!doc.anulada && doc.es_ultima && !doc.cobros.some((x) => !x.anulado)) acciones.push(h("button", { type: "button", class: "secundario", onclick: () => dialogoAnularCertificacion(doc, alCambiar) }, "Anular (rectificativa)"));
  abreDialogo(h("article", { class: "documento-factura documento-obra" },
    h("div", { class: "cabecera-doc" },
      h("div", { class: "emisor" }, h("strong", {}, doc.emisor_nombre), h("span", {}, "NIF " + doc.emisor_nif), h("span", {}, doc.emisor_direccion)),
      h("div", { class: "titulo-factura" }, h("span", { class: "tenue" }, "Factura"), h("strong", {}, doc.factura), h("span", {}, "Fecha " + fecha(doc.fecha)), estadoCertificacion(doc))),
    h("section", { class: "destinatario" }, h("span", { class: "tenue" }, "Cliente"), h("strong", {}, doc.destinatario_nombre), h("span", {}, "NIF " + doc.destinatario_nif), h("span", {}, doc.destinatario_direccion),
      h("span", {}, `Obra ${doc.obra_numero}: ${doc.obra_nombre} · ${doc.obra_lugar}`),
      h("span", {}, `Certificación n.º ${doc.numero} del presupuesto ${doc.presupuesto_numero}, a origen. Periodo: del ${fecha(doc.periodo_desde)} al ${fecha(doc.periodo_hasta)}.`)),
    h("div", { class: "tabla-desliza" }, h("table", { class: "lineas-factura" }, h("thead", {}, h("tr", {}, h("th", {}, "Partida"), h("th", { class: "num" }, "Precio sin IVA"), h("th", { class: "num" }, "A origen"), h("th", { class: "num" }, "Anterior"), h("th", { class: "num" }, "Esta"), h("th", { class: "num" }, "Importe"))), h("tbody", {}, filas))),
    h("dl", { class: "totales-factura" },
      h("dt", {}, "Ejecutado a origen"), h("dd", {}, euros(doc.origen_cent)),
      h("dt", {}, "Certificado antes"), h("dd", {}, "−" + euros(doc.anterior_cent)),
      h("dt", {}, "Base imponible (sin IVA)"), h("dd", {}, euros(doc.base_cent)),
      doc.inversion_sp ? [h("dt", {}, "Cuota de IVA"), h("dd", {}, "Sin cuota")] : [h("dt", {}, `IVA del ${tipo}`), h("dd", {}, euros(doc.cuota_cent))],
      h("dt", { class: "total" }, "Total de la factura"), h("dd", { class: "total" }, euros(doc.total_cent))),
    doc.iva_motivo ? h("p", { class: "nota-factura" }, `Tipo de IVA elegido por la empresa: ${doc.iva_motivo}`) : null,
    doc.inversion_sp ? h("p", { class: "nota-factura" }, h("strong", {}, `Operación con ${doc.mencion_isp}.`), ` El impuesto lo declara el destinatario (${doc.norma_isp}).`) : null,
    doc.tipo_iva_bp === 1000 ? h("p", { class: "nota-factura" }, "IVA del 10 % por obra de renovación y reparación de vivienda (Ley 37/1992, art. 91.Uno.2.10.º): el pago tiene que hacerse con tarjeta, transferencia, cheque nominativo o ingreso en cuenta.") : null,
    h("p", { class: "nota-factura" }, `Emitida por ${doc.emitida_por}. Huella del documento: ${doc.documento_sha256.slice(0, 16)}…`),
    h("p", { class: doc.integra ? "aviso-ok" : "alerta" }, doc.integra ? "✓ Comprobado: las cuentas cuadran y la factura no ha cambiado desde que se emitió." : "⚠ La certificación no cuadra o ha cambiado. Avisa al dueño."),
    cobros ? h("section", { class: "no-imprimir" }, h("h3", {}, "Cobros"), cobros) : null,
    h("div", { class: "acciones no-imprimir" }, acciones)));
}

function dialogoCobroCertificacion(doc, alCambiar) {
  const forma = h("select", {}, Object.entries(doc.formas).map(([k, t]) => h("option", { value: k }, t)));
  const importe = h("input", { inputmode: "decimal", value: (doc.pendiente_cent / 100).toFixed(2).replace(".", ","), required: true });
  const aviso = h("p", { class: "alerta", hidden: true });
  const acepto = h("label", { class: "casilla", hidden: true }, h("input", { type: "checkbox" }), "Lo sé y lo cobro así igualmente (queda marcado)");
  const pon = () => {
    const fuera = doc.tipo_iva_bp === 1000 && !doc.formas_del_10.includes(forma.value);
    aviso.hidden = acepto.hidden = !fuera;
    aviso.textContent = fuera ? `Al 10 %, ${doc.formas[forma.value].toLowerCase()} no es de las formas de pago que pide el art. 91.Uno.2.10.º a) de la Ley 37/1992 (tarjeta, transferencia, cheque nominativo o ingreso en cuenta)${forma.value === "bizum" ? "; Bizum no lo nombra: lo confirma tu asesor" : ""}. Qué hacer con la factura lo dice tu asesor fiscal.` : "";
  };
  forma.addEventListener("change", pon); pon();
  const form = h("form", {}, h("h2", {}, `Cobro de la factura ${doc.factura}`),
    h("p", { class: "tenue" }, `Faltan ${euros(doc.pendiente_cent)}. Entra en la caja de hoy.`),
    h("div", { class: "fila" }, h("label", {}, "Forma de pago", forma), h("label", {}, "Importe (€)", importe)),
    doc.formas.efectivo ? null : h("p", { class: "tenue pequeno" }, "Sin efectivo: la obra es de 1.000 € o más y no se cobra en efectivo ni una parte (Ley 7/2012, art. 7.Uno)."),
    aviso, acepto,
    h("div", { class: "acciones" }, h("button", { type: "button", class: "secundario", onclick: () => verCertificacion(doc, alCambiar) }, "Volver"), h("button", { type: "submit" }, "Apuntar cobro")));
  form.addEventListener("submit", intenta(async (ev) => {
    ev.preventDefault();
    const cent = aCent(importe.value);
    if (!Number.isInteger(cent) || cent <= 0) throw new Error("Escribe el importe que se cobra.");
    const r = await api("POST", `/api/certificaciones-obra/${doc.id}/cobros`, { pagos: [{ forma: forma.value, importe_cent: cent }], aviso_aceptado: acepto.querySelector("input").checked, ya_vista: doc.cobrado_cent });
    if (alCambiar) alCambiar();
    avisa(`Cobro apuntado: ${euros(cent)}.`);
    verCertificacion(r, alCambiar);
  }));
  abreDialogo(form);
}

function dialogoAnularCobroObra(doc, cobro, alCambiar) {
  const form = h("form", {}, h("h2", {}, `Anular el cobro de ${euros(cobro.importe_cent)}`),
    h("p", { class: "tenue" }, `De la factura ${doc.factura}, apuntado el ${fechaHora(cobro.momento)} por ${cobro.persona}. No se borra: queda anulado con el motivo y deja de contar en la factura y en la caja de ese día. Con la caja de ese día cerrada, no se puede.`),
    h("label", {}, "Motivo", h("input", { name: "motivo", required: true, minlength: 5, maxlength: 300, placeholder: "Por ejemplo: eran 100 €, no 1.000 €" })),
    h("div", { class: "acciones" }, h("button", { type: "button", class: "secundario", onclick: () => verCertificacion(doc, alCambiar) }, "Volver"), h("button", { type: "submit", class: "peligro" }, "Anular el cobro")));
  form.addEventListener("submit", intenta(async (ev) => {
    ev.preventDefault();
    const r = await api("POST", `/api/cobros-obra/${cobro.id}/anular`, { motivo: valor(form, "motivo") });
    if (alCambiar) alCambiar();
    avisa(`Cobro de ${euros(cobro.importe_cent)} anulado.`);
    verCertificacion(r, alCambiar);
  }));
  abreDialogo(form);
}

function dialogoAnularCertificacion(doc, alCambiar) {
  const form = h("form", {}, h("h2", {}, `Anular la certificación n.º ${doc.numero}`),
    h("p", { class: "tenue" }, `Se emite una rectificativa de la factura ${doc.factura} por el total, en negativo. Lo que certificaba vuelve a estar por certificar.`),
    h("label", {}, "Motivo (sale en la rectificativa)", h("input", { name: "motivo", required: true, minlength: 5, maxlength: 300, placeholder: "Por ejemplo: mal medido el alicatado" })),
    h("div", { class: "acciones" }, h("button", { type: "button", class: "secundario", onclick: () => verCertificacion(doc, alCambiar) }, "Volver"), h("button", { type: "submit", class: "peligro" }, "Emitir rectificativa")));
  form.addEventListener("submit", intenta(async (ev) => {
    ev.preventDefault();
    const r = await api("POST", `/api/certificaciones-obra/${doc.id}/rectificar`, { motivo: valor(form, "motivo") });
    if (alCambiar) alCambiar();
    avisa(`Certificación n.º ${doc.numero} anulada.`);
    pintaCertificaciones(doc.obra_id, r, alCambiar);
  }));
  abreDialogo(form);
}

function dialogoRechazoObra(doc, alCambiar) {
  const form = h("form", {}, h("h2", {}, `${doc.numero}: no lo acepta`),
    h("label", {}, "¿Por qué? (opcional)", h("input", { name: "nota", maxlength: 300, placeholder: "Por ejemplo: le parece caro" })),
    h("p", { class: "tenue pequeno" }, "La obra sigue en presupuesto: puedes cambiarlo y presentar otro, o anular la obra."),
    h("div", { class: "acciones" }, h("button", { type: "button", class: "secundario", onclick: () => verPresupuestoObra(doc, alCambiar) }, "Volver"), h("button", { type: "submit" }, "Apuntar que no lo acepta")));
  form.addEventListener("submit", intenta(async (ev) => {
    ev.preventDefault();
    const r = await api("POST", `/api/presupuestos-obra/${doc.id}/rechazar`, { nota: valor(form, "nota") || null });
    if (alCambiar) alCambiar();
    avisa(`${doc.numero}: no aceptado.`);
    pintaPresupuestoObra(doc.obra_id, r, alCambiar);
  }));
  abreDialogo(form);
}

// ---------- Reformas (R4, RE3): partes de trabajo diarios y pedidos a proveedores desde la obra ----------
// Todo el equipo hace los partes (sin importes) y los cierra con la firma del cliente; el jefe de obra pide material
// y lo recibe con el albarán, sin ver costes. La factura del proveedor la apuntan el dueño y la oficina.
function cantidadTexto(mil) { const e = Math.floor(mil / 1000), r = mil % 1000; return `${e.toLocaleString("es-ES")}${r ? "," + String(r).padStart(3, "0").replace(/0+$/, "") : ""}`; }
function aDec(texto) { const n = Number(String(texto).replace(",", ".")); return Number.isFinite(n) && n > 0 ? Math.round(n * 10) : null; }
function pastillaParte(p) { return h("span", { class: `pastilla ${{ abierto: "aviso", cerrado: "ok", anulado: "gris" }[p.estado]}` }, p.estado === "cerrado" && !p.firmante_nombre ? "Cerrado sin firma" : p.estado_texto); }

async function dialogoPartes(obraId, alCambiar) {
  const v = await api("GET", `/api/obras/${obraId}/partes`);
  const nuevo = h("form", { class: "seccion-dialogo" },
    h("h3", {}, "Parte nuevo"),
    h("div", { class: "fila" }, h("label", {}, "Día", h("input", { name: "fecha", type: "date", value: hoyISO(), max: hoyISO(), min: v.obra.inicio || null, required: true }))),
    h("label", {}, "Qué se ha hecho", h("textarea", { name: "trabajo", rows: 3, maxlength: 2000, required: true, placeholder: "Desmontado el plato de ducha, picado del alicatado…" })),
    h("label", {}, "Incidencias (si las hay)", h("textarea", { name: "incidencias", rows: 2, maxlength: 1000, placeholder: "Lo que se retrasa y por qué, lo que se ha encontrado…" })),
    h("div", { class: "acciones" }, h("button", { type: "submit" }, "Abrir el parte")));
  nuevo.addEventListener("submit", intenta(async (ev) => {
    ev.preventDefault();
    const r = await api("POST", `/api/obras/${obraId}/partes`, { fecha: valor(nuevo, "fecha"), trabajo: valor(nuevo, "trabajo"), incidencias: valor(nuevo, "incidencias") || null });
    avisa(`Parte del ${fecha(r.fecha)} abierto: apunta las horas y las fotos.`);
    verParte(r, v, alCambiar);
  }));
  const lista = v.partes.length ? h("div", { class: "tabla-desliza" }, h("table", { class: "tabla-tickets" },
    h("thead", {}, h("tr", {}, h("th", {}, "Día"), h("th", {}, "Qué se ha hecho"), h("th", { class: "num" }, "Horas"), h("th", {}, ""))),
    h("tbody", {}, v.partes.map((p) => h("tr", { tabindex: 0, onclick: intenta(async () => verParte(await api("GET", `/api/partes-obra/${p.id}`), v, alCambiar)) },
      h("td", {}, h("strong", {}, fecha(p.fecha))),
      h("td", {}, p.trabajo.length > 90 ? p.trabajo.slice(0, 90) + "…" : p.trabajo, p.incidencias ? h("span", { class: "tenue pequeno bloque" }, "⚠ " + p.incidencias) : null),
      h("td", { class: "num" }, horasTexto(p.total_dec), h("span", { class: "tenue pequeno bloque" }, `${p.operarios} ${p.operarios === 1 ? "operario" : "operarios"}${p.fotos ? ` · ${p.fotos} foto${p.fotos === 1 ? "" : "s"}` : ""}`)),
      h("td", {}, pastillaParte(p)))))))
    : h("p", { class: "tenue" }, "Todavía no hay partes de esta obra.");
  abreDialogo(h("article", { class: "dialogo-ancho presupuesto-obra" },
    h("div", { class: "cabecera-dialogo" }, h("div", {}, h("span", { class: "tenue pequeno" }, `${v.obra.numero} · ${v.obra.estado_texto}`), h("h2", {}, `Partes de ${v.obra.nombre}`))),
    v.falta_hoy ? h("p", { class: "alerta" }, "Falta el parte de hoy.") : null,
    h("p", { class: "total-presupuesto-obra" }, "Horas en la obra ", h("strong", {}, horasTexto(v.total_dec)), ` en ${v.partes.filter((p) => p.estado !== "anulado").length} partes`),
    h("section", { class: "seccion-dialogo" }, h("h3", {}, "Partes"), lista),
    v.puede ? nuevo : null,
    h("div", { class: "acciones" }, h("button", { type: "button", class: "secundario", onclick: () => dialogoFichaObra(obraId, alCambiar) }, "Volver a la obra"))));
}

function verParte(p, v, alCambiar) {
  const abierto = p.estado === "abierto";
  const vuelve = intenta(async () => verParte(await api("GET", `/api/partes-obra/${p.id}`), v, alCambiar));
  const fotos = h("div", { class: "fotos-parte" });
  p.fotos.forEach(async (f) => {
    try {
      const resp = await fetch(`/api/partes-obra/fotos/${f.id}`, { headers: { Authorization: "Bearer " + estado.token } });
      if (!resp.ok) return;
      const img = h("img", { src: URL.createObjectURL(await resp.blob()), alt: f.nota || `Foto del parte del ${fecha(p.fecha)}`, class: "foto-parte" });
      fotos.append(h("figure", {}, img, abierto ? h("button", { type: "button", class: "enlace pequeno", onclick: intenta(async () => { if (!await confirma("¿Quitar esta foto del parte?", ["Mientras el parte está abierto se puede volver a añadir."], "Quitar")) return; verParte(await api("DELETE", `/api/partes-obra/fotos/${f.id}`), v, alCambiar); }) }, "Quitar") : (f.nota ? h("figcaption", { class: "tenue pequeno" }, f.nota) : null)));
    } catch (e) { /* la foto no se pinta; el resto del parte sí */ }
  });
  const horas = p.horas.length ? h("table", { class: "tabla-tickets" },
    h("tbody", {}, p.horas.map((x) => h("tr", {}, h("td", {}, h("strong", {}, x.operario), x.nota ? h("span", { class: "tenue pequeno bloque" }, x.nota) : null),
      h("td", { class: "pequeno" }, x.partida || h("span", { class: "tenue" }, "Sin partida")), h("td", { class: "num" }, horasTexto(x.horas_dec)),
      h("td", {}, abierto ? h("button", { type: "button", class: "enlace pequeno", onclick: intenta(async () => { if (!await confirma(`¿Quitar las horas de ${x.operario}?`, ["Mientras el parte está abierto se pueden volver a apuntar."], "Quitar")) return; verParte(await api("DELETE", `/api/partes-obra/horas/${x.id}`), v, alCambiar); }) }, "Quitar") : null)))),
    h("tfoot", {}, h("tr", {}, h("td", { colspan: 2 }, "Total"), h("td", { class: "num" }, h("strong", {}, horasTexto(p.total_dec))), h("td", {}))))
    : h("p", { class: "tenue" }, "Sin horas todavía.");
  let anadir = null;
  if (abierto) {
    const quien = h("select", { name: "quien" }, v.equipo.map((x) => h("option", { value: x.id, selected: x.id === estado.yo.id }, x.nombre)), h("option", { value: "" }, "Otra persona (escribe su nombre)"));
    const nombre = h("input", { name: "operario", maxlength: 120, placeholder: "Nombre del operario", hidden: true });
    quien.addEventListener("change", () => { nombre.hidden = quien.value !== ""; });
    const form = h("form", { class: "seccion-dialogo" }, h("h3", {}, "Añadir horas"),
      h("div", { class: "fila" }, h("label", {}, "Quién", quien, nombre), h("label", {}, "Horas", h("input", { name: "horas", inputmode: "decimal", required: true, placeholder: "8 o 7,5", size: 5 }))),
      h("label", {}, "En qué partida (si se sabe)", h("select", { name: "linea" }, h("option", { value: "" }, "Sin partida"), v.partidas.map((x) => h("option", { value: x.id }, `${x.numero} ${x.descripcion}`)))),
      h("div", { class: "acciones" }, h("button", { type: "submit" }, "Añadir horas")));
    form.addEventListener("submit", intenta(async (ev) => {
      ev.preventDefault();
      const dec = aDec(valor(form, "horas"));
      if (!dec) throw new Error("Escribe las horas (8 o 7,5).");
      const cuerpo = { horas_dec: dec, linea_id: valor(form, "linea") ? Number(valor(form, "linea")) : null };
      if (quien.value) cuerpo.persona_id = Number(quien.value); else cuerpo.operario = nombre.value.trim();
      verParte(await api("POST", `/api/partes-obra/${p.id}/horas`, cuerpo), v, alCambiar);
    }));
    // R11 (F11 de la auditoría R10): el botón «Hacer o elegir foto» del Taller (T16, F16), no el campo del navegador.
    const foto = h("input", { type: "file", class: "oculto-archivo", accept: "image/jpeg,image/png,image/webp", capture: "environment", "aria-label": "Hacer o elegir una foto del parte" });
    foto.addEventListener("change", intenta(async () => {
      const archivo = foto.files[0];
      if (!archivo) return;
      const contenido = await new Promise((ok, mal) => { const lector = new FileReader(); lector.onload = () => ok(String(lector.result).split(",")[1]); lector.onerror = mal; lector.readAsDataURL(archivo); });
      verParte(await api("POST", `/api/partes-obra/${p.id}/fotos`, { contenido_base64: contenido }), v, alCambiar);
      avisa("Foto guardada.");
    }));
    anadir = [form, h("div", { class: "seccion-dialogo" }, h("h3", {}, "Añadir una foto"), h("label", { class: "boton secundario boton-archivo" }, "Hacer o elegir foto", foto))];
  }
  const acciones = [h("button", { type: "button", class: "secundario", onclick: intenta(() => dialogoPartes(p.obra_id, alCambiar)) }, "Volver a los partes")];
  if (abierto) acciones.push(h("button", { type: "button", onclick: () => dialogoCerrarParte(p, v, alCambiar) }, "Cerrar y firmar"));
  if (p.estado !== "anulado" && esGestion()) acciones.push(h("button", { type: "button", class: "secundario", onclick: () => dialogoAnularObraDoc(`Anular el parte del ${fecha(p.fecha)}`, "Queda guardado, con lo firmado, y se puede hacer otro del mismo día.", `/api/partes-obra/${p.id}/anular`, (r) => verParte(r, v, alCambiar), () => verParte(p, v, alCambiar)) }, "Anular"));
  abreDialogo(h("article", { class: "dialogo-ancho presupuesto-obra" },
    h("div", { class: "cabecera-dialogo" }, h("div", {}, h("span", { class: "tenue pequeno" }, `${v.obra.numero} · ${v.obra.nombre}`), h("h2", {}, `Parte del ${fecha(p.fecha)} `, pastillaParte(p)))),
    h("section", { class: "seccion-dialogo" }, h("h3", {}, "Qué se ha hecho"), h("p", { class: "texto-largo" }, p.trabajo),
      p.incidencias ? [h("h3", {}, "Incidencias"), h("p", { class: "texto-largo" }, p.incidencias)] : null),
    h("section", { class: "seccion-dialogo" }, h("h3", {}, "Horas"), horas),
    p.fotos.length ? h("section", { class: "seccion-dialogo" }, h("h3", {}, `Fotos (${p.fotos.length})`), fotos) : null,
    anadir,
    p.estado !== "abierto" && p.cerrado_en ? h("section", { class: "seccion-dialogo" },
      h("p", {}, p.firmante_nombre ? `Firmado por ${p.firmante_nombre} el ${fecha(p.cerrado_en.slice(0, 10))} a las ${p.cerrado_en.slice(11, 16)}.` : `Cerrado sin firma: ${p.sin_firma_motivo}`),
      p.firma_cliente ? h("img", { src: p.firma_cliente, alt: "Firma del cliente", class: "firma-guardada" }) : null,
      h("p", { class: p.integro ? "aviso-ok" : "alerta" }, p.integro ? "✓ Comprobado: el parte no ha cambiado desde que se cerró." : "⚠ El parte ha cambiado desde que se cerró. Avisa al dueño.")) : null,
    p.estado === "anulado" ? h("p", { class: "alerta" }, `Anulado por ${p.anulado_por_nombre}: ${p.nota_anulacion}`) : null,
    h("div", { class: "acciones" }, acciones)));
}

function dialogoCerrarParte(p, v, alCambiar) {
  // Si alguien ha apuntado horas o fotos mientras se firmaba, no se cierra: se enseña el parte de ahora.
  const cambiado = async (e) => { if (e.cambiado) verParte(await api("GET", `/api/partes-obra/${p.id}`), v, alCambiar); throw e; };
  const zona = lienzoFirma();
  const nombre = h("input", { maxlength: 120, autocomplete: "off", placeholder: "Nombre de quien firma" });
  const autorizado = h("input", { type: "checkbox" });
  const motivo = h("input", { maxlength: 300, placeholder: "El cliente no estaba en casa" });
  abreDialogo(h("div", { class: "dialogo-plan" },
    h("h2", {}, `Cerrar el parte del ${fecha(p.fecha)}`),
    h("p", { class: "tenue" }, `${p.horas.length} ${p.horas.length === 1 ? "línea" : "líneas"} de horas (${horasTexto(p.total_dec)}) y ${p.fotos.length} foto${p.fotos.length === 1 ? "" : "s"}. Cerrado, el parte ya no cambia.`),
    h("label", {}, "Quién firma", nombre),
    h("label", { class: "casilla" }, autorizado, "Firma en nombre del cliente (persona autorizada)"),
    zona,
    h("details", { class: "nueva-formula" }, h("summary", {}, "El cliente no está: cerrar sin firma"), h("label", {}, "Por qué", motivo),
      h("div", { class: "acciones" }, h("button", { type: "button", class: "secundario", onclick: intenta(async () => {
        if (!motivo.value.trim()) throw new Error("Escribe por qué se cierra sin firma.");
        verParte(await api("POST", `/api/partes-obra/${p.id}/cerrar`, { sin_firma_motivo: motivo.value.trim(), huella_vista: p.huella }).catch(cambiado), v, alCambiar);
        avisa("Parte cerrado sin firma.");
      }) }, "Cerrar sin firma"))),
    h("div", { class: "acciones" },
      h("button", { type: "button", class: "secundario", onclick: () => zona.lienzo.borrar() }, "Borrar firma"),
      h("button", { type: "button", class: "secundario", onclick: () => verParte(p, v, alCambiar) }, "Volver"),
      h("button", { type: "button", onclick: intenta(async () => {
        if (!nombre.value.trim()) throw new Error("Escribe quién firma.");
        if (zona.lienzo.trazos < 5) throw new Error("Falta la firma.");
        verParte(await api("POST", `/api/partes-obra/${p.id}/cerrar`, { firma_png_base64: zona.lienzo.toDataURL("image/png"), firmante_nombre: nombre.value.trim(), autorizado: autorizado.checked, huella_vista: p.huella }).catch(cambiado), v, alCambiar);
        avisa("Parte cerrado y firmado.");
      }) }, "Guardar firmado"))));
}

function pastillaPedido(p) {
  if (p.estado === "recibido") return h("span", { class: `pastilla ${p.incompleto ? "aviso" : "ok"}` }, p.incompleto ? "Recibido, falta algo" : "Recibido");
  return h("span", { class: `pastilla ${p.estado === "pedido" ? "conf" : "gris"}` }, p.estado_texto);
}

async function dialogoPedidosObra(obraId, alCambiar) {
  const v = await api("GET", `/api/obras/${obraId}/pedidos`);
  const lista = v.pedidos.length ? h("div", { class: "tabla-desliza" }, h("table", { class: "tabla-tickets" },
    h("thead", {}, h("tr", {}, h("th", {}, "Pedido"), h("th", {}, "Proveedor"), h("th", {}, "Material"), v.con_costes ? h("th", { class: "num" }, "Coste sin IVA") : null, h("th", {}, ""))),
    h("tbody", {}, v.pedidos.map((p) => h("tr", { tabindex: 0, onclick: () => verPedidoObra(p, v, alCambiar) },
      h("td", {}, h("strong", {}, p.numero), h("span", { class: "tenue pequeno bloque" }, fecha(p.pedido_en.slice(0, 10)))),
      h("td", {}, p.proveedor),
      h("td", { class: "pequeno" }, p.lineas.map((x) => `${cantidadTexto(x.cantidad_mil)} ${x.unidad} ${x.descripcion}`).join(" · ")),
      v.con_costes ? h("td", { class: "num" }, p.coste_cent == null ? h("span", { class: "tenue" }, p.estado === "recibido" ? "Sin factura" : "—") : euros(p.coste_cent)) : null,
      h("td", {}, pastillaPedido(p)))))))
    : h("p", { class: "tenue" }, "Todavía no se ha pedido nada para esta obra.");
  abreDialogo(h("article", { class: "dialogo-ancho presupuesto-obra" },
    h("div", { class: "cabecera-dialogo" }, h("div", {}, h("span", { class: "tenue pequeno" }, `${v.obra.numero} · ${v.obra.estado_texto}`), h("h2", {}, `Pedidos de ${v.obra.nombre}`))),
    v.con_costes ? h("p", { class: "total-presupuesto-obra" }, "Material recibido sin IVA ", h("strong", {}, euros(v.coste_cent)), v.sin_factura ? ` · ${v.sin_factura} sin la factura del proveedor` : "", ` · ${v.pendientes} por llegar`)
      : h("p", { class: "total-presupuesto-obra" }, `${v.pendientes} por llegar`),
    h("section", { class: "seccion-dialogo" }, h("h3", {}, "Pedidos"), lista),
    v.puede ? formularioPedidoObra(obraId, v, alCambiar) : null,
    h("div", { class: "acciones" }, h("button", { type: "button", class: "secundario", onclick: () => dialogoFichaObra(obraId, alCambiar) }, "Volver a la obra"))));
}

function formularioPedidoObra(obraId, v, alCambiar) {
  if (!v.proveedores.length) return h("p", { class: "alerta" }, esGestion() ? "Da de alta un proveedor para poder pedir (abajo)." : "Todavía no hay proveedores: los da de alta la oficina.");
  const filas = h("div", {});
  const fila = () => h("div", { class: "fila linea-pedido" },
    h("label", {}, "Qué", h("input", { name: "descripcion", maxlength: 200, placeholder: "Azulejo blanco 20×30" })),
    h("label", {}, "Cuánto", h("input", { name: "cantidad", inputmode: "decimal", size: 5 })),
    h("label", {}, "Unidad", h("input", { name: "unidad", maxlength: 12, size: 5, placeholder: "m², saco…" })),
    h("label", {}, "Para", h("select", { name: "linea" }, h("option", { value: "" }, "—"), v.partidas.map((x) => h("option", { value: x.id }, `${x.numero} ${x.descripcion}`)))));
  filas.append(fila());
  const form = h("form", { class: "seccion-dialogo" }, h("h3", {}, "Pedido nuevo"),
    h("div", { class: "fila" },
      h("label", {}, "Proveedor", h("select", { name: "proveedor" }, v.proveedores.map((x) => h("option", { value: x.id }, x.nombre + (x.telefono ? ` · ${tel(x.telefono)}` : ""))))),
      h("label", {}, "Dónde", h("select", { name: "entrega" }, Object.entries(v.entregas).map(([k, t]) => h("option", { value: k }, t)))),
      h("label", {}, "Para el día", h("input", { name: "prevista", type: "date", min: hoyISO() }))),
    filas,
    h("button", { type: "button", class: "enlace", onclick: () => filas.append(fila()) }, "+ Otra línea"),
    h("label", {}, "Nota para el proveedor", h("input", { name: "nota", maxlength: 500, placeholder: "Llamar antes de subir; tercer piso sin ascensor" })),
    h("p", { class: "tenue pequeno" }, "El programa prepara el texto del pedido para que lo mandes tú: no escribe al proveedor."),
    h("div", { class: "acciones" }, h("button", { type: "submit" }, "Hacer el pedido")));
  form.addEventListener("submit", intenta(async (ev) => {
    ev.preventDefault();
    const lineas = [...filas.querySelectorAll(".linea-pedido")].map((f) => ({ d: f.querySelector("[name=descripcion]").value.trim(), c: (() => { const m = aMil(f.querySelector("[name=cantidad]").value); return m > 0 ? m : null; })(), u: f.querySelector("[name=unidad]").value.trim(), l: f.querySelector("[name=linea]").value }))
      .filter((x) => x.d || x.c || x.u).map((x) => { if (!x.d || !x.c || !x.u) throw new Error("Cada línea lleva qué, cuánto y la unidad."); return { descripcion: x.d, cantidad_mil: x.c, unidad: x.u, linea_id: x.l ? Number(x.l) : null }; });
    if (!lineas.length) throw new Error("Escribe al menos una línea.");
    const r = await api("POST", `/api/obras/${obraId}/pedidos`, { proveedor_id: Number(valor(form, "proveedor")), entrega: valor(form, "entrega"), entrega_prevista: valor(form, "prevista") || null, nota: valor(form, "nota") || null, lineas });
    avisa(`Pedido ${r.numero} hecho. Copia el texto y mándalo al proveedor.`);
    verPedidoObra(r, v, alCambiar);
  }));
  return form;
}

function verPedidoObra(p, v, alCambiar) {
  const volver = intenta(async () => dialogoPedidosObra(p.obra_id, alCambiar));
  const acciones = [h("button", { type: "button", class: "secundario", onclick: volver }, "Volver a los pedidos")];
  if (p.estado === "pedido") {
    acciones.push(h("button", { type: "button", class: "secundario", onclick: intenta(async () => { await navigator.clipboard.writeText(p.documento); avisa("Texto del pedido copiado."); }) }, "Copiar el texto"));
    acciones.push(h("button", { type: "button", onclick: () => dialogoRecibirPedido(p, v, alCambiar) }, "Ha llegado"));
    if (esGestion() || p.pedido_por === estado.yo.id) acciones.push(h("button", { type: "button", class: "secundario", onclick: () => dialogoAnularObraDoc(`Anular el pedido ${p.numero}`, "Avisa tú al proveedor: el programa no le escribe.", `/api/pedidos-obra/${p.id}/anular`, (r) => verPedidoObra(r, v, alCambiar), () => verPedidoObra(p, v, alCambiar)) }, "Anular"));
  }
  if (p.estado === "recibido" && v.con_costes && !p.factura_numero) acciones.push(h("button", { type: "button", onclick: () => dialogoFacturaPedido(p, v, alCambiar) }, "Apuntar la factura del proveedor"));
  abreDialogo(h("article", { class: "dialogo-ancho presupuesto-obra" },
    h("div", { class: "cabecera-dialogo" }, h("div", {}, h("span", { class: "tenue pequeno" }, `${v.obra.numero} · ${v.obra.nombre}`), h("h2", {}, `Pedido ${p.numero} `, pastillaPedido(p)))),
    h("p", {}, `${p.proveedor} · ${p.entrega_texto}${p.entrega_prevista ? ` · para el ${fecha(p.entrega_prevista)}` : ""} · pedido por ${p.pedido_por_nombre}`),
    h("table", { class: "tabla-tickets" }, h("thead", {}, h("tr", {}, h("th", {}, "N.º"), h("th", {}, "Qué"), h("th", { class: "num" }, "Pedido"), p.estado === "recibido" ? h("th", { class: "num" }, "Llegó") : null, v.con_costes && p.factura_numero ? h("th", { class: "num" }, "Coste sin IVA") : null)),
      h("tbody", {}, p.lineas.map((x) => h("tr", {}, h("td", {}, String(x.numero)), h("td", {}, x.descripcion, x.partida ? h("span", { class: "tenue pequeno bloque" }, x.partida) : null),
        h("td", { class: "num" }, `${cantidadTexto(x.cantidad_mil)} ${x.unidad}`),
        p.estado === "recibido" ? h("td", { class: "num" }, `${cantidadTexto(x.recibido_mil || 0)} ${x.unidad}`) : null,
        v.con_costes && p.factura_numero ? h("td", { class: "num" }, x.coste_cent == null ? "—" : euros(x.coste_cent)) : null)))),
    p.estado === "recibido" ? h("p", {}, `Llegó con el albarán ${p.albaran} el ${fecha(p.recibido_en.slice(0, 10))}${p.nota_recepcion ? ` · ${p.nota_recepcion}` : ""}.`) : null,
    v.con_costes && p.factura_numero ? h("p", {}, `Factura del proveedor ${p.factura_numero} del ${fecha(p.factura_fecha)}: `, h("strong", {}, euros(p.coste_cent)), " sin IVA.") : null,
    p.estado === "anulado" ? h("p", { class: "alerta" }, `Anulado: ${p.nota_anulacion}`) : null,
    h("details", { class: "nueva-formula" }, h("summary", {}, "Texto del pedido"), h("pre", { class: "documento" }, p.documento)),
    h("div", { class: "acciones" }, acciones)));
}

function dialogoRecibirPedido(p, v, alCambiar) {
  const cantidades = new Map();
  const form = h("form", { class: "dialogo-plan" }, h("h2", {}, `Llega el pedido ${p.numero}`),
    h("label", {}, "Número del albarán", h("input", { name: "albaran", maxlength: 60, required: true })),
    h("p", { class: "tenue pequeno" }, "Si llega menos de algo, cámbialo y di en la nota qué falta (se pide aparte)."),
    p.lineas.map((x) => { const i = h("input", { inputmode: "decimal", size: 6, value: cantidadTexto(x.cantidad_mil) }); cantidades.set(x.numero, [i, x]); return h("label", {}, `${x.numero}. ${x.descripcion} (${x.unidad})`, i); }),
    h("label", {}, "Nota", h("input", { name: "nota", maxlength: 300 })),
    h("div", { class: "acciones" }, h("button", { type: "button", class: "secundario", onclick: () => verPedidoObra(p, v, alCambiar) }, "Volver"), h("button", { type: "submit" }, "Apuntar que ha llegado")));
  form.addEventListener("submit", intenta(async (ev) => {
    ev.preventDefault();
    const recibido = {};
    for (const [n, [i, x]] of cantidades) { const m = aMil(i.value); if (!Number.isFinite(m) || m < 0) throw new Error(`Lo que llegó de la línea ${n} no es una cantidad.`); if (m !== x.cantidad_mil) recibido[n] = m; }
    verPedidoObra(await api("POST", `/api/pedidos-obra/${p.id}/recibir`, { albaran: valor(form, "albaran"), recibido: Object.keys(recibido).length ? recibido : null, nota: valor(form, "nota") || null }), v, alCambiar);
    avisa("Material recibido.");
  }));
  abreDialogo(form);
}

function dialogoFacturaPedido(p, v, alCambiar) {
  const llegadas = p.lineas.filter((x) => x.recibido_mil);
  const costes = new Map(llegadas.map((x) => [x.numero, h("input", { inputmode: "decimal", size: 8, placeholder: "0,00" })]));
  const form = h("form", { class: "dialogo-plan" }, h("h2", {}, `Factura del proveedor del pedido ${p.numero}`),
    h("div", { class: "fila" }, h("label", {}, "Número", h("input", { name: "numero", maxlength: 60, required: true })), h("label", {}, "Fecha", h("input", { name: "fecha", type: "date", max: hoyISO(), value: hoyISO(), required: true }))),
    h("p", { class: "tenue pequeno" }, "Precio por unidad sin IVA, como viene en la factura. Lo usará el coste real de la obra."),
    llegadas.map((x) => h("label", {}, `${x.numero}. ${x.descripcion} · llegó ${cantidadTexto(x.recibido_mil)} ${x.unidad}`, costes.get(x.numero))),
    h("div", { class: "acciones" }, h("button", { type: "button", class: "secundario", onclick: () => verPedidoObra(p, v, alCambiar) }, "Volver"), h("button", { type: "submit" }, "Apuntar la factura")));
  form.addEventListener("submit", intenta(async (ev) => {
    ev.preventDefault();
    const c = {};
    for (const [n, i] of costes) { const cent = aCent(i.value); if (!Number.isFinite(cent) || cent < 0) throw new Error(`Falta el coste de la línea ${n}.`); c[n] = cent; }
    verPedidoObra(await api("POST", `/api/pedidos-obra/${p.id}/factura`, { numero: valor(form, "numero"), fecha: valor(form, "fecha"), costes: c }), v, alCambiar);
    avisa("Factura del proveedor apuntada.");
  }));
  abreDialogo(form);
}

// Anular un parte o un pedido de obra (R4): ventana propia con el motivo, que queda guardado.
function dialogoAnularObraDoc(titulo, texto, ruta, alHecho, alVolver) {
  const form = h("form", {}, h("h2", {}, titulo), h("p", { class: "tenue" }, texto),
    h("label", {}, "¿Por qué?", h("input", { name: "nota", required: true, minlength: 3, maxlength: 300 })),
    h("div", { class: "acciones" }, h("button", { type: "button", class: "secundario", onclick: alVolver }, "Volver"), h("button", { type: "submit", class: "peligro" }, "Anular")));
  form.addEventListener("submit", intenta(async (ev) => {
    ev.preventDefault();
    alHecho(await api("POST", ruta, { nota: valor(form, "nota") }));
    avisa("Anulado.");
  }));
  abreDialogo(form);
  form.elements.nota.focus();
}

// ---------- Reformas (R5, RE4): coste real de la obra frente a lo presupuestado ----------
// Dueño y oficina. Mano de obra = horas de los partes × coste por hora del día; material = pedidos con su factura y
// compras sin pedido; subcontratas, maquinaria y otros = facturas apuntadas aquí. Todo sin IVA.
async function dialogoCosteObra(obraId, alCambiar) {
  const v = await api("GET", `/api/obras/${obraId}/coste`);
  const pct = (bp) => `${Math.floor(bp / 100)} %`;
  const filaParte = (p) => {
    const pasa = p.presupuestado_cent != null && p.real_cent > p.presupuestado_cent;
    return h("tr", { class: pasa ? "fila-desvio" : null }, h("td", {}, p.texto), h("td", { class: "num" }, p.presupuestado_cent == null ? h("span", { class: "tenue" }, "—") : euros(p.presupuestado_cent)), h("td", { class: "num" }, euros(p.real_cent)),
      h("td", { class: "num" }, p.presupuestado_cent == null ? "" : h("span", { class: pasa ? "pastilla mal" : "tenue" }, euros(p.presupuestado_cent - p.real_cent))));
  };
  const tabla = h("div", { class: "tabla-desliza" }, h("table", { class: "tabla-tickets" },
    h("thead", {}, h("tr", {}, h("th", {}, "Parte"), h("th", { class: "num" }, "Presupuestado"), h("th", { class: "num" }, "Coste real"), h("th", { class: "num" }, "Queda"))),
    h("tbody", {}, v.partes.map(filaParte), v.otros_cent ? h("tr", {}, h("td", {}, "Otros gastos"), h("td", { class: "num" }, h("span", { class: "tenue" }, "—")), h("td", { class: "num" }, euros(v.otros_cent)), h("td", {})) : null,
      h("tr", { class: "fila-total" }, h("td", {}, h("strong", {}, "Total sin IVA")), h("td", { class: "num" }, h("strong", {}, euros(v.presupuestado_cent))), h("td", { class: "num" }, h("strong", {}, euros(v.real_cent))),
        h("td", { class: "num" }, v.margen_cent == null ? "" : h("strong", { class: v.margen_cent < 0 ? "pastilla mal" : null }, euros(v.margen_cent)))))));
  const avance = h("div", { class: "barras-avance" },
    h("p", {}, "Ejecutado (certificado a origen) ", h("strong", {}, pct(v.avance_bp))), h("progress", { max: 10000, value: v.avance_bp, "aria-label": "Ejecutado" }),
    h("p", {}, "Gastado de lo presupuestado ", h("strong", {}, pct(v.gastado_bp))), h("progress", { class: v.gastado_bp - v.avance_bp > v.desvio_puntos * 100 ? "desvio" : null, max: 10000, value: Math.min(v.gastado_bp, 10000), "aria-label": "Gastado" }));
  const gastos = v.gastos.length ? h("div", { class: "tabla-desliza" }, h("table", { class: "tabla-tickets" },
    h("thead", {}, h("tr", {}, h("th", {}, "Factura"), h("th", {}, "Tipo"), h("th", {}, "Concepto"), h("th", { class: "num" }, "Sin IVA"), h("th", {}, ""))),
    h("tbody", {}, v.gastos.map((g) => h("tr", { class: g.anulado ? "anulada" : null },
      h("td", {}, h("strong", {}, g.factura_numero), h("span", { class: "tenue pequeno bloque" }, `${g.proveedor_nombre} · ${fecha(g.factura_fecha)}`)),
      h("td", { class: "pequeno" }, g.tipo_texto), h("td", { class: "pequeno" }, g.concepto, g.partida ? h("span", { class: "tenue pequeno bloque" }, g.partida) : null),
      h("td", { class: "num" }, euros(g.importe_cent)),
      h("td", {}, g.anulado ? h("span", { class: "pastilla gris", title: g.nota_anulacion }, "Anulado") : h("button", { type: "button", class: "enlace pequeno", onclick: () => dialogoAnularObraDoc(`Anular la factura ${g.factura_numero}`, "Queda apuntada como anulada, con el motivo. Si estaba mal, apunta la buena.", `/api/gastos-obra/${g.id}/anular`, () => dialogoCosteObra(obraId, alCambiar), () => dialogoCosteObra(obraId, alCambiar)) }, "Anular")))))))
    : h("p", { class: "tenue" }, "Todavía no hay facturas de subcontratas ni otros gastos. El material de los pedidos ya cuenta con su factura.");
  abreDialogo(h("article", { class: "dialogo-ancho presupuesto-obra" },
    h("div", { class: "cabecera-dialogo" }, h("div", {}, h("span", { class: "tenue pequeno" }, `${v.obra.numero} · ${v.obra.estado_texto}${v.presupuesto ? ` · presupuesto ${v.presupuesto}` : ""}`), h("h2", {}, `Coste real de ${v.obra.nombre}`))),
    v.avisos.length ? h("div", { class: "alerta peligro" }, h("strong", {}, "Desvío"), h("ul", {}, v.avisos.map((a) => h("li", {}, a.texto)))) : h("p", { class: "alerta ok" }, "Sin desvío: el coste va dentro de lo presupuestado y al paso de la obra."),
    v.incompleto.length ? h("p", { class: "tenue pequeno" }, "Falta para que el coste sea completo: ", v.incompleto.join(" · "), ".") : null,
    tabla, avance,
    h("p", { class: "tenue pequeno" }, `Lo presupuestado es lo aceptado, repartido con el descompuesto de cada partida: incluye tu margen. Avisa si el coste pasa de lo presupuestado, si una parte pasa de lo suyo o si va más de ${v.desvio_puntos} puntos por delante de lo ejecutado.`),
    h("section", { class: "seccion-dialogo" }, h("h3", {}, "Facturas de subcontratas y otros gastos"), gastos),
    v.puede_apuntar ? formularioGastoObra(obraId, v, alCambiar) : null,
    estado.yo.rol === "admin" ? h("details", { class: "nueva-formula" }, h("summary", {}, "Coste por hora y margen del aviso"), bloqueCosteHora(() => dialogoCosteObra(obraId, alCambiar))) : null,
    h("div", { class: "acciones" }, h("button", { type: "button", class: "secundario", onclick: () => dialogoFichaObra(obraId, alCambiar) }, "Volver a la obra"))));
}

function formularioGastoObra(obraId, v, alCambiar) {
  const quien = h("input", { name: "proveedor_nombre", maxlength: 120, placeholder: "Fontanería Ejemplo SL" });
  const prov = h("select", { name: "proveedor" }, h("option", { value: "" }, "Otro (escríbelo)"), v.proveedores.map((x) => h("option", { value: x.id }, x.nombre)));
  prov.addEventListener("change", () => { quien.disabled = Boolean(prov.value); });
  // R7: la factura de una subcontrata apuntada en la obra va a ella (se paga a ella; el tipo es «Subcontrata»).
  const sub = h("select", { name: "subcontrata" }, h("option", { value: "" }, "Ninguna"), (v.subcontratas || []).map((x) => h("option", { value: x.id }, `${x.nombre} · ${x.objeto}`)));
  sub.addEventListener("change", () => { prov.disabled = quien.disabled = Boolean(sub.value); if (!sub.value) quien.disabled = Boolean(prov.value); });
  const form = h("form", { class: "seccion-dialogo" }, h("h3", {}, "Apuntar una factura"),
    h("div", { class: "fila" },
      h("label", {}, "Tipo", h("select", { name: "tipo" }, Object.entries(v.tipos_gasto).map(([k, t]) => h("option", { value: k }, t)))),
      h("label", {}, "Proveedor", prov), h("label", {}, "A quién", quien)),
    h("div", { class: "fila" },
      h("label", {}, "Número", h("input", { name: "numero", maxlength: 60, required: true })),
      h("label", {}, "Fecha", h("input", { name: "fecha", type: "date", max: hoyISO(), value: hoyISO(), required: true })),
      h("label", {}, "Importe sin IVA", h("input", { name: "importe", inputmode: "decimal", placeholder: "0,00", required: true }))),
    h("div", { class: "fila" },
      h("label", {}, "Concepto", h("input", { name: "concepto", maxlength: 200, required: true, placeholder: "Instalación de fontanería del baño" })),
      h("label", {}, "Partida", h("select", { name: "linea" }, h("option", { value: "" }, "—"), v.partidas.map((x) => h("option", { value: x.id }, `${x.numero} ${x.descripcion}`))))),
    v.subcontratas && v.subcontratas.length ? h("div", { class: "fila" }, h("label", {}, "De la subcontrata (R7)", sub)) : null,
    h("div", { class: "acciones" }, h("button", { type: "submit" }, "Apuntar")));
  form.addEventListener("submit", intenta(async (ev) => {
    ev.preventDefault();
    const cent = aCent(valor(form, "importe"));
    if (!Number.isInteger(cent) || cent <= 0) throw new Error("Escribe el importe sin IVA (por ejemplo, 950,00).");
    const subId = sub.value ? Number(sub.value) : null;
    await api("POST", `/api/obras/${obraId}/gastos`, { tipo: subId ? "subcontrata" : valor(form, "tipo"), concepto: valor(form, "concepto"), factura_numero: valor(form, "numero"), factura_fecha: valor(form, "fecha"), importe_cent: cent,
      proveedor_id: !subId && prov.value ? Number(prov.value) : null, proveedor_nombre: subId || prov.value ? null : quien.value.trim() || null, linea_id: valor(form, "linea") ? Number(valor(form, "linea")) : null, subcontrata_id: subId });
    avisa("Factura apuntada en el coste de la obra.");
    dialogoCosteObra(obraId, alCambiar);
  }));
  return form;
}

// ---------- Reformas (R7, RE14): subcontratas por obra ----------
// Quién hace qué partida, su presupuesto aceptado, sus facturas (las de «Coste real») y su peso en el coste real. Con
// los avisos de la Ley 32/2006 y el RD 1109/2007 (REA, nivel y Libro de Subcontratación), que no bloquean: el abogado
// confirma si aplican a una reforma pequeña (pregunta 21 de docs/21). El jefe de obra lo ve sin importes.
async function dialogoSubcontratasObra(obraId, alCambiar) {
  const v = await api("GET", `/api/obras/${obraId}/subcontratas`);
  const conImportes = v.aceptado_cent !== undefined;
  const vuelve = () => dialogoSubcontratasObra(obraId, alCambiar);
  const tarjeta = (s) => h("li", { class: s.anulado ? "anulada" : null },
    h("p", {}, h("strong", {}, s.nombre), s.nif ? h("span", { class: "tenue pequeno" }, ` · ${s.nif}`) : null, h("span", { class: "tenue pequeno" }, ` · ${s.forma_texto} · ${s.nivel_texto}`),
      s.anulado ? h("span", { class: "pastilla gris", title: s.nota_anulacion }, " Anulada") : null),
    h("p", {}, s.objeto, h("span", { class: "tenue pequeno bloque" }, `Dirige su trabajo: ${s.responsable} · empieza el ${fecha(s.inicio)}`)),
    s.partidas.length ? h("p", { class: "pequeno" }, "Partidas: ", s.partidas.map((x) => `${x.numero || ""} ${x.descripcion}`.trim()).join(" · ")) : h("p", { class: "tenue pequeno" }, "Sin partidas de lo aceptado."),
    s.excepcional_nota ? h("p", { class: "pequeno" }, `Aprobación de la dirección facultativa del ${fecha(s.excepcional_fecha)}: ${s.excepcional_nota}`) : null,
    h("p", { class: "pequeno" }, s.forma === "empresa" ? (s.rea_numero ? `REA ${s.rea_numero} · certificación pedida el ${fecha(s.rea_solicitada)}` : "REA: sin certificación apuntada") : "Autónomo sin trabajadores: sin REA (Ley 32/2006, art. 3.g)",
      " · ", s.libro_el ? `${v.posicion.contratista ? "Anotada en el Libro" : "Comunicada al contratista"} el ${fecha(s.libro_el)}` : (v.posicion.contratista ? "Sin anotar en el Libro" : "Sin comunicar al contratista")),
    conImportes ? h("p", {}, `Presupuesto ${s.presupuesto_numero} del ${fecha(s.presupuesto_fecha)}, aceptado el ${fecha(s.aceptado_el)}: `, h("strong", {}, euros(s.importe_cent)),
      ` · facturado ${euros(s.facturado_cent)} · falta ${euros(s.pendiente_cent)}`, s.margen_cent != null ? ` · cobras ${euros(s.venta_cent)} por sus partidas (margen ${euros(s.margen_cent)})` : "",
      ` · ${porcentaje(s.peso_bp)} del coste real`) : null,
    s.avisos.length ? h("ul", { class: "alerta" }, s.avisos.map((a) => h("li", {}, a.texto))) : null,
    s.anulado ? null : h("div", { class: "acciones" },
      conImportes && s.forma === "empresa" && !s.rea_numero ? h("button", { type: "button", class: "secundario", onclick: () => dialogoReaSubcontrata(s, vuelve) }, "Apuntar el REA") : null,
      !s.libro_el ? h("button", { type: "button", class: "secundario", onclick: () => dialogoLibroSubcontrata(s, v.posicion.contratista, vuelve) }, v.posicion.contratista ? "Anotada en el Libro" : "Comunicada al contratista") : null,
      conImportes ? h("button", { type: "button", class: "enlace pequeno", onclick: () => dialogoAnularObraDoc(`Anular la subcontrata ${s.nombre}`, "Queda apuntada como anulada, con el motivo. Si tiene facturas, anúlalas antes en «Coste real».", `/api/subcontratas-obra/${s.id}/anular`, vuelve, vuelve) }, "Anular") : null));
  const resumen = conImportes ? h("div", { class: "tabla-desliza" }, h("table", { class: "tabla-tickets" }, h("tbody", {},
    h("tr", {}, h("td", {}, "Aceptado a subcontratas"), h("td", { class: "num" }, euros(v.aceptado_cent)), h("td", { class: "tenue pequeno" }, v.presupuestado_subcontrata_cent != null ? `presupuestado como subcontrata: ${euros(v.presupuestado_subcontrata_cent)}` : "")),
    h("tr", {}, h("td", {}, "Facturado por ellas"), h("td", { class: "num" }, euros(v.facturado_cent)), h("td", { class: "tenue pequeno" }, `${porcentaje(v.peso_bp)} del coste real (${euros(v.real_cent)})`)),
    v.sin_asignar_cent ? h("tr", {}, h("td", {}, "Facturas de subcontrata sin asignar"), h("td", { class: "num" }, euros(v.sin_asignar_cent)), h("td", { class: "tenue pequeno" }, "apuntadas en «Coste real» sin subcontrata")) : null,
    h("tr", { class: "fila-total" }, h("td", {}, h("strong", {}, "Coste comprometido")), h("td", { class: "num" }, h("strong", {}, euros(v.comprometido_cent))), h("td", { class: "tenue pequeno" }, `lo real más lo que falta por facturar (${euros(v.pendiente_cent)}) · presupuestado ${euros(v.presupuestado_cent)}`)))))
    : null;
  abreDialogo(h("article", { class: "dialogo-ancho presupuesto-obra" },
    h("div", { class: "cabecera-dialogo" }, h("div", {}, h("span", { class: "tenue pequeno" }, v.obra.numero), h("h2", {}, `Subcontratas de ${v.obra.nombre}`))),
    h("p", { class: "tenue pequeno" }, v.posicion.texto),
    conImportes && v.avisos.length ? h("div", { class: "alerta peligro" }, h("ul", {}, v.avisos.map((a) => h("li", {}, a)))) : null,
    resumen,
    v.subcontratas.length ? h("ul", { class: "lista-visitas" }, v.subcontratas.map(tarjeta)) : h("p", { class: "tenue" }, "Esta obra no tiene subcontratas apuntadas."),
    v.notas.map((n) => h("p", { class: "tenue pequeno" }, n)),
    conImportes && v.puede_apuntar ? formularioSubcontrata(obraId, v, vuelve) : null,
    h("p", { class: "tenue pequeno" }, "Ley 32/2006 (subcontratación en la construcción) y RD 1109/2007, leídos en el BOE. El Libro de Subcontratación es el habilitado por la autoridad laboral: aquí solo se apunta cuándo se anotó. Los avisos no bloquean; si aplican a una reforma pequeña lo confirma el abogado. Borrador sin revisión legal."),
    h("div", { class: "acciones" }, h("button", { type: "button", class: "secundario", onclick: () => dialogoFichaObra(obraId, alCambiar) }, "Volver a la obra"))));
}

function formularioSubcontrata(obraId, v, alHecho) {
  const quien = h("input", { name: "nombre", maxlength: 120, placeholder: "Electricidad Ejemplo SL" });
  const prov = h("select", { name: "proveedor" }, h("option", { value: "" }, "Otra (escríbela)"), v.proveedores.map((x) => h("option", { value: x.id }, x.nombre)));
  prov.addEventListener("change", () => { quien.disabled = Boolean(prov.value); });
  const nivel = v.posicion.nivel ? null : h("select", { name: "nivel" }, [2, 3, 4].map((n) => h("option", { value: n }, v.niveles[n])));
  const exc = h("div", { class: "fila", hidden: true },
    h("label", {}, "Causa y aprobación de la dirección facultativa (art. 5.3)", h("input", { name: "exc_nota", maxlength: 300 })),
    h("label", {}, "Aprobada el", h("input", { name: "exc_fecha", type: "date" })));
  if (nivel) nivel.addEventListener("change", () => { exc.hidden = nivel.value !== "4"; });
  const partidas = h("fieldset", {}, h("legend", {}, "Qué partidas hace"), v.partidas.map((x) => h("label", { class: "casilla" }, h("input", { type: "checkbox", value: x.id }), ` ${x.numero} ${x.descripcion}`)));
  const form = h("form", { class: "seccion-dialogo" }, h("h3", {}, "Apuntar una subcontrata"),
    h("div", { class: "fila" }, h("label", {}, "Proveedor", prov), h("label", {}, "A quién", quien), h("label", {}, "NIF", h("input", { name: "nif", maxlength: 20 }))),
    h("div", { class: "fila" },
      h("label", {}, "Es", h("select", { name: "forma" }, Object.entries(v.formas).map(([k, t]) => h("option", { value: k }, t)))),
      nivel ? h("label", {}, "Nivel", nivel) : h("p", { class: "tenue pequeno" }, v.niveles[v.posicion.nivel]),
      h("label", {}, "Quién dirige su trabajo en la obra", h("input", { name: "responsable", maxlength: 120, required: true }))),
    exc,
    h("label", {}, "Qué hace", h("input", { name: "objeto", maxlength: 200, required: true, placeholder: "Instalación eléctrica de la cocina" })),
    partidas,
    h("div", { class: "fila" },
      h("label", {}, "Su presupuesto n.º", h("input", { name: "numero", maxlength: 60, required: true })),
      h("label", {}, "Del", h("input", { name: "pfecha", type: "date", max: hoyISO(), required: true })),
      h("label", {}, "Aceptado el", h("input", { name: "aceptado", type: "date", max: hoyISO(), value: hoyISO(), required: true }))),
    h("div", { class: "fila" },
      h("label", {}, "Importe aceptado sin IVA", h("input", { name: "importe", inputmode: "decimal", placeholder: "0,00", required: true })),
      h("label", {}, "Empieza el", h("input", { name: "inicio", type: "date", required: true }))),
    h("div", { class: "acciones" }, h("button", { type: "submit" }, "Apuntar")));
  form.addEventListener("submit", intenta(async (ev) => {
    ev.preventDefault();
    const cent = aCent(valor(form, "importe"));
    if (!Number.isInteger(cent) || cent <= 0) throw new Error("Escribe el importe aceptado sin IVA (por ejemplo, 1.800,00).");
    await api("POST", `/api/obras/${obraId}/subcontratas`, { forma: valor(form, "forma"), proveedor_id: prov.value ? Number(prov.value) : null, nombre: prov.value ? null : quien.value.trim() || null,
      nif: valor(form, "nif") || null, objeto: valor(form, "objeto"), responsable: valor(form, "responsable"), nivel: nivel ? Number(nivel.value) : null,
      excepcional_nota: nivel && nivel.value === "4" ? valor(form, "exc_nota") || null : null, excepcional_fecha: nivel && nivel.value === "4" ? valor(form, "exc_fecha") || null : null,
      presupuesto_numero: valor(form, "numero"), presupuesto_fecha: valor(form, "pfecha"), aceptado_el: valor(form, "aceptado"), importe_cent: cent, inicio: valor(form, "inicio"),
      lineas: [...partidas.querySelectorAll("input:checked")].map((i) => Number(i.value)) });
    avisa("Subcontrata apuntada.");
    alHecho();
  }));
  return form;
}

function dialogoReaSubcontrata(s, alHecho) {
  const form = h("form", {}, h("h2", {}, `REA de ${s.nombre}`),
    h("p", { class: "tenue" }, "La certificación de su inscripción en el Registro de Empresas Acreditadas. Pedida dentro del mes anterior al inicio, te libra de la responsabilidad solidaria en esta obra (RD 1109/2007, art. 6.3 y 6.4). No cambia una vez apuntada."),
    h("div", { class: "fila" }, h("label", {}, "N.º de inscripción", h("input", { name: "rea", maxlength: 40, required: true })), h("label", {}, "Pedida el", h("input", { name: "dia", type: "date", max: hoyISO(), required: true }))),
    h("div", { class: "acciones" }, h("button", { type: "button", class: "secundario", onclick: alHecho }, "Volver"), h("button", { type: "submit" }, "Apuntar")));
  form.addEventListener("submit", intenta(async (ev) => { ev.preventDefault(); await api("POST", `/api/subcontratas-obra/${s.id}/rea`, { rea_numero: valor(form, "rea"), solicitada: valor(form, "dia") }); avisa("REA apuntado."); alHecho(); }));
  abreDialogo(form);
}

function dialogoLibroSubcontrata(s, contratista, alHecho) {
  const form = h("form", {}, h("h2", {}, contratista ? `${s.nombre} en el Libro de Subcontratación` : `${s.nombre}: comunicada al contratista`),
    h("p", { class: "tenue" }, contratista ? "El día en que la anotaste en el Libro habilitado, que está en la obra. Se anota antes de que empiece (RD 1109/2007, art. 15.2)." : "El día en que se lo comunicaste al contratista, a través de tu comitente, para su Libro (Ley 32/2006, art. 7.1)."),
    h("label", {}, "El día", h("input", { name: "dia", type: "date", max: hoyISO(), value: hoyISO(), required: true })),
    h("div", { class: "acciones" }, h("button", { type: "button", class: "secundario", onclick: alHecho }, "Volver"), h("button", { type: "submit" }, "Apuntar")));
  form.addEventListener("submit", intenta(async (ev) => { ev.preventDefault(); await api("POST", `/api/subcontratas-obra/${s.id}/libro`, { fecha: valor(form, "dia") }); avisa("Apuntado."); alHecho(); }));
  abreDialogo(form);
}

function bloqueCosteHora(alHecho) {
  const caja = h("div", {}, h("p", { class: "cargando" }, "Cargando…"));
  api("GET", "/api/reformas/coste-hora").then((v) => {
    const lista = v.costes.length ? h("ul", { class: "lista-visitas" }, v.costes.map((x) => h("li", {}, h("strong", {}, `${euros(x.coste_hora_cent)} la hora`), ` · ${x.persona || "general (todo el equipo y los operarios)"} · desde el ${fecha(x.desde)}`)))
      : h("p", { class: "alerta" }, "Sin coste por hora, las horas de los partes no cuentan en el coste.");
    const form = h("form", {}, h("p", { class: "tenue pequeno" }, "Lo que te cuesta una hora (sueldo y Seguridad Social; tu gestoría te lo da). Si cambia, apúntalo desde el día que cambia: lo ya hecho no cambia."),
      h("div", { class: "fila" },
        h("label", {}, "Para", h("select", { name: "persona" }, h("option", { value: "" }, "General"), v.equipo.map((p) => h("option", { value: p.id }, p.nombre)))),
        h("label", {}, "Coste por hora", h("input", { name: "coste", inputmode: "decimal", placeholder: "24,00", required: true })),
        h("label", {}, "Desde", h("input", { name: "desde", type: "date", value: hoyISO(), required: true }))),
      h("div", { class: "acciones" }, h("button", { type: "submit" }, "Apuntar")));
    form.addEventListener("submit", intenta(async (ev) => {
      ev.preventDefault();
      const cent = aCent(valor(form, "coste"));
      if (!Number.isInteger(cent) || cent <= 0) throw new Error("Escribe el coste por hora (por ejemplo, 24,00).");
      await api("POST", "/api/reformas/coste-hora", { coste_hora_cent: cent, desde: valor(form, "desde"), persona_id: valor(form, "persona") ? Number(valor(form, "persona")) : null });
      avisa("Coste por hora apuntado."); alHecho();
    }));
    const puntos = h("input", { type: "number", min: 1, max: 100, value: v.desvio_puntos, size: 4 });
    const margen = h("p", {}, "Avisar si el coste va más de ", puntos, " puntos por delante de lo ejecutado ",
      h("button", { type: "button", class: "secundario", onclick: intenta(async () => { await api("PATCH", "/api/reformas/desvio", { puntos: Number(puntos.value) }); avisa("Margen del aviso guardado."); alHecho(); }) }, "Guardar"));
    caja.replaceChildren(lista, form, margen);
  }).catch((e) => caja.replaceChildren(h("p", { class: "alerta" }, e.message)));
  return caja;
}

// ---------- alojamientos (A1, AL7 y AL8): reservas por unidad, unidades y datos del alojamiento ----------
// Calendario por unidad (14 días) con las reservas confirmadas; la salida no cuenta como noche (RFC 5545, §3.6.1),
// así que el día que sale una puede llegar otra. Recepción y el dueño apuntan, cambian (con su motivo) y anulan
// reservas; las unidades y los datos del alojamiento (RD 933/2021, art. 5.4 y anexo I) los cambia el dueño. Limpieza
// no entra aquí: ni huéspedes ni importes (sus limpiezas, en su pantalla, A5).
function esLimpieza() { return !!estado.cat && tieneModulo("reservas") && !esGestion(); }
function claseOrigen(o) { return { directa: "conf", airbnb: "mal", booking: "en", vrbo: "ok", otra: "gris" }[o] || ""; }
function textoEstancia(r) { return `del ${fecha(r.llegada)} al ${fecha(r.salida)} · ${plural(r.noches, "noche", "noches")}`; }
const DIAS_SEMANA_RESERVAS = ["do", "lu", "ma", "mi", "ju", "vi", "sá"];  // getDay(): domingo primero

async function pintaReservas() {
  estado.subReservas ||= "calendario";
  const opciones = [["calendario", "Reservas"], ["calendarios", "Calendarios de plataformas"], ["unidades", "Unidades"], ["alojamiento", "Datos del alojamiento"]];
  if (esDireccion()) opciones.push(["conservacion", "Conservación de partes"]);  // A6 (AL12): solo el dueño
  const barra = h("div", { class: "pestanas", role: "tablist", "aria-label": "Reservas, unidades o datos del alojamiento" }, opciones.map(([clave, texto]) =>
    h("button", { type: "button", role: "tab", class: estado.subReservas === clave ? "activa" : "", "aria-selected": String(estado.subReservas === clave), onclick: () => { estado.subReservas = clave; pintaReservas().catch((e) => avisa(e.message, true)); } }, texto)));
  if (estado.subReservas === "unidades") return pintaUnidades(barra);
  if (estado.subReservas === "alojamiento") return pintaDatosAlojamiento(barra);
  if (estado.subReservas === "calendarios") return pintaCalendariosAloj(barra);  // A5 (AL3 y AL14)
  if (estado.subReservas === "conservacion" && esDireccion()) return pintaConservacionPartes(barra);  // A6 (AL12)
  return pintaCalendarioReservas(barra);
}

async function pintaCalendarioReservas(barra) {
  estado.desdeReservas ||= sumarDias(hoyISO(), -1);
  const dias = 14;
  const r = await api("GET", `/api/reservas?desde=${estado.desdeReservas}&dias=${dias}`);
  estado.unidadesAloj = r.unidades; estado.origenesAloj = r.origenes;
  const recarga = () => { if (estado.vista === "reservas") pintaReservas().catch((e) => avisa(e.message, true)); };
  const mueve = (n) => () => { estado.desdeReservas = n === 0 ? sumarDias(hoyISO(), -1) : sumarDias(estado.desdeReservas, n); recarga(); };
  const lista = Array.from({ length: dias }, (_, i) => sumarDias(r.desde, i));
  const hoy = hoyISO();
  const cabeza = h("tr", {}, h("th", { scope: "col" }, "Unidad"), lista.map((d) => {
    const x = new Date(d + "T12:00");
    return h("th", { scope: "col", class: `dia-reserva${d === hoy ? " es-hoy" : ""}${[0, 6].includes(x.getDay()) ? " finde" : ""}` }, h("span", { class: "pequeno tenue bloque" }, DIAS_SEMANA_RESERVAS[x.getDay()]), String(x.getDate()));
  }));
  const filas = r.unidades.map((u) => {
    const suyas = r.reservas.filter((x) => x.unidad_id === u.id);
    const celdas = [];
    for (let i = 0; i < dias;) {
      const d = lista[i];
      const res = suyas.find((x) => x.llegada <= d && d < x.salida);
      if (res) {
        const fin = res.salida < r.hasta ? res.salida : r.hasta;
        const largo = lista.filter((x) => x >= d && x < fin).length;
        const abre = () => dialogoFichaReserva(res.id, recarga);
        celdas.push(h("td", { colspan: largo, class: "celda-reserva" }, h("button", { type: "button", class: `reserva-barra ${claseOrigen(res.origen)}`, title: `${res.numero} · ${res.titular} · ${textoEstancia(res)} · ${res.origen_texto}`, onclick: abre },
          h("strong", {}, res.titular), h("span", { class: "pequeno" }, ` · ${res.viajeros} p. · ${res.origen_texto}`))));
        i += largo;
      } else {
        celdas.push(h("td", { class: `celda-libre${d === hoy ? " es-hoy" : ""}` }, h("button", { type: "button", class: "libre", "aria-label": `Reservar ${u.nombre} desde el ${fecha(d)}`, title: "Nueva reserva desde esta noche", onclick: () => dialogoReserva(null, null, { unidad_id: u.id, llegada: d, salida: sumarDias(d, 1) }, (x) => { recarga(); dialogoFichaReserva(x.id, recarga); }) }, "+")));
        i += 1;
      }
    }
    return h("tr", {}, h("th", { scope: "row" }, h("strong", {}, u.nombre), h("span", { class: "tenue pequeno bloque" }, `${u.tipo_texto} · ${plural(u.plazas, "plaza", "plazas")}`)), celdas);
  });
  const ocupacion = r.noches_posibles ? Math.round((100 * r.noches_ocupadas) / r.noches_posibles) : 0;
  const nueva = () => dialogoReserva(null, null, {}, (x) => { recarga(); dialogoFichaReserva(x.id, recarga); });
  const cuerpo = r.unidades.length
    ? h("div", { class: "tarjeta" }, h("div", { class: "tabla-desliza" }, h("table", { class: "calendario-reservas" }, h("thead", {}, cabeza), h("tbody", {}, filas))),
      h("p", { class: "tenue pequeno" }, `${r.noches_ocupadas} de ${r.noches_posibles} noches ocupadas (${ocupacion} %) del ${fecha(r.desde)} al ${fecha(sumarDias(r.hasta, -1))}. La salida no cuenta como noche: el día que sale una reserva puede llegar otra.`))
    : h("div", { class: "tarjeta vacio-grande" }, h("strong", {}, "Todavía no hay unidades"),
      h("span", {}, esDireccion() ? "Da de alta cada apartamento, habitación o casa en «Unidades» con sus plazas y su dirección." : "El dueño da de alta las unidades en «Unidades»."));
  pinta(h("div", { class: "cabecera-vista" }, h("div", {}, h("h1", {}, "Reservas"), h("p", { class: "tenue" }, "Cada unidad con sus reservas confirmadas. Toca una reserva para verla o un hueco para apuntar una.")),
    r.unidades.length ? h("button", { type: "button", onclick: nueva }, "Nueva reserva") : null),
  barra,
  bloqueAvisosAlojamiento(recarga),  // A5: lo que vence (art. 6.3), partes incompletos (AL2) y solapes (AL14)
  h("div", { class: "filtros-obras" }, h("div", { class: "chips", role: "group", "aria-label": "Mover el calendario" },
    h("button", { type: "button", class: "chip", onclick: mueve(-7) }, "‹ Semana anterior"), h("button", { type: "button", class: "chip", onclick: mueve(0) }, "Hoy"), h("button", { type: "button", class: "chip", onclick: mueve(7) }, "Semana siguiente ›")),
  r.profesional === null ? h("span", { class: "pastilla en" }, "Falta decir si el alojamiento es profesional (Datos del alojamiento)") : null),
  cuerpo);
}

function dialogoReserva(r, cliente, inicial, alGuardar) {
  const o = r || inicial || {};
  const unidades = estado.unidadesAloj || [];
  const anioHoy = Number(hoyISO().slice(0, 4));
  const unidad = h("select", { name: "unidad_id", required: true }, unidades.map((u) => h("option", { value: String(u.id), selected: u.id === o.unidad_id }, `${u.nombre} (${plural(u.plazas, "plaza", "plazas")})`)));
  const origen = h("select", { name: "origen" }, Object.entries(estado.origenesAloj || {}).map(([k, t]) => h("option", { value: k, selected: k === (o.origen || "directa") }, t)));
  const ref = h("label", { hidden: (o.origen || "directa") === "directa" }, "Número de reserva de la plataforma", h("input", { name: "referencia_origen", maxlength: 40, value: o.referencia_origen || "" }));
  origen.addEventListener("change", () => { ref.hidden = origen.value === "directa"; });
  const form = h("form", { class: "form-animal" },
    h("div", { class: "cabecera-dialogo" }, h("div", {}, h("span", { class: "tenue pequeno" }, r ? `${o.numero} · ${o.titular}` : cliente ? `Reserva de ${nombreDeCliente(cliente)}` : "Reserva nueva"), h("h2", {}, r ? "Cambiar la reserva" : "Nueva reserva"))),
    !r && !cliente ? selectorCliente(null) : null,
    h("label", {}, "Unidad", unidad),
    h("div", { class: "campo" }, h("span", { class: "etiqueta-campo" }, "Llegada"), campoFecha("llegada", o.llegada || hoyISO(), { etiqueta: "Llegada", desde: anioHoy - 1, hasta: `${anioHoy + 2}-12-31` })),
    h("div", { class: "campo" }, h("span", { class: "etiqueta-campo" }, "Salida"), campoFecha("salida", o.salida || sumarDias(hoyISO(), 1), { etiqueta: "Salida", desde: anioHoy - 1, hasta: `${anioHoy + 2}-12-31` })),
    h("div", { class: "fila" },
      h("label", {}, "Hora de llegada", h("input", { type: "time", name: "hora_llegada", value: o.hora_llegada || "" })),
      h("label", {}, "Hora de salida", h("input", { type: "time", name: "hora_salida", value: o.hora_salida || "" }))),
    h("p", { class: "tenue pequeno" }, "La noche de la salida no cuenta: una reserva del 3 al 6 son tres noches y deja libre la del 6. Sin hora, la de la unidad."),
    h("div", { class: "fila" },
      h("label", {}, "Viajeros", h("input", { type: "number", name: "viajeros", min: 1, max: 50, required: true, value: String(o.viajeros || 2) })),
      h("label", {}, "Precio de la estancia (€)", h("input", { name: "precio", inputmode: "decimal", required: true, value: o.precio_cent !== undefined ? (o.precio_cent / 100).toLocaleString("es-ES", { minimumFractionDigits: 2 }) : "" }))),
    h("div", { class: "fila" }, h("label", {}, "Origen", origen), ref),
    h("div", { class: "campo" }, h("span", { class: "etiqueta-campo" }, "Fecha en que se hizo la reserva"), campoFecha("fecha_contrato", o.fecha_contrato || hoyISO(), { etiqueta: "Fecha de la reserva", desde: anioHoy - 2, hasta: hoyISO() })),
    h("p", { class: "tenue pequeno" }, "Es la fecha del contrato (anexo I A.4.a del RD 933/2021). El plazo de 24 horas para comunicar la reserva cuenta desde ese día (art. 6.3 a), aunque se apunte aquí después."),
    h("label", {}, "Notas", h("textarea", { name: "notas", rows: 2, maxlength: 1000 }, o.notas || "")),
    r ? h("label", {}, "Motivo del cambio (queda en la historia)", h("input", { name: "motivo", maxlength: 300, placeholder: "Por ejemplo: el cliente adelanta la llegada" })) : null,
    h("div", { class: "acciones" }, h("button", { type: "button", class: "secundario", onclick: cierraDialogo }, "Cancelar"), h("button", { type: "submit" }, r ? "Guardar el cambio" : "Apuntar la reserva")));
  form.addEventListener("submit", intenta(async (ev) => {
    ev.preventDefault();
    const precio = aCent(valor(form, "precio"));
    if (Number.isNaN(precio)) throw new Error("Escribe el precio de la estancia en euros, por ejemplo 320 o 320,50.");
    const datos = { unidad_id: Number(unidad.value), llegada: valor(form, "llegada"), salida: valor(form, "salida"), viajeros: Number(valor(form, "viajeros")),
      precio_cent: precio, origen: origen.value, referencia_origen: origen.value === "directa" ? null : valor(form, "referencia_origen") || null,
      fecha_contrato: valor(form, "fecha_contrato"), notas: valor(form, "notas") || null };
    for (const k of ["hora_llegada", "hora_salida"]) if (valor(form, k)) datos[k] = valor(form, k);
    let res;
    if (r) {
      datos.motivo = valor(form, "motivo") || null;
      datos.version_vista = r.version;
      res = await api("PATCH", `/api/reservas/${r.id}`, datos);
    } else {
      const clienteId = cliente ? cliente.id : Number(valor(form, "cliente_id"));
      if (!clienteId) throw new Error("Elige el titular de la reserva (o escribe su nombre y pulsa «Cliente nuevo»).");
      res = await api("POST", `/api/clientes/${clienteId}/reservas`, datos);
    }
    cierraDialogo();
    avisa(r ? "Reserva cambiada." : `Reserva ${res.numero} apuntada.`);
    alGuardar(res);
  }));
  abreDialogo(form);
  unidad.focus();
}

const TEXTO_CAMBIO = { unidad_id: "unidad", llegada: "llegada", hora_llegada: "hora de llegada", salida: "salida", hora_salida: "hora de salida", viajeros: "viajeros", precio_cent: "precio", origen: "origen", referencia_origen: "número de la plataforma", fecha_contrato: "fecha de la reserva", notas: "notas", estado: "estado" };
function clasePlazo(e) { return { "a tiempo": "ok", "fuera de plazo": "en", pendiente: "conf", vencido: "mal", "todavía no": "gris" }[e] || ""; }

async function dialogoFichaReserva(reservaId, alCambiar) {
  if (!estado.unidadesAloj || !estado.origenesAloj) { const x = await api("GET", "/api/reservas?dias=1"); estado.unidadesAloj = x.unidades; estado.origenesAloj = x.origenes; }
  const r = await api("GET", `/api/reservas/${reservaId}`);
  const vuelve = () => { alCambiar && alCambiar(); dialogoFichaReserva(reservaId, alCambiar); };
  const anulada = r.estado === "anulada";
  const dato = (t, v) => h("div", {}, h("dt", {}, t), h("dd", {}, v));
  abreDialogo(h("div", { class: "ficha-reserva" },
    h("div", { class: "cabecera-dialogo" }, h("div", {}, h("span", { class: "tenue pequeno" }, `${r.numero} · ${r.unidad}`), h("h2", {}, r.titular)),
      anulada ? h("span", { class: "pastilla gris" }, "Anulada") : h("span", { class: `pastilla ${claseOrigen(r.origen)}` }, r.origen_texto)),
    h("dl", { class: "datos-reserva" },
      dato("Estancia", `${textoEstancia(r)}`),
      dato("Entrada y salida", `${fechaLarga(r.llegada)} a las ${r.hora_llegada} · ${fechaLarga(r.salida)} a las ${r.hora_salida}`),
      dato("Viajeros", String(r.viajeros)),
      dato("Precio de la estancia", euros(r.precio_cent)),
      dato("Origen", r.referencia_origen ? `${r.origen_texto} · ${r.referencia_origen}` : r.origen_texto),
      dato("Reserva hecha el", fecha(r.fecha_contrato)),
      r.notas ? dato("Notas", r.notas) : null),
    r.solapes && r.solapes.length ? h("section", { class: "tarjeta alerta-desvio" }, h("h3", {}, "Choca con un calendario de plataforma"), h("ul", {}, r.solapes.map((s) => h("li", {}, s.texto || s.aviso || JSON.stringify(s))))) : null,
    r.plazos && r.plazos.length ? h("section", {}, h("h3", {}, "Comunicaciones a Interior (24 horas, RD 933/2021, art. 6.3)"),
      h("ul", { class: "lista-visitas" }, r.plazos.map((p) => h("li", {}, h("strong", {}, p.texto), h("span", { class: "tenue pequeno" }, ` (${p.articulo}) · vence el ${fecha(p.vence)} `), h("span", { class: `pastilla ${clasePlazo(p.estado)}` }, p.estado),
        p.aviso ? h("span", { class: "pequeno bloque" }, p.aviso) : null))),
      h("p", { class: "tenue pequeno" }, "El parte se prepara para copiarlo a mano en SES.Hospedajes: el programa no lo envía.")) : null,
    h("div", { class: "acciones" }, h("button", { type: "button", onclick: intenta(() => dialogoParte(reservaId, alCambiar)) }, "Parte de viajeros"),
      h("button", { type: "button", class: "secundario", onclick: intenta(() => dialogoFacturaEstancia(reservaId, alCambiar)) }, "Factura de la estancia")),
    h("section", {}, h("h3", {}, "Historia"), h("ul", { class: "lista-visitas" }, r.historia.map((x) => h("li", {},
      h("strong", {}, { alta: "Alta", cambio: "Cambio", anulacion: "Anulación" }[x.tipo] || x.tipo), ` · ${fecha(x.momento)} · ${x.quien}`,
      x.cambia.length ? h("span", { class: "tenue pequeno" }, ` · cambia ${x.cambia.map((c) => TEXTO_CAMBIO[c] || c).join(", ")}`) : null,
      x.motivo ? h("span", { class: "pequeno bloque" }, `Motivo: ${x.motivo}`) : null)))),
    h("div", { class: "acciones" },
      h("button", { type: "button", class: "secundario", onclick: () => { cierraDialogo(); abreFicha(r.cliente_id); } }, "Ficha del titular"),
      anulada ? null : h("button", { type: "button", class: "secundario peligro-suave", onclick: () => dialogoAnularReserva(r, vuelve) }, "Anular"),
      anulada ? null : h("button", { type: "button", class: "secundario", onclick: () => dialogoReserva(r, null, null, vuelve) }, "Cambiar"),
      h("button", { type: "button", onclick: cierraDialogo }, "Cerrar"))));
}

// Factura de la estancia (A7, AL6 y AL16). El programa propone el IVA de cada reserva con su artículo (Ley 37/1992,
// art. 20.Uno.23.º e' y 91.Uno.2.2.º, desde el 1/12/2026 por el RDL 29/2026) y recepción factura con lo propuesto;
// lo que se dice de la unidad y elegir otro IVA es del dueño, con el motivo. VERI*FACTU, apagado como en centros.
async function dialogoFacturaEstancia(reservaId, alCambiar) {
  const d = await api("GET", `/api/reservas/${reservaId}/factura`);
  const vuelve = () => { alCambiar && alCambiar(); dialogoFacturaEstancia(reservaId, alCambiar); };
  const p = d.propuesta;
  const marca = (c) => c === true ? h("span", { class: "pastilla ok" }, "sí") : c === false ? h("span", { class: "pastilla gris" }, "no") : h("span", { class: "pastilla conf" }, "sin decir");
  const iva = p.iva_unidad;
  const unidadTexto = iva ? `${iva.amueblada ? "Amueblada" : "Sin amueblar"} · ${iva.servicios_hoteleros ? `con servicios hoteleros (${iva.servicios})` : "sin servicios hoteleros"} · ${iva.residencia_dueno ? "el dueño vive en ella" : "el dueño no vive en ella"} (lo dijo ${iva.quien} el ${fecha(iva.momento.slice(0, 10))})` : "Sin decir todavía.";
  const lista = d.facturas.length ? h("ul", { class: "lista-visitas" }, d.facturas.map((x) => h("li", {},
    h("strong", {}, x.codigo), h("span", { class: "tenue pequeno" }, ` · ${fecha(x.fecha)} · ${x.tipo} · ${x.nombre_regimen} · ${euros(x.total_cent)} · ${x.quien}`),
    x.vigente ? null : h("span", { class: "pastilla gris" }, `Rectificada por ${x.rectificada_por}`),
    x.motivo ? h("span", { class: "pequeno bloque" }, `IVA elegido por el dueño: ${x.motivo}`) : null,
    h("button", { type: "button", class: "enlace pequeno", onclick: intenta(async () => verFacturaEstancia(await api("GET", `/api/facturas-estancia/${x.factura_id}`), vuelve)) }, "Ver"),
    x.vigente ? h("button", { type: "button", class: "enlace pequeno", onclick: () => dialogoRectificarEstancia(x, vuelve) }, "Rectificar") : null)))
    : h("p", { class: "tenue" }, "Esta estancia todavía no tiene factura.");
  const puedeElegir = esDireccion();
  const regimen = h("select", { name: "regimen" }, Object.entries(d.regimenes).map(([k, t]) => h("option", { value: k, selected: k === p.regimen }, k === p.regimen ? `${t} (propuesto)` : t)));
  if (!puedeElegir) regimen.disabled = true;
  const tipo = h("select", { name: "tipo" }, h("option", { value: "simplificada", disabled: !d.puede_simplificada }, "Simplificada (hasta 400 € con IVA)"), h("option", { value: "completa", selected: !d.puede_simplificada }, "Completa (con NIF y domicilio del cliente)"));
  const dest = d.destinatario;
  const form = h("form", {},
    h("div", { class: "fila" }, h("label", {}, "IVA", regimen), h("label", {}, "Factura", tipo)),
    h("label", {}, "Motivo, si eliges otro IVA que el propuesto (queda en la factura)", h("input", { name: "motivo", maxlength: 300, disabled: !puedeElegir })),
    h("details", { open: !d.puede_simplificada && !(dest.destinatario_nif && dest.destinatario_direccion) }, h("summary", {}, "Cliente de la factura (completa, o si lo pide en la simplificada)"),
      h("label", {}, "Nombre o razón social", h("input", { name: "nombre", maxlength: 200, value: dest.destinatario_nombre || "" })),
      h("label", {}, "NIF", h("input", { name: "nif", maxlength: 20, value: dest.destinatario_nif || "" })),
      h("label", {}, "Domicilio", h("input", { name: "direccion", maxlength: 300, value: dest.destinatario_direccion || "" }))),
    h("div", { class: "acciones" }, h("button", { type: "submit" }, "Emitir la factura")));
  form.addEventListener("submit", intenta(async (ev) => {
    ev.preventDefault();
    const elegido = regimen.value;
    const x = await api("POST", `/api/reservas/${reservaId}/factura`, { regimen: elegido, tipo: tipo.value, motivo: valor(form, "motivo") || null,
      destinatario: { nombre: valor(form, "nombre") || null, nif: valor(form, "nif") || null, direccion: valor(form, "direccion") || null } });
    avisa(`Factura ${x.vigente.codigo} emitida.`);
    verFacturaEstancia(x.documento, vuelve);
  }));
  const sinPropuesta = !p.regimen && !puedeElegir;
  abreDialogo(h("div", { class: "ficha-reserva" },
    h("div", { class: "cabecera-dialogo" }, h("div", {}, h("span", { class: "tenue pequeno" }, `${p.unidad} · ${plural(p.noches, "noche", "noches")} · ${euros(d.precio_cent)} con IVA`), h("h2", {}, "Factura de la estancia"))),
    d.avisos.length ? h("section", { class: "tarjeta alerta-desvio" }, h("ul", {}, d.avisos.map((a) => h("li", {}, a)))) : null,
    h("section", {}, h("h3", {}, `Propuesta: ${p.nombre}`), h("p", {}, p.motivo),
      h("ul", { class: "lista-visitas" }, p.requisitos.map((q) => h("li", {}, marca(q.cumple), " ", q.texto, h("span", { class: "tenue pequeno" }, ` (${q.articulo})`)))),
      p.avisos.map((a) => h("p", { class: "pequeno" }, a)),
      h("p", { class: "tenue pequeno" }, `La unidad: ${unidadTexto}`),
      puedeElegir ? h("button", { type: "button", class: "secundario pequeno", onclick: () => dialogoIvaUnidad(d.unidad_id, iva, vuelve) }, "Decir el IVA de la unidad") : null,
      h("p", { class: "tenue pequeno" }, "El IVA lo propone el programa y lo confirma el dueño; las dudas (limpieza de salida, reservas seguidas, plataformas) las dice el asesor. El precio de la reserva lleva el IVA incluido.")),
    h("section", {}, h("h3", {}, "Facturas"), lista),
    d.vigente || d.estado === "anulada" ? null : sinPropuesta ? h("p", { class: "tarjeta" }, "Sin propuesta, la factura la emite el dueño eligiendo el IVA con su motivo.") : h("section", {}, h("h3", {}, "Emitir"), form),
    h("p", { class: "tenue pequeno" }, `${d.norma}. VERI*FACTU: ${d.verifactu.activo ? "encendido" : "apagado, como en el resto del programa"}.`),
    h("div", { class: "acciones" }, h("button", { type: "button", onclick: cierraDialogo }, "Cerrar"))));
}

function verFacturaEstancia(x, vuelve) {
  abreDialogo(h("h2", {}, `Factura de la estancia · ${x.nombre_regimen}`),
    h("textarea", { class: "resumen-parte", rows: 18, readonly: true, "aria-label": "Factura" }, x.documento),
    h("p", { class: "tenue pequeno" }, `Huella SHA-256: ${x.documento_sha256}`),
    h("div", { class: "acciones" }, h("button", { type: "button", class: "secundario", onclick: vuelve }, "Volver"), h("button", { type: "button", onclick: cierraDialogo }, "Cerrar")));
}

function dialogoRectificarEstancia(x, vuelve) {
  const form = h("form", {}, h("h2", {}, `Rectificar ${x.codigo}`),
    h("p", { class: "tenue" }, "Sale una rectificativa por el total en negativo, con el mismo IVA. La factura no se borra. Después puedes emitir otra."),
    h("label", {}, "Motivo", h("input", { name: "motivo", required: true, minlength: 5, maxlength: 300, placeholder: "Por ejemplo: cambia el precio de la estancia" })),
    h("div", { class: "acciones" }, h("button", { type: "button", class: "secundario", onclick: vuelve }, "Volver"), h("button", { type: "submit", class: "peligro" }, "Rectificar")));
  form.addEventListener("submit", intenta(async (ev) => {
    ev.preventDefault();
    await api("POST", `/api/facturas-estancia/${x.factura_id}/rectificar`, { motivo: valor(form, "motivo") });
    avisa(`Factura ${x.codigo} rectificada.`);
    vuelve();
  }));
  abreDialogo(form);
  form.elements.motivo.focus();
}

function dialogoIvaUnidad(unidadId, iva, vuelve) {
  const si = (n, v) => h("select", { name: n }, h("option", { value: "1", selected: v === true }, "Sí"), h("option", { value: "0", selected: v !== true }, "No"));
  const form = h("form", {}, h("h2", {}, "IVA de la unidad"),
    h("p", { class: "tenue" }, "Lo pide la Ley 37/1992, art. 20.Uno.23.º e'). Vale para las facturas siguientes; las emitidas no cambian."),
    h("label", {}, "¿Está amueblada?", si("amueblada", iva ? iva.amueblada : true)),
    h("label", {}, "¿Te obligas a dar servicios hoteleros durante la estancia (restaurante, limpieza, lavado de ropa u otros análogos)?", si("servicios_hoteleros", iva && iva.servicios_hoteleros)),
    h("label", {}, "¿Cuáles?", h("input", { name: "servicios", maxlength: 300, value: (iva && iva.servicios) || "" })),
    h("label", {}, "¿Es la vivienda donde tienes tu residencia habitual?", si("residencia_dueno", iva && iva.residencia_dueno)),
    h("div", { class: "acciones" }, h("button", { type: "button", class: "secundario", onclick: vuelve }, "Volver"), h("button", { type: "submit" }, "Guardar")));
  form.addEventListener("submit", intenta(async (ev) => {
    ev.preventDefault();
    await api("PUT", `/api/unidades/${unidadId}/iva`, { amueblada: valor(form, "amueblada") === "1", servicios_hoteleros: valor(form, "servicios_hoteleros") === "1",
      servicios: valor(form, "servicios") || null, residencia_dueno: valor(form, "residencia_dueno") === "1" });
    avisa("Guardado.");
    vuelve();
  }));
  abreDialogo(form);
}

function dialogoAnularReserva(r, alAnular) {
  const form = h("form", {}, h("h2", {}, `Anular ${r.numero}`),
    h("p", { class: "tenue" }, `${r.titular} · ${r.unidad} · ${textoEstancia(r)}. La reserva no se borra: queda anulada con su motivo y deja libre la unidad. Si ya se comunicó a Interior, la anulación también se comunica en 24 horas (art. 6.3 a).`),
    h("label", {}, "Motivo", h("input", { name: "motivo", required: true, maxlength: 300, placeholder: "Por ejemplo: el cliente cancela" })),
    r.llegada_apuntada ? h("p", { class: "tarjeta alerta-desvio" }, "Ya han llegado: la estancia no se anula, porque su llegada hay que comunicarla (art. 6.3 b). Si se van antes, cambia el día de salida.") : null,
    r.llegada_apuntada && esDireccion() ? h("label", { class: "casilla" }, h("input", { type: "checkbox", name: "llegada_por_error" }), " La llegada se apuntó por error: no han estado") : null,
    h("div", { class: "acciones" }, h("button", { type: "button", class: "secundario", onclick: () => dialogoFichaReserva(r.id, null) }, "Volver"), h("button", { type: "submit", class: "peligro" }, "Anular la reserva")));
  form.addEventListener("submit", intenta(async (ev) => {
    ev.preventDefault();
    await api("POST", `/api/reservas/${r.id}/anular`, { motivo: valor(form, "motivo"), llegada_por_error: Boolean(form.elements.llegada_por_error && form.elements.llegada_por_error.checked) });
    avisa(`Reserva ${r.numero} anulada.`);
    alAnular();
  }));
  abreDialogo(form);
  form.elements.motivo.focus();
}

function bloqueReservasCliente(c) {
  const lista = h("div", {}, h("p", { class: "cargando" }, "Cargando…"));
  const carga = intenta(async () => {
    const r = await api("GET", `/api/clientes/${c.id}/reservas`);
    if (!estado.unidadesAloj) { const x = await api("GET", "/api/reservas?dias=1"); estado.unidadesAloj = x.unidades; estado.origenesAloj = x.origenes; }
    lista.replaceChildren(r.reservas.length ? h("ul", { class: "lista-visitas" }, r.reservas.map((x) => h("li", {},
      h("button", { type: "button", class: "enlace", onclick: () => dialogoFichaReserva(x.id, carga) }, h("strong", {}, `${x.numero} · ${x.unidad}`)),
      h("span", { class: "tenue pequeno" }, ` ${textoEstancia(x)} · ${x.viajeros} p. `),
      x.estado === "anulada" ? h("span", { class: "pastilla gris" }, "Anulada") : h("span", { class: `pastilla ${claseOrigen(x.origen)}` }, x.origen_texto))))
      : h("div", { class: "vacio-grande" }, h("strong", {}, "Sin reservas"), h("span", {}, "Apunta su estancia con la unidad, las fechas y los viajeros.")));
  });
  carga();
  return h("section", { class: "tarjeta" }, h("div", { class: "cabecera-bloque" }, h("h2", {}, "Reservas"),
    h("button", { type: "button", class: "pequeno", onclick: () => dialogoReserva(null, c, {}, (res) => { carga(); dialogoFichaReserva(res.id, carga); }) }, "Nueva reserva")), lista);
}

async function pintaUnidades(barra) {
  estado.bajasUnidades ||= false;
  const r = await api("GET", `/api/unidades?bajas=${estado.bajasUnidades}`);
  estado.tiposUnidad = r.tipos;
  const recarga = () => { if (estado.vista === "reservas") pintaReservas().catch((e) => avisa(e.message, true)); };
  const puede = esDireccion();
  const fila = (u) => h("tr", puede && !u.baja_fecha ? { tabindex: 0, onclick: () => dialogoUnidad(u, recarga), onkeydown: (ev) => { if (ev.key === "Enter") dialogoUnidad(u, recarga); } } : {},
    h("td", {}, h("strong", {}, u.nombre), h("span", { class: "tenue pequeno bloque" }, [u.direccion, [u.codigo_postal, u.localidad].filter(Boolean).join(" ")].filter(Boolean).join(" · ") || "Sin dirección")),
    h("td", { class: "pequeno" }, u.tipo_texto),
    h("td", { class: "num" }, String(u.plazas)),
    h("td", { class: "num" }, u.habitaciones === null ? "—" : String(u.habitaciones)),
    h("td", { class: "pequeno" }, `${u.hora_llegada} · ${u.hora_salida}`),
    h("td", {}, u.baja_fecha ? h("span", { class: "pastilla gris", title: u.baja_motivo }, `De baja desde el ${fecha(u.baja_fecha)}`)
      : u.faltan.length ? h("span", { class: "pastilla en", title: u.faltan.map((f) => `${f.texto} (${f.inciso})`).join(", ") }, `Faltan ${plural(u.faltan.length, "dato", "datos")} del anexo I`) : h("span", { class: "pastilla ok" }, "Completa")));
  const cuerpo = r.unidades.length
    ? h("div", { class: "tarjeta" }, h("div", { class: "tabla-desliza" }, h("table", { class: "tabla-tickets tabla-obras" },
      h("thead", {}, h("tr", {}, h("th", {}, "Unidad"), h("th", {}, "Tipo"), h("th", { class: "num" }, "Plazas"), h("th", { class: "num" }, "Habitaciones"), h("th", {}, "Entrada · salida"), h("th", {}, "Anexo I"))),
      h("tbody", {}, r.unidades.map(fila)))))
    : h("div", { class: "tarjeta vacio-grande" }, h("strong", {}, "Todavía no hay unidades"), h("span", {}, "Cada apartamento, habitación o casa que se alquila por separado es una unidad, con sus plazas y su dirección."),
      puede ? h("button", { type: "button", onclick: () => dialogoUnidad(null, recarga) }, "Dar de alta la primera") : null);
  pinta(h("div", { class: "cabecera-vista" }, h("div", {}, h("h1", {}, "Unidades"), h("p", { class: "tenue" }, puede ? "Toca una unidad para cambiarla. La dirección, las habitaciones y si tiene Internet los pide el anexo I del RD 933/2021 (A.4.c o B.2)." : "Las unidades las da de alta y las cambia el dueño.")),
    puede ? h("button", { type: "button", onclick: () => dialogoUnidad(null, recarga) }, "Nueva unidad") : null),
  barra, h("div", { class: "filtros-obras" }, h("label", { class: "casilla" }, h("input", { type: "checkbox", checked: estado.bajasUnidades, onchange: (ev) => { estado.bajasUnidades = ev.target.checked; recarga(); } }), " Ver también las dadas de baja")), cuerpo);
}

function dialogoUnidad(u, alGuardar) {
  const o = u || {};
  const internet = o.internet === true ? "si" : o.internet === false ? "no" : "";
  const form = h("form", { class: "form-animal" },
    h("div", { class: "cabecera-dialogo" }, h("div", {}, h("span", { class: "tenue pequeno" }, u ? o.tipo_texto : "Unidad nueva"), h("h2", {}, u ? o.nombre : "Alta de unidad"))),
    h("div", { class: "fila" },
      h("label", {}, "Nombre", h("input", { name: "nombre", required: true, maxlength: 60, value: o.nombre || "", placeholder: "Por ejemplo: Ático" })),
      h("label", {}, "Tipo", h("select", { name: "tipo" }, Object.entries(estado.tiposUnidad || {}).map(([k, t]) => h("option", { value: k, selected: k === (o.tipo || "apartamento") }, t))))),
    h("div", { class: "fila" },
      h("label", {}, "Plazas (cuántas personas caben)", h("input", { type: "number", name: "plazas", min: 1, max: 50, required: true, value: String(o.plazas || 2) })),
      h("label", {}, "Habitaciones", h("input", { type: "number", name: "habitaciones", min: 1, max: 50, value: o.habitaciones ? String(o.habitaciones) : "" })),
      h("label", {}, "Conexión a Internet", h("select", { name: "internet" }, h("option", { value: "" }, "Sin decir"), h("option", { value: "si", selected: internet === "si" }, "Sí"), h("option", { value: "no", selected: internet === "no" }, "No")))),
    h("label", {}, "Dirección completa", h("input", { name: "direccion", maxlength: 200, value: o.direccion || "" })),
    h("div", { class: "fila" },
      h("label", {}, "Código postal", h("input", { name: "codigo_postal", maxlength: 10, value: o.codigo_postal || "" })),
      h("label", {}, "Localidad", h("input", { name: "localidad", maxlength: 80, value: o.localidad || "" })),
      h("label", {}, "País", h("input", { name: "pais", maxlength: 60, value: o.pais || "España" }))),
    h("div", { class: "fila" },
      h("label", {}, "Hora de entrada", h("input", { type: "time", name: "hora_llegada", required: true, value: o.hora_llegada || "16:00" })),
      h("label", {}, "Hora de salida", h("input", { type: "time", name: "hora_salida", required: true, value: o.hora_salida || "11:00" }))),
    h("p", { class: "tenue pequeno" }, "Dirección, habitaciones e Internet son los datos del inmueble del anexo I del RD 933/2021 (A.4.c; si el alojamiento no es profesional, B.2 pide también código postal, localidad y país)."),
    h("label", {}, "Notas", h("textarea", { name: "notas", rows: 2, maxlength: 1000 }, o.notas || "")),
    h("div", { class: "acciones" },
      u ? h("button", { type: "button", class: "secundario peligro-suave", onclick: () => dialogoBajaUnidad(u, alGuardar) }, "Dar de baja") : null,
      h("button", { type: "button", class: "secundario", onclick: cierraDialogo }, "Cancelar"), h("button", { type: "submit" }, u ? "Guardar" : "Dar de alta")));
  form.addEventListener("submit", intenta(async (ev) => {
    ev.preventDefault();
    const datos = { nombre: valor(form, "nombre"), tipo: valor(form, "tipo"), plazas: Number(valor(form, "plazas")), habitaciones: valor(form, "habitaciones") ? Number(valor(form, "habitaciones")) : null,
      internet: valor(form, "internet") === "" ? null : valor(form, "internet") === "si", hora_llegada: valor(form, "hora_llegada"), hora_salida: valor(form, "hora_salida") };
    for (const k of ["direccion", "codigo_postal", "localidad", "pais", "notas"]) datos[k] = valor(form, k) || null;
    const res = u ? await api("PATCH", `/api/unidades/${u.id}`, datos) : await api("POST", "/api/unidades", datos);
    cierraDialogo();
    avisa(u ? `«${res.nombre}» guardada.` : `«${res.nombre}» dada de alta.`);
    alGuardar(res);
  }));
  abreDialogo(form);
  form.elements.nombre.focus();
}

function dialogoBajaUnidad(u, alGuardar) {
  const form = h("form", {}, h("h2", {}, `Dar de baja «${u.nombre}»`),
    h("p", { class: "tenue" }, "No se borra: deja de salir en el calendario y en las reservas nuevas, y sus reservas pasadas se quedan. No se puede con reservas por llegar: anúlalas o cámbialas de unidad antes."),
    h("label", {}, "Motivo", h("input", { name: "motivo", required: true, maxlength: 300, placeholder: "Por ejemplo: se deja de alquilar" })),
    h("div", { class: "acciones" }, h("button", { type: "button", class: "secundario", onclick: () => dialogoUnidad(u, alGuardar) }, "Volver"), h("button", { type: "submit", class: "peligro" }, "Dar de baja")));
  form.addEventListener("submit", intenta(async (ev) => {
    ev.preventDefault();
    await api("POST", `/api/unidades/${u.id}/baja`, { motivo: valor(form, "motivo") });
    cierraDialogo();
    avisa(`«${u.nombre}» dada de baja.`);
    alGuardar();
  }));
  abreDialogo(form);
  form.elements.motivo.focus();
}

// Anexo I del RD 933/2021: profesional (A.1 empresa arrendadora y A.2 establecimiento) o no (B.1 titular). Los nombres
// de los campos son los de la norma; el número de documento (B.1.e) va cifrado y solo lo ve el dueño.
const CAMPOS_ALOJAMIENTO_A = [["titular", "Nombre o razón social", "A.1.a"], ["nif", "CIF o NIF", "A.1.b"], ["municipio", "Municipio", "A.1.c"], ["provincia", "Provincia", "A.1.d"],
  ["telefono", "Teléfono", "A.1.e"], ["correo", "Correo electrónico", "A.1.f"], ["web", "Web de la empresa", "A.1.g"], ["url_anuncio", "URL del anuncio", "A.1.h"],
  ["tipo_establecimiento", "Tipo de establecimiento", "A.2.a"], ["denominacion", "Denominación", "A.2.b"], ["direccion", "Dirección completa", "A.2.c"],
  ["codigo_postal", "Código postal", "A.2.d"], ["localidad", "Localidad", "A.2.e"], ["provincia_establecimiento", "Provincia del establecimiento", "A.2.e"]];
const CAMPOS_ALOJAMIENTO_B = [["nombre", "Nombre", "B.1.a"], ["apellido1", "Primer apellido", "B.1.b"], ["apellido2", "Segundo apellido", "B.1.c"], ["documento", "Número de documento", "B.1.e"],
  ["nacionalidad", "Nacionalidad", "B.1.g"], ["telefono", "Teléfono", "B.1.i"], ["correo", "Correo electrónico", "B.1.j"]];

async function pintaDatosAlojamiento(barra) {
  const r = await api("GET", "/api/alojamiento");
  const a = r.alojamiento || {};
  const puede = esDireccion();
  const pro = a.profesional === undefined ? null : a.profesional;
  const eleccion = h("fieldset", { class: "eleccion" }, h("legend", {}, "¿Alojamiento profesional? (RD 933/2021, art. 5.4)"),
    h("label", { class: "casilla" }, h("input", { type: "radio", name: "profesional", value: "si", checked: pro === true, disabled: !puede }), " Sí: empresa o actividad profesional (anexo I A)"),
    h("label", { class: "casilla" }, h("input", { type: "radio", name: "profesional", value: "no", checked: pro === false, disabled: !puede }), " No: particular que alquila su vivienda (anexo I B; no lleva el registro del art. 5)"));
  const campo = ([k, t, inc]) => h("label", {}, `${t} `, h("span", { class: "tenue pequeno" }, `(${inc})`),
    h("input", { name: k, maxlength: 200, value: k === "documento" && !puede ? "Solo lo ve el dueño" : a[k] || "", disabled: !puede || (k === "documento" && !puede), autocomplete: "off" }));
  const grupoA = h("div", { class: "grupo-anexo" }, h("h3", {}, "Empresa y establecimiento (A.1 y A.2)"), h("div", { class: "rejilla-campos" }, CAMPOS_ALOJAMIENTO_A.map(campo)));
  const grupoB = h("div", { class: "grupo-anexo" }, h("h3", {}, "Titular del inmueble (B.1)"), h("div", { class: "rejilla-campos" }, CAMPOS_ALOJAMIENTO_B.map(campo),
    h("label", {}, "Sexo ", h("span", { class: "tenue pequeno" }, "(B.1.d)"), h("select", { name: "sexo", disabled: !puede }, h("option", { value: "" }, "Sin decir"), Object.entries(r.sexos).map(([k, t]) => h("option", { value: k, selected: a.sexo === k }, t)))),
    h("label", {}, "Tipo de documento ", h("span", { class: "tenue pequeno" }, "(B.1.f)"), h("select", { name: "tipo_documento", disabled: !puede }, h("option", { value: "" }, "Sin decir"), Object.entries(r.tipos_documento).map(([k, t]) => h("option", { value: k, selected: a.tipo_documento === k }, t)))),
    h("div", { class: "campo" }, h("span", { class: "etiqueta-campo" }, "Fecha de nacimiento (B.1.h)"), campoFecha("fecha_nacimiento", a.fecha_nacimiento || "", { etiqueta: "Fecha de nacimiento", vacia: true, desde: 1920, hasta: hoyISO() }))));
  const muestraGrupos = (v) => { grupoA.hidden = v !== true; grupoB.hidden = v !== false; };
  muestraGrupos(pro);
  const form = h("form", { class: "tarjeta form-alojamiento" }, eleccion, grupoA, grupoB,
    puede ? h("div", { class: "acciones" }, h("button", { type: "submit" }, "Guardar")) : null);
  for (const x of form.querySelectorAll('input[name="profesional"]')) x.addEventListener("change", () => muestraGrupos(x.value === "si"));
  form.addEventListener("submit", intenta(async (ev) => {
    ev.preventDefault();
    const marcado = form.querySelector('input[name="profesional"]:checked');
    if (!marcado) throw new Error("Di si el alojamiento es profesional o no: cambia qué datos pide el anexo I.");
    const esPro = marcado.value === "si";
    const datos = { profesional: esPro };
    for (const [k] of esPro ? CAMPOS_ALOJAMIENTO_A : CAMPOS_ALOJAMIENTO_B) datos[k] = valor(form, k) || null;
    if (!esPro) for (const k of ["sexo", "tipo_documento", "fecha_nacimiento"]) datos[k] = valor(form, k) || null;
    await api("PUT", "/api/alojamiento", datos);
    avisa("Datos del alojamiento guardados.");
    pintaReservas().catch((e) => avisa(e.message, true));
  }));
  const faltan = r.faltan.length ? h("section", { class: "tarjeta alerta-desvio" }, h("h2", {}, `Faltan ${plural(r.faltan.length, "dato", "datos")} que pide la norma`),
    h("ul", {}, r.faltan.map((f) => h("li", {}, `${f.texto} (${f.inciso})`))),
    h("p", { class: "tenue pequeno" }, "Se comunican a Interior antes de empezar la actividad (RD 933/2021, art. 6.1).")) : h("p", {}, h("span", { class: "pastilla ok" }, "Están todos los datos que pide el anexo I"));
  pinta(h("div", { class: "cabecera-vista" }, h("div", {}, h("h1", {}, "Datos del alojamiento"), h("p", { class: "tenue" }, puede ? "Lo que pide el anexo I del RD 933/2021 de quien alquila. Los cambia el dueño." : "Lo que pide el anexo I del RD 933/2021. Los cambia el dueño."))),
    barra, faltan, form);
}

// ---------- alojamientos (A5): parte de viajeros, calendarios de las plataformas y limpiezas ----------
// Las normas están en los módulos y se citan aquí donde se enseñan: RD 933/2021 (art. 4.2 firma de los mayores de 14,
// art. 4.3 documento visto, art. 6.3 los dos plazos de 24 horas y anexo I A.3, A.4, B.3 y B.4) y RFC 5545 (el .ics).
// **Nada se envía a SES.Hospedajes**: su formato no se ha leído; el parte es un resumen para copiar a mano y se apunta
// cuándo se comunicó. El enlace .ics de las plataformas no se lee (D-044): se importa el archivo descargado. Nunca se
// guarda el número de una tarjeta. Limpieza ve sus limpiezas con la unidad, no los viajeros ni importes.

const ORDEN_PLAZO = { vencido: 0, pendiente: 1, "fuera de plazo": 2, "todavía no": 3, "a tiempo": 4 };

// «Para hoy» encima del calendario de reservas: lo que vence en 24 horas, llegadas con el parte incompleto y solapes.
function bloqueAvisosAlojamiento(recarga) {
  const caja = h("div", {});
  api("GET", "/api/alojamiento/avisos").then((r) => {
    const items = [];
    const vencidos = r.comunicar.filter((p) => p.estado === "vencido");
    for (const p of [...vencidos, ...r.comunicar.filter((p) => p.estado !== "vencido")].slice(0, 6)) {
      items.push(h("li", {}, h("button", { type: "button", class: "enlace", onclick: () => dialogoParte(p.reserva_id, recarga) }, h("strong", {}, `${p.texto} de ${p.numero}`)),
        h("span", { class: "tenue pequeno" }, ` · ${p.articulo} · vence el ${fecha(p.vence)} `), h("span", { class: `pastilla ${clasePlazo(p.estado)}` }, p.estado)));
    }
    const resto = r.comunicar.length - Math.min(6, r.comunicar.length);
    for (const l of r.llegadas) {
      items.push(h("li", {}, h("button", { type: "button", class: "enlace", onclick: () => dialogoParte(l.reserva_id, recarga) }, h("strong", {}, `Llega ${l.numero} el ${fecha(l.llegada)}`)),
        h("span", { class: "tenue pequeno" }, ` · ${textoFaltanParte(l.faltan.length, l.faltan[0])}`)));
    }
    for (const s of r.solapes) items.push(h("li", {}, h("strong", {}, `${s.unidad}: `), s.texto));
    if (!items.length) return caja.replaceChildren();
    caja.replaceChildren(h("section", { class: `tarjeta${vencidos.length || r.solapes.length ? " alerta-desvio" : ""}` },
      h("h2", {}, "Para hoy"),
      h("ul", { class: "lista-visitas" }, items),
      resto > 0 ? h("p", { class: "tenue pequeno" }, `Y ${plural(resto, "comunicación más", "comunicaciones más")} pendiente${resto === 1 ? "" : "s"} de 24 horas (art. 6.3).`) : null,
      h("p", { class: "tenue pequeno" }, "Los partes se comunican a mano en SES.Hospedajes (el programa no los envía) y aquí se apunta cuándo. Fuera de plazo es infracción leve (art. 8.3 b); sin comunicar, grave (art. 8.2 b).")));
  }).catch((e) => avisa(e.message, true));
  return caja;
}

// Parte de viajeros de una reserva (AL1 ◐, AL2, AL9, AL10 y AL13).
async function dialogoParte(reservaId, alCambiar) {
  const p = await api("GET", `/api/reservas/${reservaId}/parte`);
  const r = p.estancia;
  const vuelve = () => { alCambiar && alCambiar(); dialogoParte(reservaId, alCambiar); };
  const nombreV = (v) => [v.nombre, v.apellido1, v.apellido2].filter(Boolean).join(" ") || `Viajero ${v.orden}`;
  const abierta = r.estado === "confirmada" && !p.bloqueado;
  // AL11 (A8): firma del parte en la tablet (RD 933/2021, art. 4.2). Solo un parte completo; si cambia algo, se vuelve a firmar.
  const firmaDe = Object.fromEntries((p.firmas || []).map((f) => [f.viajero_id, f]));
  const pastillaFirma = (f) => !f || f.estado === "no firma" ? null
    : h("span", { class: `pastilla ${f.estado === "firmado" ? "ok" : "en"}` }, f.estado === "firmado" ? `Firmado el ${fecha(f.firmado_en.slice(0, 10))}` : f.estado === "volver a firmar" ? "Cambió: volver a firmar" : "Sin firmar");
  const viajeros = p.viajeros.map((v) => h("li", { class: "viajero-parte" },
    h("div", {}, h("strong", {}, nombreV(v)), h("span", { class: "tenue pequeno" }, ` · ${v.edad === null ? "sin fecha de nacimiento" : plural(v.edad, "año", "años")}${v.firma ? " · firma el parte (art. 4.2)" : " · menor de 14: sin firma, con el adulto (art. 4.2)"}`),
      v.faltan.length ? h("span", { class: "pequeno bloque" }, `Falta: ${v.faltan.slice(0, 4).map((f) => `${f.texto} (${f.inciso})`).join(" · ")}${v.faltan.length > 4 ? ` y ${v.faltan.length - 4} más` : ""}`)
        : h("span", { class: "pastilla ok" }, "Completo"), pastillaFirma(firmaDe[v.id])),
    abierta || (firmaDe[v.id] && firmaDe[v.id].firma_id) ? h("div", { class: "acciones-fila" },
      firmaDe[v.id] && firmaDe[v.id].firma_id ? h("button", { type: "button", class: "enlace pequeno", onclick: intenta(() => dialogoVerFirmaParte(reservaId, firmaDe[v.id].firma_id, vuelve)) }, "Ver lo firmado") : null,
      abierta && v.firma && !v.faltan.length && firmaDe[v.id] && firmaDe[v.id].estado !== "firmado" ? h("button", { type: "button", class: "secundario pequeno", onclick: intenta(() => dialogoFirmarParte(reservaId, v, nombreV(v), vuelve)) }, "Firmar en la tablet") : null,
      abierta && !v.documento_visto && v.documento && v.tipo_documento ? h("button", { type: "button", class: "secundario pequeno", onclick: intenta(async () => { await api("POST", `/api/reservas/${reservaId}/viajeros/${v.id}/documento-visto`, { huella_vista: v.huella }).catch((e) => { if (e.cambiado) vuelve(); throw e; }); avisa("Documento visto apuntado."); vuelve(); }) }, "He visto el documento") : null,
      abierta ? h("button", { type: "button", class: "pequeno", onclick: () => dialogoViajero(p, v, vuelve) }, "Rellenar") : null) : null));
  const pago = p.pago;
  const plazos = [...p.plazos].sort((a, b) => ORDEN_PLAZO[a.estado] - ORDEN_PLAZO[b.estado]);
  const hoy = hoyISO();
  const puedeLlegada = abierta && !p.llegada_apuntada && r.llegada <= hoy;
  // De un toque solo el día de la llegada: después, las 24 horas cuentan desde que llegaron y hay que decir cuándo.
  const llegadaAhora = puedeLlegada && r.llegada === hoy;
  const resumen = h("textarea", { class: "resumen-parte", rows: 10, readonly: true, "aria-label": "Resumen del parte para copiar" }, p.resumen);
  abreDialogo(h("div", { class: "ficha-reserva" },
    h("div", { class: "cabecera-dialogo" }, h("div", {}, h("span", { class: "tenue pequeno" }, `${r.numero} · ${r.unidad} · ${textoEstancia(r)}`), h("h2", {}, "Parte de viajeros")),
      p.faltan.length ? h("span", { class: "pastilla en" }, `Faltan ${p.faltan.length}`) : h("span", { class: "pastilla ok" }, "Completo")),
    h("p", { class: "tenue pequeno" }, `RD 933/2021, anexo I ${p.profesional ? "A (alojamiento profesional)" : "B (no profesional)"}. Los números de documento y de soporte se guardan cifrados.`),
    p.bloqueado ? h("p", { class: "tarjeta alerta-desvio" }, `Parte bloqueado el ${fecha(p.bloqueado.slice(0, 10))}: pasó su plazo de conservación (RD 933/2021, art. 5.3) y sus datos ya no se ven (LO 3/2018, art. 32).`) : null,
    h("section", {}, h("div", { class: "cabecera-bloque" }, h("h3", {}, `Viajeros (${p.viajeros.length} de ${r.viajeros})`),
      abierta && p.viajeros.length < r.viajeros ? h("button", { type: "button", class: "pequeno", onclick: () => dialogoViajero(p, null, vuelve) }, "Añadir viajero") : null),
      p.sobran ? h("p", { class: "tarjeta alerta-desvio" }, `Hay ${p.viajeros.length} partes y la reserva dice ${plural(r.viajeros, "viajero", "viajeros")}: revisa cuántos han venido antes de comunicarlo.`) : null,
      p.viajeros.length ? h("ul", { class: "lista-visitas" }, viajeros) : h("p", { class: "tenue" }, "Todavía no hay ningún viajero. Un parte por persona, también los niños.")),
    h("section", {}, h("div", { class: "cabecera-bloque" }, h("h3", {}, `Pago (${p.profesional ? "A.4.d" : "B.4.c"})`),
      abierta ? h("button", { type: "button", class: "secundario pequeno", onclick: () => dialogoPagoEstancia(p, vuelve) }, pago ? "Cambiar" : "Apuntar el pago") : null),
      pago ? h("p", {}, `${pago.tipo_texto}${pago.medio ? ` · ${pago.medio}` : ""}${pago.titular ? ` · ${pago.titular}` : ""}${pago.fecha ? ` · ${fecha(pago.fecha)}` : ""}${pago.caducidad ? ` · caduca ${pago.caducidad}` : ""}`)
        : h("p", { class: "tenue" }, "Sin datos del pago."),
      p.aviso_efectivo ? h("p", { class: "tarjeta alerta-desvio" }, p.aviso_efectivo) : null,
      h("p", { class: "tenue pequeno" }, "El número de la tarjeta no se guarda nunca: como mucho, sus cuatro últimas cifras.")),
    h("section", {}, h("div", { class: "cabecera-bloque" }, h("h3", {}, "Comunicaciones (24 horas, art. 6.3)"),
      puedeLlegada ? h("div", { class: "acciones-fila" },
        llegadaAhora ? h("button", { type: "button", class: "pequeno", onclick: intenta(async () => { await api("POST", `/api/reservas/${reservaId}/llegada`); avisa("Llegada apuntada: empiezan las 24 horas para comunicarla (art. 6.3 b)."); vuelve(); }) }, "Han llegado") : null,
        h("button", { type: "button", class: llegadaAhora ? "secundario pequeno" : "pequeno", onclick: () => dialogoLlegadaAntes(p, vuelve) }, llegadaAhora ? "Llegaron antes" : "Apuntar cuándo llegaron")) : null),
      h("ul", { class: "lista-visitas" }, plazos.map((x) => h("li", {}, h("strong", {}, x.texto), h("span", { class: "tenue pequeno" }, ` (${x.articulo}) · vence el ${fecha(x.vence)} `), h("span", { class: `pastilla ${clasePlazo(x.estado)}` }, x.estado),
        x.comunicado ? h("span", { class: "tenue pequeno bloque" }, `Comunicado el ${fecha(x.comunicado)}${x.justificante ? ` · justificante ${x.justificante}` : ""}`) : null,
        x.aviso ? h("span", { class: "pequeno bloque" }, x.aviso) : null,
        !x.comunicado && ["pendiente", "vencido"].includes(x.estado) ? h("button", { type: "button", class: "enlace pequeno", onclick: () => dialogoComunicado(p, x, vuelve) }, "Apuntar que ya está comunicado") : null)))),
    h("section", {}, h("h3", {}, "Resumen para copiar en SES.Hospedajes"),
      h("p", { class: "tenue pequeno" }, "No es el fichero oficial: el formato del servicio web de Interior no se ha leído, así que el programa no envía nada. Cópialo en la plataforma y apunta arriba cuándo lo has comunicado."),
      resumen,
      h("div", { class: "acciones" }, h("button", { type: "button", class: "secundario", onclick: intenta(async () => { await navigator.clipboard.writeText(p.resumen); avisa("Resumen copiado."); }) }, "Copiar el resumen"),
        h("button", { type: "button", class: "secundario", title: "Apagado hasta leer el formato oficial", onclick: intenta(async () => { await api("POST", `/api/reservas/${reservaId}/enviar-parte`); }) }, "Enviar a Interior (apagado)"))),
    h("div", { class: "acciones" },
      h("button", { type: "button", class: "secundario", onclick: () => dialogoFichaReserva(reservaId, alCambiar) }, "Volver a la reserva"),
      h("button", { type: "button", onclick: cierraDialogo }, "Cerrar"))));
}

// AL11 (A8): el viajero lee su parte (con los menores de 14 que acompaña) y firma con el dedo. El texto y la firma se
// guardan cifrados con sus huellas, como los consentimientos.
async function dialogoFirmarParte(reservaId, v, nombre, alTerminar) {
  const t = await api("GET", `/api/reservas/${reservaId}/viajeros/${v.id}/texto-firma`);
  const zona = lienzoFirma();
  const form = h("form", {},
    h("h2", {}, `Firma del parte de ${nombre}`),
    h("p", { class: "tenue pequeno" }, "RD 933/2021, art. 4.2: firma toda persona de catorce años o más; los datos de los menores de catorce los da el adulto que los acompaña y van en su parte."),
    h("pre", { class: "texto-parte" }, t.texto),
    h("div", { class: "titulo-bloque" }, h("h3", {}, `Firma de ${nombre}`), h("button", { type: "button", class: "enlace", onclick: () => zona.lienzo.borrar() }, "Borrar y repetir")),
    zona,
    h("div", { class: "acciones" }, h("button", { type: "button", class: "secundario", onclick: alTerminar }, "Volver al parte"), h("button", { type: "submit" }, "Firmar")));
  form.addEventListener("submit", intenta(async (ev) => {
    ev.preventDefault();
    if (zona.lienzo.trazos < 5) throw new Error(`Falta la firma de ${nombre}.`);
    await api("POST", `/api/reservas/${reservaId}/viajeros/${v.id}/firma`, { firma_png_base64: zona.lienzo.toDataURL("image/png"), huella_vista: t.huella });
    avisa("Parte firmado.");
    alTerminar();
  }));
  abreDialogo(form);
}

async function dialogoVerFirmaParte(reservaId, firmaId, alVolver) {
  const f = await api("GET", `/api/reservas/${reservaId}/firmas/${firmaId}`);
  abreDialogo(h("div", {},
    h("h2", {}, "Parte firmado"),
    h("p", { class: "tenue pequeno" }, `Firmado el ${fecha(f.firmado_en.slice(0, 10))} a las ${f.firmado_en.slice(11, 16)} · recogido por ${f.persona}`),
    f.vigente ? null : h("p", { class: "tarjeta alerta-desvio" }, "Después cambió algo de lo que se firmó: esta firma ya no vale y hay que volver a firmar."),
    h("pre", { class: "texto-parte" }, f.documento),
    h("div", { class: "bloque-firma" }, h("img", { class: "firma", src: f.firma, alt: "Firma del viajero" })),
    h("p", { class: `pequeno ${f.integro ? "tenue" : ""}` }, f.integro ? `Comprobado: el texto y la firma no se han tocado (SHA-256 ${f.documento_sha256.slice(0, 16)}…).` : "ATENCIÓN: el texto o la firma no coinciden con su huella."),
    h("div", { class: "acciones" }, h("button", { type: "button", class: "secundario", onclick: alVolver }, "Volver al parte"))));
}

function dialogoViajero(p, v, alGuardar) {
  const o = v || { no_consta: [] };
  const otros = p.viajeros.filter((x) => !v || x.id !== v.id);
  const sel = (nombre, opciones, actual) => h("select", { name: nombre }, h("option", { value: "" }, "—"), Object.entries(opciones).map(([k, t]) => h("option", { value: k, selected: k === actual }, t)));
  const campo = (c) => {
    const etiqueta = `${c.texto} (${c.inciso})`;
    let control;
    if (c.campo === "sexo") control = sel("sexo", p.sexos, o.sexo);
    else if (c.campo === "tipo_documento") control = sel("tipo_documento", p.tipos_documento, o.tipo_documento);
    else if (c.campo === "fecha_nacimiento") control = h("input", { type: "date", name: "fecha_nacimiento", value: o.fecha_nacimiento || "", max: p.estancia.llegada });
    else control = h("input", { name: c.campo, value: o[c.campo] || "", maxlength: c.campo.startsWith("residencia_direccion") ? 300 : 120, autocomplete: "off", type: c.campo === "correo" ? "email" : "text" });
    const noConsta = p.puede_no_constar.includes(c.campo)
      ? h("label", { class: "casilla pequeno" }, h("input", { type: "checkbox", name: `nc_${c.campo}`, checked: o.no_consta.includes(c.campo) }), "No consta") : null;
    return noConsta ? h("div", { class: "campo-no-consta" }, h("label", {}, etiqueta, control), noConsta) : h("label", {}, etiqueta, control);
  };
  const menorVisible = otros.length > 0;
  // A11 (F5 de la auditoría A10): menos teclas en la llegada. Rellenar no guarda: se revisa con el documento delante.
  const pon = (datos) => { for (const [k, x] of Object.entries(datos)) if (form.elements[k] && x) form.elements[k].value = x; };
  const comunes = p.campos.map((c) => c.campo).filter((k) => k === "nacionalidad" || k.startsWith("residencia_"));
  const copiables = otros.filter((x) => comunes.some((k) => x[k]));
  const atajos = [];
  if (!v && !p.viajeros.length && p.estancia.titular) {
    const [nombre, ap1, ...ap2] = p.estancia.titular.split(" ");
    atajos.push(h("button", { type: "button", class: "secundario pequeno", onclick: () => pon({ nombre, apellido1: ap1, apellido2: ap2.join(" ") }) }, `El titular es el primer viajero: ${p.estancia.titular}`));
  }
  for (const x of copiables) atajos.push(h("button", { type: "button", class: "secundario pequeno", onclick: () => pon(Object.fromEntries(comunes.map((k) => [k, x[k]]))) }, `Misma residencia y nacionalidad que ${[x.nombre, x.apellido1].filter(Boolean).join(" ")}`));
  const form = h("form", { class: "form-animal" },
    h("div", { class: "cabecera-dialogo" }, h("div", {}, h("span", { class: "tenue pequeno" }, `${p.reserva} · anexo I ${p.profesional ? "A.3" : "B.3"}`), h("h2", {}, v ? "Parte del viajero" : "Viajero nuevo"))),
    h("p", { class: "tenue pequeno" }, "Se puede guardar a medias. Lo que el viajero no tenga (segundo apellido, teléfono, correo) márcalo «no consta». El documento se escribe tal cual y se guarda cifrado."),
    atajos.length ? h("div", { class: "acciones atajos-viajero" }, atajos) : null,
    p.campos.map(campo),
    menorVisible ? h("fieldset", {}, h("legend", {}, "Si es menor de edad"),
      h("label", {}, "Adulto que lo acompaña (art. 4.2)", h("select", { name: "acompanante_id" }, h("option", { value: "" }, "—"), otros.map((x) => h("option", { value: String(x.id), selected: x.id === o.acompanante_id }, [x.nombre, x.apellido1].filter(Boolean).join(" ") || `Viajero ${x.orden}`)))),
      h("label", {}, `Parentesco con quien lo acompaña (${p.profesional ? "A.3.o" : "B.3.n"})`, h("input", { name: "parentesco", maxlength: 40, value: o.parentesco || "", placeholder: "Hijo, sobrina, tutor…" }))) : null,
    h("div", { class: "acciones" }, h("button", { type: "button", class: "secundario", onclick: alGuardar }, "Volver al parte"), h("button", { type: "submit" }, "Guardar")));
  form.addEventListener("submit", intenta(async (ev) => {
    ev.preventDefault();
    const datos = { no_consta: [] };
    for (const c of p.campos) {
      datos[c.campo] = valor(form, c.campo) || null;
      if (form.elements[`nc_${c.campo}`] && form.elements[`nc_${c.campo}`].checked) { datos.no_consta.push(c.campo); datos[c.campo] = null; }
    }
    if (menorVisible) { datos.parentesco = valor(form, "parentesco") || null; datos.acompanante_id = valor(form, "acompanante_id") ? Number(valor(form, "acompanante_id")) : null; }
    if (v) await api("PATCH", `/api/reservas/${p.estancia.id}/viajeros/${v.id}`, { ...datos, huella_vista: v.huella });
    else await api("POST", `/api/reservas/${p.estancia.id}/viajeros`, datos);
    avisa("Parte guardado.");
    alGuardar();
  }));
  abreDialogo(form);
  form.elements[p.campos[0].campo].focus();
}

function dialogoPagoEstancia(p, alGuardar) {
  const o = p.pago || {};
  const tipo = h("select", { name: "tipo", required: true }, Object.entries(p.tipos_pago).map(([k, t]) => h("option", { value: k, selected: k === (o.tipo || "transferencia") }, t)));
  const caduca = h("label", { hidden: tipo.value !== "tarjeta" }, "Caducidad de la tarjeta (MM/AAAA)", h("input", { name: "caducidad", maxlength: 7, value: o.caducidad || "", placeholder: "08/2029", inputmode: "numeric" }));
  tipo.addEventListener("change", () => { caduca.hidden = tipo.value !== "tarjeta"; });
  const form = h("form", {},
    h("h2", {}, `Pago de ${p.reserva}`),
    h("p", { class: "tenue pequeno" }, `Anexo I ${p.profesional ? "A.4.d" : "B.4.c"} del RD 933/2021. El número de la tarjeta no se guarda (lo dirá el abogado, pregunta 20.a): escribe el tipo de tarjeta y, si acaso, sus cuatro últimas cifras.`),
    h("label", {}, "Tipo", tipo),
    h("label", {}, "Identificación del medio de pago", h("input", { name: "medio", maxlength: 80, value: o.medio || "", placeholder: "Visa terminada en 1234, banco, plataforma…", autocomplete: "off" })),
    h("label", {}, "Titular del medio de pago", h("input", { name: "titular", maxlength: 120, value: o.titular || p.estancia.titular || "" })),
    caduca,
    h("label", {}, "Fecha del pago", h("input", { type: "date", name: "fecha", value: o.fecha || "" })),
    h("div", { class: "acciones" }, h("button", { type: "button", class: "secundario", onclick: alGuardar }, "Volver al parte"), h("button", { type: "submit" }, "Guardar")));
  form.addEventListener("submit", intenta(async (ev) => {
    ev.preventDefault();
    await api("PUT", `/api/reservas/${p.estancia.id}/pago`, { tipo: tipo.value, medio: valor(form, "medio") || null, titular: valor(form, "titular") || null,
      caducidad: tipo.value === "tarjeta" ? valor(form, "caducidad") || null : null, fecha: valor(form, "fecha") || null });
    avisa("Pago guardado.");
    alGuardar();
  }));
  abreDialogo(form);
}

// Repaso del 22/12: la llegada que se apunta después (de madrugada, al día siguiente o cuando ya se han ido).
function dialogoLlegadaAntes(p, alGuardar) {
  const r = p.estancia;
  const form = h("form", {}, h("h2", {}, `¿Cuándo llegaron? ${p.reserva}`),
    h("p", { class: "tenue" }, `${textoEstancia(r)}. Las 24 horas para comunicarlo cuentan desde que llegaron, no desde ahora (RD 933/2021, art. 6.3 b). La hora no se cambia después: ponla bien.`),
    h("div", { class: "campo" }, h("span", { class: "etiqueta-campo" }, "Día"), campoFecha("dia", r.llegada, { etiqueta: "Día en que llegaron" })),
    h("label", {}, "Hora", h("input", { type: "time", name: "hora", required: true, value: r.hora_llegada })),
    h("div", { class: "acciones" }, h("button", { type: "button", class: "secundario", onclick: alGuardar }, "Volver al parte"), h("button", { type: "submit" }, "Apuntar la llegada")));
  form.addEventListener("submit", intenta(async (ev) => {
    ev.preventDefault();
    await api("POST", `/api/reservas/${r.id}/llegada`, { cuando: `${valor(form, "dia")}T${valor(form, "hora")}` });
    avisa("Llegada apuntada.");
    alGuardar();
  }));
  abreDialogo(form);
}

function dialogoComunicado(p, x, alGuardar) {
  const form = h("form", {}, h("h2", {}, `${x.texto} de ${p.reserva}: comunicado`),
    h("p", { class: "tenue" }, `Apunta que ya lo has comunicado en SES.Hospedajes (${x.articulo}). Vence el ${fecha(x.vence)}. Se guarda la hora de ahora.`),
    h("label", {}, "Justificante que da la plataforma (si lo da)", h("input", { name: "justificante", maxlength: 120, autocomplete: "off" })),
    h("div", { class: "acciones" }, h("button", { type: "button", class: "secundario", onclick: alGuardar }, "Volver al parte"), h("button", { type: "submit" }, "Apuntar")));
  form.addEventListener("submit", intenta(async (ev) => {
    ev.preventDefault();
    await api("POST", `/api/reservas/${p.estancia.id}/comunicado`, { version: x.version, justificante: valor(form, "justificante") || null });
    avisa("Comunicación apuntada.");
    alGuardar();
  }));
  abreDialogo(form);
  form.elements.justificante.focus();
}

// Conservación de partes (A6, AL12). RD 933/2021, art. 5.3: tres años desde la salida (de fecha a fecha, Código Civil,
// art. 5.1); el no profesional no conserva (art. 5.4; pregunta 20.b). Pasado el plazo el programa **propone** y el
// dueño confirma: los datos de los viajeros y del pago se **bloquean** (LO 3/2018, art. 32: no se ven y solo se abren
// para una autoridad) y, pasado el plazo de prescripción (propuesta de tres años, art. 72.1; pregunta 20.g), la copia
// se **destruye**. Nada se hace solo. La reserva (fechas, número, precio) se queda.
async function pintaConservacionPartes(barra) {
  const r = await api("GET", "/api/alojamiento/conservacion");
  const recarga = () => { if (estado.vista === "reservas") pintaReservas().catch((e) => avisa(e.message, true)); };
  const bloquea = (x) => intenta(async () => {
    if (!(await confirma(`¿Bloquear el parte de ${x.numero}?`, [x.motivo,
      `Se quitan los datos de ${plural(x.viajeros, "viajero", "viajeros")}${x.con_pago ? " y del pago" : ""}: el programa ya no los enseña.`,
      "Se guarda una copia cifrada con su huella, solo para un juez, la Fiscalía o una autoridad que la pida (LO 3/2018, art. 32).",
      `La copia se podrá destruir dentro de ${plural(r.anios_bloqueo, "año", "años")} (propuesta, la confirma el abogado). La reserva no se toca.`], "Bloquear el parte", true))) return;
    await api("POST", `/api/reservas/${x.reserva_id}/bloquear-parte`);
    avisa(`Parte de ${x.numero} bloqueado.`);
    recarga();
  });
  const destruye = (x) => intenta(async () => {
    if (!(await confirma(`¿Destruir la copia bloqueada de ${x.numero}?`, ["Pasó el plazo de prescripción propuesto (LO 3/2018, art. 32.2).", "No se puede deshacer: solo queda que existió, cuándo se bloqueó y su huella."], "Destruir la copia", true))) return;
    await api("POST", `/api/reservas/${x.reserva_id}/destruir-parte`);
    avisa(`Copia de ${x.numero} destruida.`);
    recarga();
  });
  const propuestas = r.propuestas.length ? h("ul", { class: "lista-visitas" }, r.propuestas.map((x) => h("li", {},
    h("strong", {}, x.numero), h("span", { class: "tenue pequeno" }, ` · salida ${fecha(x.salida)}${x.anulada ? " (anulada)" : ""} · ${plural(x.viajeros, "viajero", "viajeros")}${x.con_pago ? " y pago" : ""} · ${x.articulo}`),
    h("span", { class: "pequeno bloque" }, x.motivo),
    h("button", { type: "button", class: "secundario pequeno", onclick: bloquea(x) }, "Bloquear el parte"))))
    : h("p", { class: "tenue" }, "Ningún parte ha pasado su plazo. El programa lo propondrá aquí cuando toque; no hace nada solo.");
  const bloqueados = r.bloqueados.length ? h("ul", { class: "lista-visitas" }, r.bloqueados.map((x) => h("li", {},
    h("strong", {}, x.numero), h("span", { class: "tenue pequeno" }, ` · bloqueado el ${fecha(x.bloqueado.slice(0, 10))} · ${plural(x.viajeros, "viajero", "viajeros")}${x.accesos ? ` · abierto ${plural(x.accesos, "vez", "veces")} para una autoridad` : ""}`),
    x.destruido ? h("span", { class: "pastilla gris" }, `Copia destruida el ${fecha(x.destruido.slice(0, 10))}`)
      : h("span", { class: "pequeno bloque" }, `Se puede destruir desde el ${fecha(x.destruir_desde)}.`),
    x.puede_destruir ? h("button", { type: "button", class: "secundario pequeno", onclick: destruye(x) }, "Destruir la copia") : null,
    !x.destruido ? h("button", { type: "button", class: "enlace pequeno", onclick: () => dialogoParteAutoridad(x) }, "Lo pide una autoridad") : null)))
    : h("p", { class: "tenue" }, "Ningún parte bloqueado.");
  const norma = r.profesional === false
    ? "Alojamiento no profesional: no tiene que conservar el registro (RD 933/2021, art. 5.4). Se propone bloquear cada parte cuando ha salido y todo está comunicado (propuesta, pregunta 20.b para el abogado)."
    : `Los partes se guardan ${plural(r.anios, "año", "años")} desde la salida (RD 933/2021, art. 5.3), de fecha a fecha (Código Civil, art. 5.1). Después, no más tiempo del necesario (RGPD, art. 5.1.e).`;
  pinta(h("div", { class: "cabecera-vista" }, h("div", {}, h("h1", {}, "Conservación de partes"), h("p", { class: "tenue" }, norma))),
    barra,
    h("section", { class: "tarjeta" }, h("h2", {}, `Se propone bloquear (${r.propuestas.length})`), propuestas,
      h("p", { class: "tenue pequeno" }, "Bloquear quita de la reserva los datos de los viajeros y del pago y los guarda cifrados, sin verse (LO 3/2018, art. 32). Lo confirma el dueño, parte a parte. Las copias de seguridad los guardan hasta que caducan (30 días).")),
    h("section", { class: "tarjeta" }, h("h2", {}, `Bloqueados (${r.bloqueados.length})`), bloqueados));
}

function dialogoParteAutoridad(x) {
  const form = h("form", {}, h("h2", {}, `Parte bloqueado de ${x.numero}`),
    h("p", { class: "tenue" }, "Solo para un juez, la Fiscalía o una autoridad (de protección de datos, la policía) que lo pida (LO 3/2018, art. 32.2). Queda apuntado quién lo pidió, por qué y quién lo abrió."),
    h("label", {}, "Autoridad que lo pide", h("input", { name: "autoridad", maxlength: 120, required: true, autocomplete: "off" })),
    h("label", {}, "Motivo (número de diligencia, de expediente…)", h("input", { name: "motivo", maxlength: 300, required: true, autocomplete: "off" })),
    h("div", { class: "acciones" }, h("button", { type: "button", class: "secundario", onclick: cierraDialogo }, "Volver"), h("button", { type: "submit" }, "Abrir")));
  form.addEventListener("submit", intenta(async (ev) => {
    ev.preventDefault();
    const d = await api("POST", `/api/reservas/${x.reserva_id}/parte-bloqueado`, { autoridad: valor(form, "autoridad"), motivo: valor(form, "motivo") });
    abreDialogo(h("h2", {}, `Parte de ${x.numero} para ${valor(form, "autoridad")}`),
      h("p", { class: "tenue pequeno" }, `Huella SHA-256: ${d.huella}. Bloqueado el ${fecha(d.bloqueado.slice(0, 10))}.`),
      h("textarea", { class: "resumen-parte", rows: 14, readonly: true, "aria-label": "Datos bloqueados" }, JSON.stringify({ viajeros: d.viajeros, pago: d.pago }, null, 2)),
      h("div", { class: "acciones" }, h("button", { type: "button", onclick: cierraDialogo }, "Cerrar")));
  }));
  abreDialogo(form);
  form.elements.autoridad.focus();
}

// Calendarios de Airbnb, Booking.com y Vrbo (AL3 y AL14): importar el .ics descargado, exportar el nuestro y decidir
// qué es cada bloqueo. RFC 5545: la salida (DTEND) no cuenta como noche (§3.6.1) y cada bloqueo se reconoce por su UID
// (§3.8.4.7), así que importar dos veces no duplica.
async function pintaCalendariosAloj(barra) {
  const lista = (estado.unidadesAloj && estado.unidadesAloj.length) ? estado.unidadesAloj : (await api("GET", "/api/reservas?dias=1")).unidades;
  estado.unidadesAloj = lista;
  if (!lista.length) return pinta(h("div", { class: "cabecera-vista" }, h("div", {}, h("h1", {}, "Calendarios de plataformas"))), barra, h("div", { class: "tarjeta vacio-grande" }, h("strong", {}, "Todavía no hay unidades"), h("span", {}, "Cada unidad tiene su calendario.")));
  if (!lista.some((u) => u.id === estado.unidadCal)) estado.unidadCal = lista[0].id;
  const uid = estado.unidadCal;
  const r = await api("GET", `/api/unidades/${uid}/calendarios`);
  const recarga = () => { if (estado.vista === "reservas") pintaReservas().catch((e) => avisa(e.message, true)); };
  const chips = h("div", { class: "chips", role: "group", "aria-label": "Unidad" }, lista.map((u) => h("button", { type: "button", class: `chip${u.id === uid ? " activa" : ""}`, onclick: () => { estado.unidadCal = u.id; recarga(); } }, u.nombre)));
  const nombre = (para) => `${r.unidad.nombre}${para ? `-para-${para}` : ""}.ics`.replace(/[^A-Za-z0-9.-]+/g, "-");
  const exportar = h("section", { class: "tarjeta" }, h("h2", {}, "Nuestro calendario, para pegarlo en las plataformas"),
    h("p", { class: "tenue pequeno" }, "Cada noche ocupada sale como «Ocupado», sin nombres ni datos de los huéspedes. Para una plataforma, se quita lo que vino de ella (no se le devuelven sus propias reservas)."),
    h("div", { class: "acciones-fila" }, [["airbnb", "Para Airbnb"], ["booking", "Para Booking.com"], ["vrbo", "Para Vrbo"], ["", "Todo"]].map(([para, texto]) =>
      h("button", { type: "button", class: "secundario pequeno", onclick: intenta(() => descargaApi(`/api/unidades/${uid}/calendario.ics${para ? `?para=${para}` : ""}`, nombre(para), "Calendario descargado.")) }, texto))));
  const filaCal = (c) => {
    const entrada = h("input", { type: "file", class: "oculto-archivo", accept: ".ics,text/calendar", "aria-label": `Archivo .ics de ${c.nombre}` });
    entrada.addEventListener("change", intenta(async () => {
      const archivo = entrada.files[0];
      if (!archivo) return;
      const contenido = await new Promise((ok, mal) => { const lector = new FileReader(); lector.onload = () => ok(String(lector.result).split(",")[1] || ""); lector.onerror = mal; lector.readAsDataURL(archivo); });
      entrada.value = "";
      await dialogoVistaPreviaIcs(c, archivo.name, contenido, recarga);
    }));
    return h("li", {}, h("strong", {}, c.nombre === c.origen_texto ? c.nombre : `${c.origen_texto} · ${c.nombre}`),
      h("span", { class: "tenue pequeno bloque" }, c.ultima_importacion ? `Última importación: ${fecha(c.ultima_importacion.momento)}${c.ultima_importacion.archivo ? ` (${c.ultima_importacion.archivo})` : ""}` : "Sin importar todavía"),
      c.enlace ? h("span", { class: "tenue pequeno bloque" }, `Enlace guardado. Leerlo está apagado: el programa no se conecta solo a internet hasta que los socios lo decidan (D-044).`) : null,
      h("div", { class: "acciones-fila" }, h("label", { class: "boton secundario pequeno boton-archivo" }, "Importar el archivo .ics", entrada),
        c.enlace ? h("button", { type: "button", class: "secundario pequeno", onclick: intenta(async () => { await api("POST", `/api/calendarios/${c.id}/actualizar`); }) }, "Leer el enlace (apagado)") : null));
  };
  const calendarios = h("section", { class: "tarjeta" }, h("div", { class: "cabecera-bloque" }, h("h2", {}, "Calendarios importados"),
    esDireccion() ? h("button", { type: "button", class: "pequeno", onclick: () => dialogoNuevoCalendario(r, recarga) }, "Añadir calendario") : null),
    r.calendarios.length ? h("ul", { class: "lista-visitas" }, r.calendarios.map(filaCal))
      : h("p", { class: "tenue" }, esDireccion() ? "Añade el calendario de cada plataforma donde anuncias esta unidad y descarga su archivo .ics desde ella." : "El dueño añade los calendarios de cada plataforma."),
    h("p", { class: "tenue pequeno" }, "Las plataformas exportan fechas, no huéspedes: lo que entra es un bloqueo de noches. Complétalo (quién viene, para el parte), enlázalo con una reserva que ya tengas o márcalo si no es un problema."));
  const activos = r.bloqueos.filter((b) => b.estado === "activo");
  const filaBloqueo = (b) => h("tr", { class: b.estado !== "activo" ? "retirado" : null },
    h("td", {}, `${fecha(b.llegada)} → ${fecha(b.salida)}`, h("span", { class: "tenue pequeno bloque" }, plural(b.noches, "noche", "noches"))),
    h("td", {}, h("span", { class: `pastilla ${claseOrigen(b.origen)}` }, b.origen_texto), h("span", { class: "tenue pequeno bloque" }, b.resumen || "")),
    h("td", {}, b.reserva ? h("button", { type: "button", class: "enlace", onclick: () => dialogoFichaReserva(b.reserva_id, recarga) }, b.reserva) : b.ignorado_motivo ? h("span", { class: "tenue pequeno" }, `No es un problema: ${b.ignorado_motivo}`) : b.estado === "activo" ? null : h("span", { class: "pastilla gris" }, "Retirado"),
      b.aviso ? h("span", { class: "pequeno bloque" }, b.aviso) : null),
    h("td", {}, b.por_decidir ? h("div", { class: "acciones-fila" },
      h("button", { type: "button", class: "pequeno", onclick: () => dialogoCompletarBloqueo(b, recarga) }, "Completar"),
      h("button", { type: "button", class: "secundario pequeno", onclick: intenta(() => dialogoEnlazarBloqueo(b, recarga)) }, "Enlazar"),
      b.ignorado_motivo ? null : h("button", { type: "button", class: "secundario pequeno", onclick: () => dialogoNoEsProblema(b, recarga) }, "No es un problema")) : null));
  const bloqueos = h("section", { class: "tarjeta" }, h("h2", {}, `Noches ocupadas en las plataformas (${activos.length})`),
    r.bloqueos.length ? h("div", { class: "tabla-desliza" }, h("table", { class: "tabla" }, h("thead", {}, h("tr", {}, h("th", {}, "Noches"), h("th", {}, "Plataforma"), h("th", {}, "Qué es"), h("th", {}, ""))), h("tbody", {}, r.bloqueos.map(filaBloqueo))))
      : h("p", { class: "tenue" }, "Sin bloqueos de las plataformas a partir de hoy."));
  const solapes = r.solapes.length ? h("section", { class: "tarjeta alerta-desvio" }, h("h2", {}, "Posibles dobles reservas"), h("ul", {}, r.solapes.map((s) => h("li", {}, s.texto))),
    h("p", { class: "tenue pequeno" }, "Se avisa, no se impide: el calendario de la plataforma llega con retraso y puede ser nuestra propia reserva devuelta.")) : null;
  pinta(h("div", { class: "cabecera-vista" }, h("div", {}, h("h1", {}, "Calendarios de plataformas"), h("p", { class: "tenue" }, "Airbnb, Booking.com y Vrbo, unidad a unidad, con archivos .ics (RFC 5545)."))),
    barra, chips, solapes, calendarios, bloqueos, exportar);
}

function dialogoNuevoCalendario(r, alGuardar) {
  const form = h("form", {}, h("h2", {}, `Calendario de ${r.unidad.nombre}`),
    h("label", {}, "Plataforma", h("select", { name: "origen" }, Object.entries(r.origenes).map(([k, t]) => h("option", { value: k }, t)))),
    h("label", {}, "Nombre (si tienes más de uno de la misma plataforma)", h("input", { name: "nombre", maxlength: 60 })),
    h("label", {}, "Enlace de exportación (opcional)", h("input", { name: "enlace", maxlength: 500, placeholder: "https://… o webcal://…" })),
    h("p", { class: "tenue pequeno" }, "El enlace se guarda para cuando se pueda leer; hoy el programa no se conecta solo a internet (D-044 sin decidir). Importa el archivo descargado."),
    h("div", { class: "acciones" }, h("button", { type: "button", class: "secundario", onclick: cierraDialogo }, "Cancelar"), h("button", { type: "submit" }, "Añadir")));
  form.addEventListener("submit", intenta(async (ev) => {
    ev.preventDefault();
    await api("POST", `/api/unidades/${r.unidad.id}/calendarios`, { origen: valor(form, "origen"), nombre: valor(form, "nombre") || null, enlace: valor(form, "enlace") || null });
    cierraDialogo(); avisa("Calendario añadido."); alGuardar();
  }));
  abreDialogo(form);
}

async function dialogoVistaPreviaIcs(c, archivo, contenido, alImportar) {
  const v = await api("POST", `/api/calendarios/${c.id}/vista-previa`, { contenido_base64: contenido, archivo });
  const linea = (n, texto) => (n ? h("li", {}, `${n} ${texto}`) : null);
  abreDialogo(h("div", {}, h("h2", {}, `Importar ${archivo}`),
    h("p", { class: "tenue" }, `${c.nombre === c.origen_texto ? c.nombre : `${c.origen_texto} · ${c.nombre}`}. Vista previa: todavía no ha cambiado nada.`),
    h("ul", { class: "efectos" }, linea(v.nuevos, "bloqueos nuevos"), linea(v.cambiados, "cambian de fechas"), linea(v.retirados, "ya no están (quedan «retirados», no se borran)"), linea(v.iguales, "iguales que la última vez"),
      linea(v.pasados, "ya pasados (no se importan)"), linea(v.anulados, "anulados en la plataforma"), linea(v.ecos, "son nuestras propias reservas devueltas"),
      v.descartados.length ? h("li", {}, `${v.descartados.length} descartados: ${v.descartados.slice(0, 3).map((d) => d.motivo || d).join("; ")}`) : null,
      !v.nuevos && !v.cambiados && !v.retirados ? h("li", {}, "Nada cambia.") : null),
    v.avisos.length ? h("section", { class: "tarjeta" }, h("h3", {}, "Avisos"), h("ul", {}, v.avisos.map((a) => h("li", {}, a)))) : null,
    v.solapes.length ? h("section", { class: "tarjeta alerta-desvio" }, h("h3", {}, "Quedarían estos solapes"), h("ul", {}, v.solapes.map((s) => h("li", {}, s.texto)))) : null,
    h("div", { class: "acciones" }, h("button", { type: "button", class: "secundario", onclick: cierraDialogo }, "Cancelar"),
      h("button", { type: "button", onclick: intenta(async () => {
        const res = await api("POST", `/api/calendarios/${c.id}/importar`, { contenido_base64: contenido, archivo });
        cierraDialogo(); avisa(`Importado: ${plural(res.resultado.nuevos, "nuevo", "nuevos")}, ${res.resultado.cambiados} cambiados, ${res.resultado.retirados} retirados.`); alImportar();
      }) }, "Importar"))));
}

function dialogoCompletarBloqueo(b, alGuardar) {
  const form = h("form", { class: "form-animal" }, h("h2", {}, "Completar el bloqueo"),
    h("p", { class: "tenue" }, `${b.origen_texto} · ${fecha(b.llegada)} → ${fecha(b.salida)} (${plural(b.noches, "noche", "noches")}). Se crea la reserva con estas fechas: di quién viene, para el parte de viajeros.`),
    selectorCliente(null),
    h("div", { class: "fila" }, h("label", {}, "Viajeros", h("input", { type: "number", name: "viajeros", min: 1, max: 50, required: true, value: "2" })),
      h("label", {}, "Precio de la estancia (€)", h("input", { name: "precio", inputmode: "decimal", required: true }))),
    h("label", {}, `Número de reserva en ${b.origen_texto}`, h("input", { name: "referencia_origen", maxlength: 40 })),
    h("label", {}, "Fecha en que se hizo la reserva (si la sabes)", h("input", { type: "date", name: "fecha_contrato", max: hoyISO() })),
    h("p", { class: "tenue pequeno" }, "Sin ella, cuenta el día en que el bloqueo apareció por primera vez: el plazo de 24 horas corre desde la reserva (RD 933/2021, art. 6.3 a)."),
    h("div", { class: "acciones" }, h("button", { type: "button", class: "secundario", onclick: cierraDialogo }, "Cancelar"), h("button", { type: "submit" }, "Crear la reserva")));
  form.addEventListener("submit", intenta(async (ev) => {
    ev.preventDefault();
    const clienteId = Number(valor(form, "cliente_id"));
    if (!clienteId) throw new Error("Elige el titular (o escribe su nombre y pulsa «Cliente nuevo»).");
    const precio = aCent(valor(form, "precio"));
    if (Number.isNaN(precio)) throw new Error("Escribe el precio en euros, por ejemplo 320 o 320,50.");
    const res = await api("POST", `/api/bloqueos/${b.id}/completar`, { cliente_id: clienteId, viajeros: Number(valor(form, "viajeros")), precio_cent: precio,
      referencia_origen: valor(form, "referencia_origen") || null, fecha_contrato: valor(form, "fecha_contrato") || null });
    avisa("Reserva creada."); alGuardar(); dialogoParte(res.reserva_id, alGuardar);
  }));
  abreDialogo(form);
}

async function dialogoEnlazarBloqueo(b, alGuardar) {
  const x = await api("GET", `/api/reservas?desde=${b.llegada}&dias=${Math.max(1, b.noches)}`);
  const candidatas = x.reservas.filter((r) => r.unidad_id === b.unidad_id && r.llegada < b.salida && b.llegada < r.salida);
  const form = h("form", {}, h("h2", {}, "Enlazar con una reserva"),
    h("p", { class: "tenue" }, `${b.origen_texto} · ${fecha(b.llegada)} → ${fecha(b.salida)}. Si es una reserva que ya tienes apuntada (o la nuestra devuelta por la plataforma), enlázala y deja de avisar.`),
    candidatas.length ? h("label", {}, "Reserva", h("select", { name: "reserva_id" }, candidatas.map((r) => h("option", { value: String(r.id) }, `${r.numero} · ${r.titular} · ${textoEstancia(r)}`))))
      : h("p", {}, "No hay ninguna reserva confirmada en esas noches: complétalo o márcalo."),
    h("div", { class: "acciones" }, h("button", { type: "button", class: "secundario", onclick: cierraDialogo }, "Cancelar"), candidatas.length ? h("button", { type: "submit" }, "Enlazar") : null));
  form.addEventListener("submit", intenta(async (ev) => {
    ev.preventDefault();
    await api("POST", `/api/bloqueos/${b.id}/enlazar`, { reserva_id: Number(valor(form, "reserva_id")) });
    cierraDialogo(); avisa("Enlazado."); alGuardar();
  }));
  abreDialogo(form);
}

function dialogoNoEsProblema(b, alGuardar) {
  const form = h("form", {}, h("h2", {}, "No es un problema"),
    h("p", { class: "tenue" }, `${b.origen_texto} · ${fecha(b.llegada)} → ${fecha(b.salida)}. Deja de avisar hasta que la plataforma cambie esas fechas. Las noches siguen saliendo ocupadas en nuestro calendario.`),
    h("label", {}, "Motivo", h("input", { name: "motivo", required: true, maxlength: 300, placeholder: "Por ejemplo: las cerré yo en la plataforma por obras" })),
    h("div", { class: "acciones" }, h("button", { type: "button", class: "secundario", onclick: cierraDialogo }, "Cancelar"), h("button", { type: "submit" }, "Guardar")));
  form.addEventListener("submit", intenta(async (ev) => {
    ev.preventDefault();
    await api("POST", `/api/bloqueos/${b.id}/no-es-problema`, { motivo: valor(form, "motivo") });
    cierraDialogo(); avisa("Apuntado."); alGuardar();
  }));
  abreDialogo(form);
  form.elements.motivo.focus();
}

// Limpiezas (AL4 y AL15) y peticiones de reseña (AL5). Limpieza ve en el móvil las suyas y las libres, con la unidad
// y la siguiente llegada; el dueño y recepción, todas, quién las lleva y el estado de cada unidad.
function claseLimpieza(e) { return { pendiente: "en", limpiando: "conf", hecha: "ok", anulada: "gris", lista: "ok", ocupada: "conf", sucia: "mal" }[e] || ""; }

async function pintaLimpiezas() {
  const r = await api("GET", "/api/limpiezas?dias=7");
  const recarga = () => { if (estado.vista === "limpiezas") pintaLimpiezas().catch((e) => avisa(e.message, true)); };
  if (r.mias) {
    const [mias, viejas] = apartaOlvidadas(r.mias, hoyISO());
    const tarjeta = (l) => h("button", { type: "button", class: `tarjeta tarjeta-limpieza${l.llega_hoy && l.dia <= hoyISO() && l.estado !== "hecha" ? " urgente" : ""}`, onclick: () => dialogoLimpieza(l.id, recarga) },
      h("div", { class: "cabecera-bloque" }, h("strong", {}, l.unidad), h("span", { class: `pastilla ${claseLimpieza(l.estado)}` }, l.estado_texto)),
      h("span", { class: "tenue pequeno bloque" }, l.direccion || ""),
      h("span", { class: "bloque" }, `${l.dia === hoyISO() ? "Hoy" : fechaLarga(l.dia)}${l.sale_a_las ? ` · salen a las ${l.sale_a_las}` : ""}`),
      l.siguiente_llegada ? h("span", { class: "bloque pequeno" }, l.llega_hoy ? `Llegan ${l.dia === hoyISO() ? "hoy" : "ese mismo día"} a las ${l.siguiente_llegada.hora}` : `Siguiente llegada: ${fecha(l.siguiente_llegada.dia)} a las ${l.siguiente_llegada.hora}`,
        l.siguiente_llegada.personas ? ` · preparar para ${plural(l.siguiente_llegada.personas, "persona", "personas")}` : l.siguiente_llegada.sin_completar ? " · de una plataforma, sin saber cuántos" : "") : null,
      l.encargo ? h("span", { class: "bloque pequeno" }, l.encargo) : null,
      h("span", { class: "tenue pequeno bloque" }, `${l.hechos} de ${l.puntos.length} hechos${l.persona_id ? "" : " · libre: puedes quedártela"}`));
    return pinta(h("div", { class: "cabecera-vista" }, h("div", {}, h("h1", {}, "Mis limpiezas"), h("p", { class: "tenue" }, "Las tuyas y las libres de esta semana, y las atrasadas. Toca una para empezarla."))),
      mias.length ? h("div", { class: "lista-limpiezas" }, mias.map(tarjeta)) : h("div", { class: "tarjeta vacio-grande" }, h("strong", {}, "Nada pendiente"), h("span", {}, "Cuando haya una salida, aparecerá aquí.")),
      plegadoOlvidadas(viejas, (ls) => h("div", { class: "lista-limpiezas" }, ls.map(tarjeta))));
  }
  const unidades = h("section", { class: "tarjeta" }, h("h2", {}, "Cómo están las unidades ahora"),
    h("ul", { class: "estado-unidades" }, r.unidades.map((u) => h("li", {}, h("strong", {}, u.unidad), " ", h("span", { class: `pastilla ${claseLimpieza(u.estado)}` }, u.estado_texto),
      u.siguiente_llegada ? h("span", { class: "tenue pequeno bloque" }, `Siguiente llegada: ${u.siguiente_llegada.dia === hoyISO() ? "hoy" : fecha(u.siguiente_llegada.dia)} a las ${u.siguiente_llegada.hora}`) : null,
      u.aviso ? h("span", { class: "pequeno bloque aviso-mini" }, u.aviso) : null))));
  const quien = (l) => (["pendiente"].includes(l.estado)
    ? h("select", { class: "quien-limpia", "aria-label": `Quién limpia ${l.unidad}`, onchange: intenta(async (ev) => { await api("POST", `/api/limpiezas/${l.id}/asignar`, { persona_id: ev.target.value ? Number(ev.target.value) : null }); avisa("Asignada."); recarga(); }) },
      h("option", { value: "" }, "Sin asignar"), r.equipo.map((p) => h("option", { value: String(p.id), selected: p.id === l.persona_id }, p.nombre)))
    : h("span", {}, l.persona || "—"));
  const [semana, viejas] = apartaOlvidadas(r.limpiezas, hoyISO());
  const tabla = (ls) => h("div", { class: "tabla-desliza" }, h("table", { class: "tabla" }, h("thead", {}, h("tr", {}, h("th", {}, "Día"), h("th", {}, "Unidad"), h("th", {}, "Quién"), h("th", {}, "Estado"), h("th", {}, ""))), h("tbody", {}, filas(ls))));
  const filas = (ls) => ls.map((l) => h("tr", { class: l.estado === "anulada" ? "retirado" : null },
    h("td", {}, l.dia === hoyISO() ? h("strong", {}, "Hoy") : fecha(l.dia), l.sale_a_las ? h("span", { class: "tenue pequeno bloque" }, `salen ${l.sale_a_las}`) : null),
    h("td", {}, h("strong", {}, l.unidad), h("span", { class: "tenue pequeno bloque" }, l.motivo === "salida" ? `Salida${l.reserva ? ` de ${l.reserva}` : ""}` : l.encargo || "A mano"),
      l.llega_hoy && !["hecha", "anulada"].includes(l.estado) ? h("span", { class: "pastilla mal" }, `Llegan a las ${l.siguiente_llegada.hora}`) : null),
    h("td", {}, quien(l)),
    h("td", {}, h("span", { class: `pastilla ${claseLimpieza(l.estado)}` }, l.estado_texto), h("span", { class: "tenue pequeno bloque" }, `${l.hechos}/${l.puntos.length}${l.fotos.length ? ` · ${plural(l.fotos.length, "foto", "fotos")}` : ""}`),
      l.incidencia ? h("span", { class: "pequeno bloque aviso-mini" }, l.incidencia) : null),
    h("td", {}, h("button", { type: "button", class: "secundario pequeno", onclick: () => dialogoLimpieza(l.id, recarga) }, "Ver"))));
  const lista = h("section", { class: "tarjeta" }, h("div", { class: "cabecera-bloque" }, h("h2", {}, "Limpiezas de esta semana"), h("button", { type: "button", class: "pequeno", onclick: () => dialogoPedirLimpieza(r, recarga) }, "Pedir una limpieza")),
    semana.length ? tabla(semana) : h("p", { class: "tenue" }, "Sin limpiezas esta semana."),
    plegadoOlvidadas(viejas, tabla),
    h("p", { class: "tenue pequeno" }, "Cada reserva crea su limpieza para el día de la salida; si la reserva cambia, se mueve, y si se anula, se anula. Limpieza la ve en el móvil sin nombres, teléfonos ni importes."));
  const resenas = r.config_resena.activa || r.resenas.length ? h("section", { class: "tarjeta" }, h("h2", {}, "Peticiones de reseña preparadas"),
    h("p", { class: "tenue pequeno" }, "No sale nada solo: mándala tú desde tu teléfono y márcala, o descártala. Solo a quien aceptó comunicaciones y de reservas directas."),
    r.resenas.length ? h("ul", { class: "lista-visitas" }, r.resenas.map((x) => h("li", {}, h("strong", {}, `${x.titular} · ${x.reserva}`), h("span", { class: "tenue pequeno" }, ` · ${x.canal === "telefono" ? "WhatsApp" : "correo"} · desde el ${fecha(x.para_dia)}`),
      h("span", { class: "pequeno bloque" }, x.texto),
      h("div", { class: "acciones-fila" },
        x.canal === "telefono" ? h("a", { class: "boton whatsapp pequeno", href: enlaceWhatsApp(x.destino, x.texto), target: "_blank", rel: "noopener" }, "Abrir WhatsApp") : h("a", { class: "boton secundario pequeno", href: `mailto:${x.destino}?body=${encodeURIComponent(x.texto)}` }, "Abrir el correo"),
        h("button", { type: "button", class: "secundario pequeno", onclick: intenta(async () => { await api("POST", `/api/resenas-estancia/${x.id}`, { estado: "hecha_a_mano" }); avisa("Marcada como mandada."); recarga(); }) }, "Ya la he mandado"),
        h("button", { type: "button", class: "enlace pequeno", onclick: intenta(async () => { await api("POST", `/api/resenas-estancia/${x.id}`, { estado: "descartada" }); recarga(); }) }, "Descartar")))))
      : h("p", { class: "tenue" }, "Ninguna preparada.")) : null;
  const plantilla = esDireccion() ? h("details", { class: "tarjeta" }, h("summary", {}, `Lista de comprobación (${r.plantilla.length} puntos)`),
    (() => {
      const form = h("form", {}, h("label", {}, "Un punto por línea. Las limpiezas ya creadas se quedan con la suya.", h("textarea", { name: "puntos", rows: Math.max(6, r.plantilla.length + 1) }, r.plantilla.join("\n"))),
        h("div", { class: "acciones" }, h("button", { type: "submit" }, "Guardar la lista")));
      form.addEventListener("submit", intenta(async (ev) => {
        ev.preventDefault();
        await api("PUT", "/api/limpiezas-plantilla", { puntos: form.elements.puntos.value.split("\n").map((x) => x.trim()).filter(Boolean) });
        avisa("Lista guardada."); recarga();
      }));
      return form;
    })()) : null;
  pinta(h("div", { class: "cabecera-vista" }, h("div", {}, h("h1", {}, "Limpiezas"), h("p", { class: "tenue" }, "Lo que hay que limpiar con cada salida, quién lo lleva y cómo está cada unidad."))),
    unidades, lista, resenas, plantilla);
}

function dialogoPedirLimpieza(r, alGuardar) {
  const form = h("form", {}, h("h2", {}, "Pedir una limpieza"),
    h("p", { class: "tenue pequeno" }, "Las de cada salida ya las crea la reserva. Esto es para otra cosa: a mitad de estancia, una avería, antes de una visita…"),
    h("label", {}, "Unidad", h("select", { name: "unidad_id" }, r.unidades.map((u) => h("option", { value: String(u.unidad_id) }, u.unidad)))),
    h("label", {}, "Día", h("input", { type: "date", name: "dia", required: true, value: hoyISO(), min: hoyISO() })),
    h("label", {}, "Qué hay que hacer", h("input", { name: "encargo", required: true, maxlength: 300 })),
    h("div", { class: "acciones" }, h("button", { type: "button", class: "secundario", onclick: cierraDialogo }, "Cancelar"), h("button", { type: "submit" }, "Pedir")));
  form.addEventListener("submit", intenta(async (ev) => {
    ev.preventDefault();
    await api("POST", "/api/limpiezas", { unidad_id: Number(valor(form, "unidad_id")), dia: valor(form, "dia"), encargo: valor(form, "encargo") });
    cierraDialogo(); avisa("Limpieza pedida."); alGuardar();
  }));
  abreDialogo(form);
}

async function dialogoLimpieza(id, alCambiar) {
  const l = await api("GET", `/api/limpiezas/${id}`);
  const vuelve = (nueva) => { alCambiar && alCambiar(); if (nueva) pintaFicha(nueva); else dialogoLimpieza(id, alCambiar); };
  const pintaFicha = (x) => {
    const abierta = ["pendiente", "limpiando"].includes(x.estado);
    const empezada = x.estado === "limpiando";
    const mia = x.persona_id === estado.yo.id;
    const puntos = h("ul", { class: "lista-puntos lista-limpieza" }, x.puntos.map((p) => h("li", {}, h("label", { class: "casilla" },
      h("input", { type: "checkbox", checked: p.hecho, disabled: !empezada, onchange: intenta(async (ev) => { vuelve(await api("POST", `/api/limpiezas/${id}/puntos/${p.id}`, { hecho: ev.target.checked })); }) }), p.texto))));
    const entrada = h("input", { type: "file", class: "oculto-archivo", accept: "image/jpeg,image/png,image/webp", capture: "environment", "aria-label": "Hacer o elegir una foto" });
    entrada.addEventListener("change", intenta(async () => {
      const archivo = entrada.files[0];
      if (!archivo) return;
      const contenido = await reducirImagen(archivo);
      vuelve(await api("POST", `/api/limpiezas/${id}/fotos`, { contenido_base64: contenido, nota: null }));
      avisa("Foto guardada.");
    }));
    const sinMarcar = x.puntos.filter((p) => !p.hecho).length;
    const incidencia = h("textarea", { name: "incidencia", rows: 2, maxlength: 600, placeholder: "Algo roto, algo olvidado por el huésped…" });
    const motivo = h("input", { name: "sin_hacer_motivo", maxlength: 400, placeholder: "Por qué se queda sin hacer" });
    abreDialogo(h("div", { class: "ficha-limpieza" },
      h("div", { class: "cabecera-dialogo" }, h("div", {}, h("span", { class: "tenue pequeno" }, `${x.dia === hoyISO() ? "Hoy" : fechaLarga(x.dia)}${x.sale_a_las ? ` · salen a las ${x.sale_a_las}` : ""}${x.reserva ? ` · ${x.reserva}` : ""}`), h("h2", {}, x.unidad)),
        h("span", { class: `pastilla ${claseLimpieza(x.estado)}` }, x.estado_texto)),
      x.direccion ? h("p", {}, x.direccion) : null,
      x.siguiente_llegada ? h("p", { class: x.llega_hoy && x.dia <= hoyISO() ? "aviso-mini" : "tenue" }, `${x.llega_hoy ? (x.dia === hoyISO() ? "Llegan hoy" : "Llegan ese mismo día") : `Siguiente llegada el ${fecha(x.siguiente_llegada.dia)}`} a las ${x.siguiente_llegada.hora}${x.siguiente_llegada.personas ? ` · preparar para ${plural(x.siguiente_llegada.personas, "persona", "personas")}` : ""}`) : null,
      x.encargo ? h("p", {}, h("strong", {}, "Encargo: "), x.encargo) : null,
      x.persona ? h("p", { class: "tenue pequeno" }, `La lleva ${x.persona}.`) : h("p", { class: "tenue pequeno" }, "Libre: nadie la tiene todavía."),
      h("h3", {}, `Lista (${x.hechos} de ${x.puntos.length})`), puntos,
      h("h3", {}, "Fotos"),
      x.fotos.length ? h("div", { class: "fotos-recepcion" }, x.fotos.map((f, i) => h("figure", {}, imagenProtegida(`/api/limpiezas/fotos/${f.id}`, `Foto ${i + 1}`, "foto-recepcion")))) : h("p", { class: "tenue pequeno" }, "Sin fotos."),
      abierta && empezada ? h("label", { class: "boton secundario boton-archivo" }, "Hacer o elegir foto", entrada) : null,
      x.incidencia ? h("p", { class: "aviso-mini" }, `Incidencia: ${x.incidencia}`) : null,
      x.sin_hacer_motivo ? h("p", { class: "tenue" }, `Sin hacer: ${x.sin_hacer_motivo}`) : null,
      empezada ? h("div", {}, h("label", {}, "Incidencia para el dueño (opcional)", incidencia), sinMarcar ? h("label", {}, `Quedan ${sinMarcar} sin marcar`, motivo) : null) : null,
      h("div", { class: "acciones" },
        abierta && !x.persona_id && esLimpieza() ? h("button", { type: "button", class: "secundario", onclick: intenta(async () => { vuelve(await api("POST", `/api/limpiezas/${id}/quedarme`)); avisa("Es tuya."); }) }, "Me la quedo") : null,
        x.estado === "pendiente" && esGestion() ? h("button", { type: "button", class: "secundario peligro-suave", onclick: () => dialogoAnularLimpieza(x, vuelve) }, "Anular") : null,
        x.estado === "pendiente" && (mia || !x.persona_id || esGestion()) ? h("button", { type: "button", onclick: intenta(async () => { vuelve(await api("POST", `/api/limpiezas/${id}/empezar`)); }) }, "Empezar") : null,
        empezada ? h("button", { type: "button", onclick: intenta(async () => {
          await api("POST", `/api/limpiezas/${id}/terminar`, { incidencia: incidencia.value.trim() || null, sin_hacer_motivo: motivo.value.trim() || null });
          cierraDialogo(); avisa("Limpieza hecha."); alCambiar && alCambiar();
        }) }, "Terminar") : null,
        h("button", { type: "button", class: "secundario", onclick: cierraDialogo }, "Cerrar"))));
  };
  pintaFicha(l);
  document.getElementById("dialogo").scrollTop = 0;  // se abre por arriba: la unidad y cuándo llegan
}

function dialogoAnularLimpieza(x, alAnular) {
  const form = h("form", {}, h("h2", {}, `Anular la limpieza de ${x.unidad}`),
    h("label", {}, "Motivo", h("input", { name: "motivo", required: true, maxlength: 300 })),
    h("div", { class: "acciones" }, h("button", { type: "button", class: "secundario", onclick: () => alAnular() }, "Volver"), h("button", { type: "submit", class: "peligro" }, "Anular")));
  form.addEventListener("submit", intenta(async (ev) => {
    ev.preventDefault();
    await api("POST", `/api/limpiezas/${x.id}/anular`, { motivo: valor(form, "motivo") });
    cierraDialogo(); avisa("Limpieza anulada."); alAnular();
  }));
  abreDialogo(form);
  form.elements.motivo.focus();
}
