// Recepcionista por escrito (C1, complemento): recados, lo que ha hecho, conversaciones y el simulador. Usa las ayudas de
// app.js, coches.js (ventana), hosteleria.js (pestañas y cabecera) y almacen.js (kpiFijo). Son reglas, no IA, y no manda nada.
"use strict";

const SUB_RECEPCIONISTA = [["recados", "Por atender", false], ["hecho", "Lo que ha hecho", false], ["charlas", "Conversaciones", false], ["probar", "Probarlo", false], ["ajustes", "Ajustes", true]];
async function pintaRecepcionista() {
  const visibles = SUB_RECEPCIONISTA.filter(([, , d]) => !d || esDireccion());
  if (!visibles.some(([k]) => k === estado.subRecepcionista)) estado.subRecepcionista = "recados";
  const barra = pestanasHosteleria(visibles, "subRecepcionista", pintaRecepcionista, "Recepcionista");
  await { recados: pintaRecadosRecepcionista, hecho: pintaHechoRecepcionista, charlas: pintaCharlasRecepcionista, probar: pintaProbarRecepcionista, ajustes: pintaAjustesRecepcionista }[estado.subRecepcionista](barra);
}
function vaARecepcionista(sub) { return () => { estado.subRecepcionista = sub; muestra("recepcionista"); }; }
const cabeceraRecepcionista = () => cabeceraHosteleria("Recepcionista", "Contesta por escrito, da citas y te deja lo que tiene que hacer una persona. Funciona con reglas, sin IA.",
  estado.subRecepcionista === "probar" ? null : h("button", { type: "button", onclick: vaARecepcionista("probar") }, "Probarlo"));
const avisoSinCanal = () => h("p", { class: "tenue pequeno" }, "Todavía no está conectado a WhatsApp, a la web ni al teléfono: solo habla con él quien lo prueba aquí.");
const QUE_HIZO_RECEPCIONISTA = { dada: ["Dio una cita", "ok"], cambiada: ["Cambió una cita", "conf"], anulada: ["Anuló una cita", "gris"] };
const COMO_COMPROBO = { telefono: "Escribía desde el teléfono de la ficha", datos: "Dio los datos de la ficha", nuevo: "Ficha nueva, sin comprobar" };

// ---------- recados ----------
async function pintaRecadosRecepcionista(barra) {
  const r = await api("GET", "/api/recepcionista"), c = r.cifras;
  const fila = (x) => h("li", { class: `recado${x.urgente ? " urgente" : ""}` },
    h("div", { class: "recado-datos" }, h("div", { class: "recado-titulo" }, h("strong", {}, x.nombre || "Sin nombre"), h("span", { class: `pastilla ${x.urgente ? "mal" : "gris"}` }, x.motivo_texto), h("span", { class: "tenue pequeno" }, fechaHora(x.creado_en))),
      h("p", { class: "recado-texto" }, x.texto),
      h("p", { class: "tenue pequeno" }, x.cliente_id ? "Se ha comprobado quién es." : "Sin comprobar quién es: es lo que dijo.", x.telefono ? "" : " No dejó teléfono.")),
    h("div", { class: "recado-acciones" },
      x.telefono ? h("a", { class: "boton", href: `tel:${x.telefono}` }, `Llamar al ${telefonoSeparado(x.telefono)}`) : null,
      x.telefono ? h("a", { class: "boton secundario", href: enlaceWhatsApp(x.telefono, `Hola${x.nombre ? `, ${nombreCorto(x.nombre)}` : ""}. Te escribimos de ${estado.cat.centro.nombre} por el mensaje que nos dejaste.`), target: "_blank", rel: "noopener" }, "WhatsApp") : null,
      x.conversacion_id ? h("button", { type: "button", class: "secundario", onclick: intenta(() => verCharlaRecepcionista(x.conversacion_id)) }, "Leer la conversación") : null,
      h("button", { type: "button", class: "secundario", onclick: () => dialogoAtendido(x) }, "Ya está atendido")));
  pinta(cabeceraRecepcionista(), barra,
    h("div", { class: "kpis" }, kpiFijo("Por atender", String(r.recados.length), r.recados.some((x) => x.urgente) ? `${plural(r.recados.filter((x) => x.urgente).length, "urgente", "urgentes")}` : "Ninguno urgente", r.recados.some((x) => x.urgente) ? "kpi-aviso" : ""),
      kpiFijo("Citas dadas", String(c.dadas), "En los últimos 30 días"), kpiFijo("Cambiadas o anuladas", String(c.cambiadas + c.anuladas), `${c.cambiadas} y ${c.anuladas}`),
      kpiFijo("Conversaciones", String(c.conversaciones), c.conversaciones ? `${c.a_persona} pasaron a una persona` : "Ninguna todavía")),
    r.recados.length ? h("section", { class: "tarjeta" }, h("h2", {}, "Lo que espera a una persona"), h("ul", { class: "lista-recados" }, r.recados.map(fila)))
      : h("div", { class: "tarjeta vacio-grande" }, h("strong", {}, "No hay nada por atender"), h("span", {}, "Lo que no pueda hacer el asistente saldrá aquí.")),
    r.atendidos.length ? h("details", { class: "tarjeta mas-datos" }, h("summary", {}, "Atendidos hace poco"), h("ul", { class: "efectos" }, r.atendidos.map((x) => h("li", {}, `${fechaHora(x.atendido_en)} · ${x.nombre || "Sin nombre"} · ${x.motivo_texto}${x.nota ? ` · ${x.nota}` : ""} (${nombreCorto(x.atendido_por_nombre)})`)))) : null,
    avisoSinCanal());
}
function telefonoSeparado(t) { return t.length === 9 ? t.replace(/(\d{3})(\d{3})(\d{3})/, "$1 $2 $3") : `+${t}`; }
function dialogoAtendido(x) {
  ventana("Marcar como atendido", x.nombre || "Sin nombre", [h("label", {}, "Qué se hizo (si quieres)", h("input", { name: "nota", maxlength: 300, placeholder: "Le he llamado y viene el martes" }))], "Atendido", async (f) => {
    await api("POST", `/api/recepcionista/recados/${x.id}/atender`, { nota: valor(f, "nota") || null }); cierraDialogo(); avisa("Atendido."); await pintaRecepcionista();
  });
}

// ---------- lo que ha hecho ----------
async function pintaHechoRecepcionista(barra) {
  const r = await api("GET", "/api/recepcionista"), corto = (iso) => iso ? `${fecha(iso).slice(0, 5)} a las ${iso.slice(11, 16)}` : "";
  const fila = (a) => h("li", { class: "hecho-recepcionista" }, h("span", { class: `pastilla ${QUE_HIZO_RECEPCIONISTA[a.que][1]}` }, QUE_HIZO_RECEPCIONISTA[a.que][0]),
    h("div", {}, h("button", { type: "button", class: "enlace", onclick: () => abreFicha(a.cliente_id) }, a.cliente), h("span", {}, `${a.servicio} · ${a.que === "cambiada" ? `del ${corto(a.antes)} al ${corto(a.despues)}` : a.que === "dada" ? `el ${corto(a.despues)}` : `la del ${corto(a.antes)}`}`),
      h("span", { class: `pequeno ${a.cliente_nuevo ? "ojo-nuevo" : "tenue"}` }, `${COMO_COMPROBO[a.comprobado]} · ${fechaHora(a.momento)}`)),
    h("div", { class: "recado-acciones" }, h("button", { type: "button", class: "secundario pequeno", onclick: () => { estado.dia = a.cita_inicio.slice(0, 10); muestra("agenda"); } }, "Ver en la agenda"), a.conversacion_id ? h("button", { type: "button", class: "secundario pequeno", onclick: intenta(() => verCharlaRecepcionista(a.conversacion_id)) }, "Leer") : null));
  pinta(cabeceraRecepcionista(), barra, r.hecho.length ? h("section", { class: "tarjeta" }, h("h2", {}, "En la agenda, en los últimos 30 días"), h("ul", { class: "lista-recados" }, r.hecho.map(fila)))
    : h("div", { class: "tarjeta vacio-grande" }, h("strong", {}, "Todavía no ha tocado la agenda"), h("span", {}, "Aquí saldrá cada cita que dé, cambie o anule, con cómo supo quién era.")), avisoSinCanal());
}

// ---------- conversaciones ----------
function burbujasRecepcionista(v, enVivo = false) {
  return h("ol", { class: "charla", "aria-label": "Conversación" }, v.mensajes.map((m, i) => h("li", { class: `burbuja ${m.quien}` }, h("span", { class: "solo-lector" }, m.quien === "cliente" ? "Cliente: " : "Asistente automático: "), m.texto,
    m.ofrece.length && !(enVivo && i === v.mensajes.length - 1) ? h("ul", { class: "ofrecido" }, m.ofrece.map((o) => h("li", {}, o))) : null)));
}
async function verCharlaRecepcionista(id) {
  const v = await api("GET", `/api/recepcionista/conversaciones/${id}`);
  abreDialogo(h("div", { class: "dialogo-ancho" }, h("div", { class: "cabecera-dialogo" }, h("div", {}, h("span", { class: "tenue pequeno" }, `${fechaHora(v.empezada_en)}${v.telefono ? ` · desde el ${telefonoSeparado(v.telefono)}` : " · teléfono desconocido"}`), h("h2", {}, "Conversación"))),
    burbujasRecepcionista(v), h("div", { class: "acciones" }, h("button", { type: "button", class: "secundario", onclick: cierraDialogo }, "Cerrar"))));
  document.getElementById("dialogo").scrollTop = 0;
}
async function pintaCharlasRecepcionista(barra) {
  const r = await api("GET", "/api/recepcionista");
  pinta(cabeceraRecepcionista(), barra, r.conversaciones.length ? h("section", { class: "tarjeta" }, h("h2", {}, "Últimas conversaciones"), h("ul", { class: "lista-recados" }, r.conversaciones.map((c) => h("li", {},
    h("button", { type: "button", class: "fila-charla", onclick: intenta(() => verCharlaRecepcionista(c.id)) }, h("strong", {}, c.primero || "No llegó a escribir"), h("span", { class: "tenue pequeno" }, `${fechaHora(c.ultimo_en)} · ${plural(c.mensajes, "mensaje", "mensajes")} · ${c.telefono ? telefonoSeparado(c.telefono) : "teléfono desconocido"}`)),
    c.estado === "persona" ? h("span", { class: "pastilla aviso" }, "Pasó a una persona") : null))))
    : h("div", { class: "tarjeta vacio-grande" }, h("strong", {}, "Ninguna conversación"), h("span", {}, "Pruébalo tú y saldrá aquí.")), avisoSinCanal());
}

// ---------- el simulador ----------
async function pintaProbarRecepcionista(barra) {
  const tel = h("input", { name: "telefono", inputmode: "tel", autocomplete: "off", maxlength: 20, placeholder: "Vacío: un desconocido", value: estado.telefonoPrueba || "" });
  const empezar = h("form", { class: "empieza-charla", onsubmit: intenta(async (ev) => { ev.preventDefault(); estado.telefonoPrueba = tel.value.trim(); estado.charlaPrueba = (await api("POST", "/api/recepcionista/conversaciones", { telefono: estado.telefonoPrueba || null })).id; await pintaRecepcionista(); }) },
    h("label", {}, "¿Desde qué teléfono escribe?", tel), h("button", { type: "submit", class: estado.charlaPrueba ? "secundario" : "" }, estado.charlaPrueba ? "Empezar otra" : "Empezar"));
  const explica = h("p", { class: "tenue pequeno" }, "Con el teléfono de una ficha, el asistente sabe quién es. Sin él, lo tiene que comprobar. ", h("strong", {}, "Las citas que dé, cambie o anule aquí son de verdad en la agenda."));
  let v = null;
  if (estado.charlaPrueba) { try { v = await api("GET", `/api/recepcionista/conversaciones/${estado.charlaPrueba}`); } catch { estado.charlaPrueba = null; } }
  const zona = h("div", { class: "zona-charla" });
  const pintaCharla = (c) => {
    const texto = h("input", { name: "texto", maxlength: 500, autocomplete: "off", placeholder: "Escribe como si fueras un cliente", "aria-label": "Tu mensaje" });
    const manda = async (t) => { if (!t.trim()) return; for (const b of zona.querySelectorAll("button, input")) b.disabled = true; try { pintaCharla(await api("POST", `/api/recepcionista/conversaciones/${c.id}/mensajes`, { texto: t })); } catch (e) { pintaCharla(c); throw e; } };
    const lista = burbujasRecepcionista(c, true);
    zona.replaceChildren(...limpia([h("div", { class: "cabecera-charla" }, h("strong", {}, "Asistente automático"), h("span", { class: "tenue pequeno" }, estado.cat.centro.nombre)), lista,
      c.opciones.length ? h("div", { class: "chips opciones-charla", role: "group", "aria-label": "Respuestas rápidas" }, c.opciones.map((o) => h("button", { type: "button", class: "chip", onclick: intenta(() => manda(o)) }, o))) : null,
      h("form", { class: "escribe-charla", onsubmit: intenta(async (ev) => { ev.preventDefault(); await manda(texto.value); }) }, texto, h("button", { type: "submit" }, "Enviar"))]));
    lista.scrollTop = lista.scrollHeight;
    if (matchMedia("(pointer: fine)").matches) texto.focus({ preventScroll: true });
  };
  pinta(cabeceraRecepcionista(), barra, h("div", { class: "probar-recepcionista" },
    h("section", { class: "tarjeta" }, v ? zona : h("div", { class: "vacio-grande" }, h("strong", {}, "Escríbele como lo haría un cliente"), h("span", {}, "«Quiero cita para el jueves por la tarde», «no puedo ir mañana»…"))),
    h("aside", { class: "tarjeta" }, h("h2", {}, "Probarlo"), empezar, explica, avisoSinCanal(),
      h("h3", {}, "Pruébale también"), h("ul", { class: "efectos" }, ["Pedir la cita de otra persona", "Preguntarle si es un robot", "Contarle algo de salud o una queja", tieneModulo("ordenes") ? "Preguntar por tu coche sin el resguardo" : "Cambiar la cita del sábado al lunes"].map((x) => h("li", {}, x))))));
  if (v) pintaCharla(v);
}

// ---------- ajustes ----------
async function pintaAjustesRecepcionista(barra) {
  const a = await api("GET", "/api/recepcionista/ajustes");
  const n = (clave, etiqueta, nota) => h("label", {}, etiqueta, h("input", { name: clave, type: "number", required: true, min: a.limites[clave][0], max: a.limites[clave][1], value: a[clave] }), h("span", { class: "tenue pequeno" }, nota));
  const cajas = a.servicios.map((s) => [s, interruptor(s.nombre, s.lo_da, null, { disabled: !!s.por_que_no, name: `s${s.id}` })]);
  const form = h("form", { class: "columnas", onsubmit: intenta(async (ev) => {
    ev.preventDefault();
    const datos = Object.fromEntries(Object.keys(a.limites).map((k) => [k, Number(valor(form, k))]));
    datos.sin_servicio = cajas.filter(([, c]) => !c.querySelector("input").checked).map(([s]) => s.id);
    await api("PUT", "/api/recepcionista/ajustes", datos); avisa("Guardado."); await pintaRecepcionista();
  }) },
    h("section", { class: "tarjeta" }, h("h2", {}, "Las citas"), h("div", { class: "campos-recepcionista" },
      n("horas_antes", "Margen para dar una cita (horas)", "No da citas para antes de este tiempo."), n("dias_max", "Hasta cuántos días vista", "Más allá, que llamen."),
      n("horas_cambio", "Margen para cambiar o anular (horas)", "Con menos tiempo, lo decide una persona."), n("dias_guardar", "Días que se guardan las conversaciones", "Después se borran solas. Lo que hizo en la agenda se queda, sin los mensajes. Si al pedir cita contó algo de salud, esa frase sigue en la nota de su cita.")),
      h("div", { class: "acciones" }, h("button", { type: "submit" }, "Guardar"))),
    h("section", { class: "tarjeta" }, h("h2", {}, "Qué citas da solo"), h("p", { class: "tenue pequeno" }, "Las que quites las dará una persona."), h("div", { class: "servicios-recepcionista" }, cajas.map(([s, c]) => h("div", {}, c, s.por_que_no ? h("span", { class: "tenue pequeno" }, s.por_que_no) : null)))));
  pinta(cabeceraRecepcionista(), barra, form);
}
