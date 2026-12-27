// Hostelería: turnos y registro de jornada (HO18 a HO20). Usa las ayudas de app.js, coches.js y hosteleria.js. El equipo
// recibe de la API lo publicado y su propio registro; el borrador, las horas de los demás y las correcciones, no.
"use strict";

const SUB_TURNOS = [["semana", "La semana", null], ["fichar", "Fichar", null], ["horas", "Horas del equipo", true], ["mias", "Mis horas", null], ["ajustes", "Equipo y límites", true]];
async function pintaTurnos() {
  const visibles = SUB_TURNOS.filter(([, , g]) => !g || esGestion());
  if (!visibles.some(([k]) => k === estado.subTurnos)) estado.subTurnos = "semana";
  const barra = pestanasHosteleria(visibles, "subTurnos", pintaTurnos, "Turnos");
  await { semana: pintaSemanaTurnos, fichar: pintaFichar, horas: pintaHorasEquipo, mias: pintaMisHoras, ajustes: pintaAjustesTurnos }[estado.subTurnos](barra);
}
function vaATurnos(sub) { return () => { estado.subTurnos = sub; muestra("turnos"); }; }
function horasMinutos(m) { const a = Math.abs(m), h1 = Math.floor(a / 60), r = a % 60; return `${m < 0 ? "−" : ""}${h1 || !r ? `${h1} h` : ""}${h1 && r ? " " : ""}${r ? `${r} min` : ""}`; }
// Hora en 24 horas sea cual sea el idioma del navegador (el campo del sistema sale en AM/PM en un ordenador en inglés).
function campoHora(nombre, inicial, { paso = 5, etiqueta = "Hora" } = {}) {
  const oculto = h("input", { type: "hidden", name: nombre, value: inicial || "" }), dos = (n) => String(n).padStart(2, "0"), op = (l, v, vacio) => [h("option", { value: "" }, vacio), ...l.map((x) => h("option", { value: x, selected: x === v }, x))];
  const mins = Array.from({ length: 60 / paso }, (_, i) => dos(i * paso)), m0 = (inicial || "").slice(3, 5); if (m0 && !mins.includes(m0)) { mins.push(m0); mins.sort(); }
  const hs = h("select", { "aria-label": `${etiqueta}: hora` }, op(Array.from({ length: 24 }, (_, i) => dos(i)), (inicial || "").slice(0, 2), "--")), ms = h("select", { "aria-label": `${etiqueta}: minutos` }, op(mins, m0, "--"));
  const cambio = () => { if (hs.value && !ms.value) ms.value = "00"; oculto.value = hs.value && ms.value ? `${hs.value}:${ms.value}` : ""; };
  hs.addEventListener("change", cambio); ms.addEventListener("change", cambio);
  return h("span", { class: "hora-24", role: "group", "aria-label": etiqueta }, hs, h("i", {}, ":"), ms, oculto);
}
function leeHora(form, nombre, que) { const v = valor(form, nombre); if (!v) throw new Error(`${que}: pon la hora y los minutos.`); return v; }
function diaTurno(iso) { return new Date(iso + "T12:00").toLocaleDateString("es-ES", { weekday: "short", day: "numeric" }).replace(",", "").replace(".", ""); }
function navegaSemana(clave = "semanaTurnos") {
  const s = estado[clave], mueve = (n) => () => { estado[clave] = n === 0 ? lunesDe(hoyISO()) : sumarDias(s, n); pintaTurnos(); };
  return h("div", { class: "navega-semana" }, h("button", { type: "button", class: "secundario", "aria-label": "Semana anterior", onclick: mueve(-7) }, "‹"), h("strong", {}, `${s === lunesDe(hoyISO()) ? "Esta semana · " : ""}${rangoFechas(s, sumarDias(s, 6))}`), h("button", { type: "button", class: "secundario", "aria-label": "Semana siguiente", onclick: mueve(7) }, "›"),
    s === lunesDe(hoyISO()) ? null : h("button", { type: "button", class: "enlace", onclick: mueve(0) }, "Ir a esta semana"));
}

// ---------- la semana ----------
async function pintaSemanaTurnos(barra) {
  if (!estado.semanaTurnos) estado.semanaTurnos = lunesDe(hoyISO());
  const r = await api("GET", `/api/turnos?semana=${estado.semanaTurnos}`), g = esGestion(), hoyDia = hoyISO();
  const de = (p, d) => r.turnos.filter((t) => t.persona_id === p && t.fecha === d);
  const conAviso = new Set((r.avisos || []).filter((a) => a.clase !== "pausa").map((a) => `${a.persona_id}|${a.fecha}`));
  const chip = (t) => { const cont = [h("strong", {}, `${t.inicio}–${t.fin}`), h("span", {}, t.puesto), t.nota ? h("span", { class: "nota-turno" }, t.nota) : null], clase = `chip-turno ${["cocina", "sala", "barra"].includes(t.puesto.toLowerCase()) ? t.puesto.toLowerCase() : ""}${conAviso.has(`${t.persona_id}|${t.fecha}`) ? " con-aviso" : ""}`;
    return g ? h("button", { type: "button", class: clase, "aria-label": `${t.persona}, ${fecha(t.fecha)}, de ${t.inicio} a ${t.fin}, ${t.puesto}${t.nota ? `. ${t.nota}` : ""}${conAviso.has(`${t.persona_id}|${t.fecha}`) ? ". Con aviso" : ""}`, onclick: () => dialogoTurno(r, t) }, cont) : h("div", { class: clase }, cont); };
  const gente = g ? r.equipo : r.equipo.filter((p) => r.turnos.some((t) => t.persona_id === p.id)).sort((a, b) => (b.id === estado.yo.id) - (a.id === estado.yo.id));
  const tabla = h("div", { class: "tabla-desliza cuadrante-ancho" }, h("table", { class: "cuadrante" }, h("thead", {}, h("tr", {}, h("th", {}, "Quién"), r.dias.map((d) => h("th", { class: d === hoyDia ? "es-hoy" : null }, diaTurno(d))), g ? h("th", { class: "num" }, "Horas") : null)),
    h("tbody", {}, gente.map((p) => h("tr", { class: p.id === estado.yo.id ? "soy-yo" : null }, h("td", {}, h("strong", {}, nombreCorto(p.nombre)), h("span", { class: "tenue pequeno bloque" }, p.puesto || "Sin puesto"), p.activa === false ? h("span", { class: "pastilla mal" }, "Ya no está") : null),
      r.dias.map((d) => h("td", { class: d === hoyDia ? "es-hoy" : null }, de(p.id, d).map(chip), g && p.activa ? h("button", { type: "button", class: "mas-turno", "aria-label": `Poner un turno a ${p.nombre} el ${fecha(d)}`, onclick: () => dialogoTurno(r, null, p.id, d) }, "+") : null)),
      g ? h("td", { class: "num" }, h("strong", {}, horasMinutos(p.minutos)), p.semana_min !== null ? h("span", { class: `pequeno bloque ${p.minutos > p.semana_min ? "texto-aviso" : "tenue"}` }, `de ${horasMinutos(p.semana_min)}`) : null) : null))),
    g ? h("tfoot", {}, h("tr", {}, h("td", {}, "Gente"), r.dias.map((d) => h("td", {}, String(new Set(r.turnos.filter((t) => t.fecha === d).map((t) => t.persona_id)).size))), h("td", {}))) : null));
  const movil = h("div", { class: "cuadrante-movil" }, r.dias.map((d) => { const ts = r.turnos.filter((t) => t.fecha === d); return h("section", { class: `tarjeta${d === hoyDia ? " dia-hoy" : ""}` }, h("div", { class: "titulo-bloque" }, h("h3", {}, fechaLarga(d).replace(/ de \d{4}$/, "")), g ? h("button", { type: "button", class: "enlace", onclick: () => dialogoTurno(r, null, null, d) }, "Añadir") : null),
    ts.length ? h("ul", { class: "lista-recibida" }, ts.map((t) => h("li", { class: t.persona_id === estado.yo.id ? "soy-yo" : null }, h("div", {}, h("strong", {}, nombreCorto(t.persona))), chip(t)))) : h("p", { class: "tenue pequeno" }, "Nadie")); }));
  const serios = g ? r.avisos.filter((a) => a.clase !== "pausa") : [], pausas = g ? r.avisos.filter((a) => a.clase === "pausa") : [];
  const publica = () => {
    if (serios.length) return ventana("Publicar con avisos", null, [h("p", { class: "tenue" }, "Lo que no cuadra queda apuntado con tu motivo. El programa avisa; quien decide y responde eres tú."), h("ul", { class: "efectos" }, serios.map((a) => h("li", {}, a.texto))), h("label", {}, "Por qué lo publicas así", h("input", { name: "motivo", required: true, minlength: 5, maxlength: 300 }))], "Publicar", async (f) => { await api("POST", "/api/turnos/semana/publicar", { semana: r.semana, motivo: valor(f, "motivo"), huella_vista: r.huella }); cierraDialogo(); avisa("Publicado. Ya lo ve el equipo."); await pintaTurnos(); });
    return api("POST", "/api/turnos/semana/publicar", { semana: r.semana, huella_vista: r.huella }).then(async () => { avisa("Publicado. Ya lo ve el equipo."); await pintaTurnos(); }, async (e) => { if (e.cambiado) await pintaTurnos(); throw e; });
  };
  const porPublicar = g && (r.turnos.length || r.publicado) && (!r.publicado || r.cambiado);
  pinta(cabeceraHosteleria("La semana", g ? "Tú lo preparas y, cuando lo publicas, lo ve el equipo." : "Lo último que ha publicado tu encargado.",
    g ? h("button", { type: "button", class: "secundario", onclick: intenta(async () => { const x = await api("POST", "/api/turnos/semana/copiar", { semana: r.semana }); avisa(x.copiados ? `${plural(x.copiados, "turno copiado", "turnos copiados")} de la semana anterior.${x.saltados ? ` ${x.saltados} no, porque esos días ya tenían algo o esa persona ya no está.` : ""}` : "No había nada que copiar, o esos días ya tienen turnos.", !x.copiados); await pintaTurnos(); }) }, "Copiar la anterior") : null,
    r.turnos.length ? h("button", { type: "button", class: "secundario", onclick: () => window.print() }, "Imprimir") : null, porPublicar ? h("button", { type: "button", onclick: intenta(async () => publica()) }, r.publicado ? "Publicar los cambios" : "Publicar") : null), barra, navegaSemana(),
  g && (r.turnos.length || r.publicado) ? h("div", { class: `alerta ${r.publicado && !r.cambiado ? "ok" : ""}` }, !r.publicado ? "Sin publicar: el equipo todavía no ve esta semana." : r.cambiado ? `La has cambiado desde que se publicó el ${fecha(r.publicado.momento)}: el equipo sigue viendo la de antes.` : `Publicada por ${nombreCorto(r.publicado.persona)} el ${fecha(r.publicado.momento)}.`) : null,
  serios.length ? h("section", { class: "tarjeta avisos-turnos" }, h("h2", {}, plural(serios.length, "aviso", "avisos")), h("ul", { class: "efectos" }, serios.map((a) => h("li", {}, a.texto)))) : null,
  r.turnos.length || g ? h("div", { class: "tarjeta tarjeta-cuadrante" }, tabla) : h("div", { class: "tarjeta vacio-grande" }, h("strong", {}, r.publicado ? "Esta semana no trabaja nadie" : "Esta semana todavía no está publicada"), h("span", {}, r.publicado ? "Tu encargado la ha publicado sin turnos." : "Cuando tu encargado la publique, sale aquí.")), r.turnos.length || g ? movil : null,
  pausas.length ? h("details", { class: "tarjeta mas-datos" }, h("summary", {}, `Pausas que tocan (${pausas.length})`), h("ul", { class: "efectos" }, pausas.map((a) => h("li", {}, a.texto)))) : null,
  g ? h("p", { class: "tenue pequeno" }, "Avisa con el Estatuto de los Trabajadores, art. 34.3 y 34.4, y con los límites que hayas puesto. No conoce tu convenio ni los descansos semanales: eso, con tu asesor.") : null);
}
function dialogoTurno(r, t, personaId = null, dia = null) {
  const p0 = t ? t.persona_id : personaId, f0 = t ? t.fecha : dia, ficha = r.equipo.find((x) => x.id === p0);
  const hora = (n, t0, v) => h("div", { class: "campo" }, h("span", { class: "etiqueta-campo" }, t0), campoHora(n, v, { etiqueta: t0 }));
  const persona = h("select", { name: "persona", required: true, onchange: () => { const x = r.equipo.find((y) => y.id === Number(persona.value)); if (x && x.puesto_id) puesto.value = String(x.puesto_id); } }, p0 ? null : h("option", { value: "" }, "Elige…"), r.equipo.filter((x) => x.activa || x.id === p0).map((x) => h("option", { value: x.id, selected: x.id === p0 }, x.nombre)));
  const puesto = h("select", { name: "puesto", required: true }, r.puestos.map((x) => h("option", { value: x.id, selected: x.id === (t ? t.puesto_id : ficha && ficha.puesto_id) }, x.nombre)));
  const tramo2 = h("div", { class: "fila fila-horas", hidden: true }, hora("inicio2", "Vuelve a las"), hora("fin2", "Y sale a las"));
  const partido = interruptor("Turno partido", false, (ev) => { tramo2.hidden = !ev.target.checked; }, { name: "partido" });
  const dias = h("div", { class: "chips", role: "group", "aria-label": "Qué días" }, r.dias.map((d, i) => { const b = h("button", { type: "button", class: `chip${d === f0 ? " activa" : ""}`, "aria-pressed": String(d === f0), "aria-label": fechaLarga(d), "data-dia": d, onclick: () => { const on = b.classList.toggle("activa"); b.setAttribute("aria-pressed", String(on)); } }, `${DIAS_CORTOS[i]} ${Number(d.slice(8))}`); return b; }));
  const cuerpo = (form, d, a, b) => ({ persona_id: Number(persona.value), fecha: d, inicio: leeHora(form, a, a === "inicio" ? "Entra" : "Vuelve"), fin: leeHora(form, b, "Sale"), puesto_id: Number(puesto.value), nota: valor(form, "nota") || null });
  const form = ventana(t ? "Cambiar el turno" : "Poner un turno", t ? fechaLarga(t.fecha) : null, [h("div", { class: "fila" }, h("label", {}, "Quién", persona), h("label", {}, "Dónde", puesto)), t ? null : [h("span", { class: "etiqueta-campo" }, "Qué días"), dias],
    h("div", { class: "fila fila-horas" }, hora("inicio", "Entra a las", t && t.inicio), hora("fin", "Sale a las", t && t.fin)), h("p", { class: "tenue pequeno" }, "Si sale antes de la hora de entrar, es que acaba al día siguiente."), t ? null : partido, t ? null : tramo2, h("label", {}, "Nota (opcional)", h("input", { name: "nota", maxlength: 120, value: t && t.nota || "" })),
    t ? h("button", { type: "button", class: "secundario peligro-suave", onclick: intenta(async () => { await api("DELETE", `/api/turnos/turno/${t.id}?huella_vista=${t.huella}`); cierraDialogo(); await pintaTurnos(); }) }, "Quitar este turno") : null], "Guardar", async (f) => {
    if (t) await api("PUT", `/api/turnos/turno/${t.id}`, { ...cuerpo(f, t.fecha, "inicio", "fin"), huella_vista: t.huella });
    else {
      const elegidos = [...dias.querySelectorAll(".activa")].map((b) => b.dataset.dia), malos = []; let puestos = 0;
      if (partido.querySelector("input").checked) { leeHora(f, "inicio2", "Vuelve"); leeHora(f, "fin2", "Y sale"); }
      leeHora(f, "inicio", "Entra"); leeHora(f, "fin", "Sale");
      if (!elegidos.length) throw new Error("Elige al menos un día.");
      for (const d of elegidos) for (const [a, b] of partido.querySelector("input").checked ? [["inicio", "fin"], ["inicio2", "fin2"]] : [["inicio", "fin"]]) {
        try { await api("POST", "/api/turnos", cuerpo(f, d, a, b)); puestos += 1; } catch (e) { malos.push(`${diaTurno(d)}: ${e.message}`); }
      }
      if (!puestos) throw new Error(malos[0]);
      if (malos.length) avisa(`${plural(puestos, "turno puesto", "turnos puestos")}. Falta ${malos.join(" ")}`, true);
    }
    cierraDialogo(); await pintaTurnos();
  });
  return form;
}

// ---------- fichar ----------
const BOTON_FICHAR = { entrada: "Entrar", pausa: "Empezar una pausa", vuelta: "Volver de la pausa", salida: "Salir" };
async function pintaFichar(barra) {
  const r = await api("GET", "/api/turnos/fichar");
  const reloj = h("p", { class: "reloj-fichar", "aria-live": "off" }), pone = () => { reloj.textContent = new Date().toLocaleTimeString("es-ES", { hour: "2-digit", minute: "2-digit" }); };
  pone(); estado.relojesId.push(setInterval(pone, 5000));
  pinta(cabeceraHosteleria("Fichar", "Toca tu nombre y pon tu PIN. Vale la hora de este ordenador."), barra, reloj,
    h("div", { class: "rejilla-fichar" }, r.equipo.map((p) => h("button", { type: "button", class: "secundario", onclick: () => dialogoFichar(p) }, h("strong", {}, p.nombre), h("span", { class: "tenue pequeno" }, p.puesto || "")))));
}
function dialogoFichar(p) {
  const pin = h("input", { type: "password", inputmode: "numeric", autocomplete: "off", maxlength: 8, required: true, name: "pin", "aria-label": `PIN de ${p.nombre}` });
  const manda = async (tipo) => api("POST", "/api/turnos/fichar", { persona_id: p.id, pin: pin.value, tipo });
  const form = h("form", { class: "form-fichar" }, h("div", { class: "cabecera-dialogo" }, h("h2", {}, p.nombre)), h("label", {}, "Tu PIN", pin), botonesDialogo("Seguir"));
  form.addEventListener("submit", intenta(async (ev) => {
    ev.preventDefault();
    let s;
    try { s = await manda(null); } catch (e) { pin.value = ""; pin.focus(); throw e; }
    const olvido = s.estado !== "fuera" && s.puede.includes("entrada");
    abreDialogo(h("div", { class: "form-fichar" }, h("div", { class: "cabecera-dialogo" }, h("h2", {}, p.nombre)), h("p", {}, s.estado === "fuera" ? "Estás fuera." : s.estado === "pausa" ? `En pausa desde las ${horaDe(s.desde)}.` : `Dentro desde las ${horaDe(s.entro)}${s.entro.slice(0, 10) === hoyISO() ? "" : ` del ${fecha(s.entro.slice(0, 10))}`}.`),
      olvido ? h("p", { class: "alerta" }, "Llevas muchas horas dentro. Si se te olvidó fichar al salir, ficha ahora la entrada y pide la corrección en «Mis horas».") : null,
      h("div", { class: "botones-fichar" }, s.puede.map((t) => h("button", { type: "button", class: t === "pausa" || (olvido && t !== "entrada") ? "secundario" : null, onclick: intenta(async () => { const x = await manda(t); cierraDialogo(); avisa(`${nombreCorto(p.nombre)}: ${{ entrada: "entrada", pausa: "pausa", vuelta: "vuelta", salida: "salida" }[t]} a las ${horaDe(x.desde)}.`); }) }, BOTON_FICHAR[t]))), h("div", { class: "acciones" }, h("button", { type: "button", class: "secundario", onclick: cierraDialogo }, "Cancelar"))));
  }));
  abreDialogo(form); pin.focus();
}

// ---------- registro de una persona ----------
const HORA_REPETIDA = "Esa noche se atrasó el reloj y la hora de 2:00 a 2:59 pasó dos veces: puede faltar una hora. Compruébalo con la persona.";
const SIN_VUELTA = "Quien salió sin fichar la vuelta de la pausa lleva todo ese rato contado como pausa. Si no fue así, falta apuntar la vuelta.";
const TIPO_FICHAJE = { entrada: "Entrada", pausa: "Pausa", vuelta: "Vuelta", salida: "Salida" };
function horaRegistro(iso, dia) { return iso ? `${horaDe(iso)}${iso.slice(0, 10) === dia ? "" : ` (${fecha(iso).slice(0, 5)})`}` : "—"; }
function tablaRegistro(r, abre) {
  if (!r.jornadas.length) return h("p", { class: "tenue" }, "Nada fichado en estos días.");
  return h("div", {}, r.jornadas.some((j) => j.hora_repetida) ? h("p", { class: "alerta" }, HORA_REPETIDA) : null, r.jornadas.some((j) => j.sin_vuelta) ? h("p", { class: "alerta" }, SIN_VUELTA) : null, h("div", { class: "tabla-desliza" }, h("table", { class: `tabla-registro${abre ? " tabla-tickets" : ""}` }, h("thead", {}, h("tr", {}, h("th", {}, "Día"), h("th", {}, "Entrada"), h("th", {}, "Salida"), h("th", { class: "num" }, "Pausas"), h("th", { class: "num" }, "Horas"))),
    h("tbody", {}, r.jornadas.map((j) => { const c = [h("td", {}, diaTurno(j.fecha)), h("td", {}, horaRegistro(j.entrada, j.fecha)), h("td", {}, j.falta === "Falta la salida" ? h("span", { class: "pastilla mal" }, "Falta") : j.abierta ? h("span", { class: "pastilla conf" }, "Dentro") : horaRegistro(j.salida, j.fecha)), h("td", { class: "num sin-partir" }, j.pausa_min ? j.sin_vuelta ? h("span", { class: "pastilla aviso" }, `${j.pausa_min} min`) : `${j.pausa_min} min` : ""), h("td", { class: "num sin-partir" }, j.minutos === null ? "" : horasMinutos(j.minutos))]; return abre ? filaClicable({}, () => abre(j.fecha), ...c) : h("tr", {}, c); })))));
}
function textoCorreccion(c) {
  return c.quita ? `${TIPO_FICHAJE[c.tipo]} del ${fecha(c.antes)}, sin efecto` : c.antes ? `${TIPO_FICHAJE[c.tipo]}: de ${fecha(c.antes)} a ${horaRegistro(c.momento, c.antes.slice(0, 10))}` : `${TIPO_FICHAJE[c.tipo]} que faltaba: ${fecha(c.momento)}`;
}
function listaCorrecciones(r, contesta) {
  if (!r.correcciones.length) return null;
  return h("section", { class: "seccion-dialogo" }, h("h3", {}, "Correcciones"), h("div", { class: "lista-hoy" }, r.correcciones.map((c) => h("div", { class: "aviso-hoy" }, h("div", {}, h("strong", {}, textoCorreccion(c)), h("span", { class: "tenue" }, `${c.motivo} · ${nombreCorto(c.quien)}, ${fecha(c.apuntado_en)}`), c.conforme === false ? h("span", { class: "pequeno" }, `No está de acuerdo: ${c.respuesta}`) : null,
    c.conforme === null && contesta ? h("span", { class: "botones-partida" }, h("button", { type: "button", class: "secundario", onclick: intenta(async () => { await api("POST", `/api/turnos/correcciones/${c.id}/visto`, { conforme: true }); avisa("Apuntado."); await pintaTurnos(); }) }, "De acuerdo"), h("button", { type: "button", class: "secundario", onclick: () => ventana("No estoy de acuerdo", textoCorreccion(c), [h("label", {}, "Qué no te cuadra", h("input", { name: "nota", required: true, minlength: 3, maxlength: 300 }))], "Enviar", async (f) => { await api("POST", `/api/turnos/correcciones/${c.id}/visto`, { conforme: false, nota: valor(f, "nota") }); cierraDialogo(); await pintaTurnos(); }) }, "No estoy de acuerdo")) : null),
    c.conforme === null ? contesta ? null : h("span", { class: "pastilla gris empuja" }, "Sin contestar") : h("span", { class: `pastilla ${c.conforme ? "ok" : "mal"} empuja` }, c.conforme ? "De acuerdo" : "No de acuerdo")))));
}
function documentoRegistro(r) {
  return h("article", { class: "documento-factura documento-carpeta" }, h("div", { class: "cabecera-doc" }, h("div", { class: "emisor" }, h("strong", {}, r.centro), r.nif ? h("span", {}, `NIF ${r.nif}`) : null, h("span", {}, "Registro de jornada")), h("div", { class: "titulo-factura" }, h("strong", {}, r.persona), h("span", {}, rangoFechas(r.desde, r.hasta)))),
    tablaRegistro(r), h("p", {}, h("strong", {}, `${horasMinutos(r.minutos)} sin contar pausas`), ` · ${horasMinutos(r.pausa_min)} de pausas.${r.sin_cerrar ? ` ${plural(r.sin_cerrar, "jornada", "jornadas")} con un fichaje que falta.` : ""}`),
    r.correcciones.length ? [h("h3", {}, "Correcciones"), h("ul", { class: "efectos" }, r.correcciones.map((c) => h("li", {}, `${textoCorreccion(c)}. ${c.motivo}. ${c.quien}, ${fecha(c.apuntado_en)}. ${c.conforme === null ? "La persona no ha contestado." : c.conforme ? "La persona está de acuerdo." : `La persona no está de acuerdo: ${c.respuesta}.`}`)))] : null,
    h("p", { class: "tenue pequeno" }, `Hecho el ${fecha(r.hecho_en)}. Huella de estos datos: ${r.huella}. Si las pausas cuentan o no como trabajo lo dice el convenio: aquí van aparte.`));
}
async function descargaRegistro(consulta) {
  const resp = await fetch(`/api/turnos/registro.csv?${consulta}`, { headers: { Authorization: "Bearer " + estado.token } });
  if (!resp.ok) { let m = "No se ha podido descargar."; try { m = (await resp.json()).detalle || m; } catch { /* nada */ } throw new Error(m); }
  const n = (resp.headers.get("Content-Disposition") || "").match(/filename="([^"]+)"/), url = URL.createObjectURL(await resp.blob());
  const a = h("a", { href: url, download: n ? n[1] : "registro-de-jornada.csv" }); document.body.append(a); a.click(); a.remove(); setTimeout(() => URL.revokeObjectURL(url), 10000);
}
async function pintaMisHoras(barra) {
  const hoyDia = hoyISO(), p = estado.mesHoras || (estado.mesHoras = hoyDia.slice(0, 7));
  const fin = new Date(Number(p.slice(0, 4)), Number(p.slice(5)), 0).getDate(), desde = `${p}-01`, hasta = `${p}-${fin}`;
  const r = await api("GET", `/api/turnos/registro?desde=${desde}&hasta=${hasta}`);
  const mueve = (n) => () => { const d = new Date(Number(p.slice(0, 4)), Number(p.slice(5)) - 1 + n, 15); estado.mesHoras = `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}`; pintaTurnos(); };
  const pide = () => ventana("Pedir una corrección", null, [h("p", { class: "tenue" }, "Lo fichado no se borra. Tu encargado verá esto y, si toca, lo corrige; tú dirás si estás de acuerdo."), campoDia("fecha", "Qué día", hoyDia), h("label", {}, "Qué pasó", h("textarea", { name: "texto", required: true, minlength: 5, maxlength: 300, rows: 3, placeholder: "Se me olvidó fichar al salir. Me fui a las 23:40." }))], "Enviar", async (f) => { await api("POST", "/api/turnos/peticiones", { fecha: valor(f, "fecha"), texto: valor(f, "texto") }); cierraDialogo(); avisa("Enviado a tu encargado."); await pintaTurnos(); });
  pinta(cabeceraHosteleria("Mis horas", "Tu registro de jornada. Es tuyo: puedes verlo y llevártelo cuando quieras.", h("button", { type: "button", class: "secundario", onclick: pide }, "Pedir una corrección"), h("button", { type: "button", class: "secundario", onclick: intenta(() => descargaRegistro(`desde=${desde}&hasta=${hasta}`)) }, "Descargar"), h("button", { type: "button", onclick: () => imprimeDocumento(documentoRegistro(r)) }, "Ver e imprimir")), barra,
    h("div", { class: "navega-semana" }, h("button", { type: "button", class: "secundario", "aria-label": "Mes anterior", onclick: mueve(-1) }, "‹"), h("strong", {}, `${mayus(MESES[Number(p.slice(5)) - 1])} de ${p.slice(0, 4)}`), h("button", { type: "button", class: "secundario", "aria-label": "Mes siguiente", onclick: mueve(1) }, "›")),
    h("div", { class: "kpis" }, kpiFijo("Horas", horasMinutos(r.minutos), "Sin contar las pausas"), kpiFijo("Pausas", horasMinutos(r.pausa_min), "Si cuentan o no, lo dice tu convenio"), kpiFijo("Sin cerrar", String(r.sin_cerrar), r.sin_cerrar ? "Falta un fichaje: pide la corrección" : "Todo fichado", r.sin_cerrar ? "kpi-aviso" : "")),
    h("div", { class: "columnas" }, h("section", { class: "tarjeta" }, h("h2", {}, "Día a día"), tablaRegistro(r)), h("div", { class: "pila" }, r.correcciones.length ? h("div", { class: "tarjeta" }, listaCorrecciones(r, true)) : null,
      r.peticiones.length ? h("section", { class: "tarjeta" }, h("h2", {}, "Lo que has pedido"), h("div", { class: "lista-hoy" }, r.peticiones.map((q) => h("div", { class: "aviso-hoy" }, h("div", {}, h("strong", {}, `Del ${fecha(q.fecha)}`), h("span", { class: "tenue" }, q.texto), q.respuesta ? h("span", { class: "pequeno" }, `${nombreCorto(q.responde)}: ${q.respuesta}`) : null), q.respuesta ? null : h("span", { class: "pastilla gris empuja" }, "Sin contestar"))))) : null)));
}

// ---------- horas del equipo ----------
async function pintaHorasEquipo(barra) {
  if (!estado.semanaHoras) estado.semanaHoras = lunesDe(hoyISO());
  const [r, q] = await Promise.all([api("GET", `/api/turnos/horas?semana=${estado.semanaHoras}`), api("GET", "/api/turnos/peticiones")]);
  const abiertas = q.peticiones.filter((x) => !x.respuesta), senal = (p) => p.dias.flatMap((d) => [d.falta ? [`${diaTurno(d.fecha)}: ${d.falta.toLowerCase()}`, "mal"] : null, d.sin_vuelta ? [`${diaTurno(d.fecha)}: no fichó la vuelta de la pausa`, "aviso"] : null, d.no_ficho ? [`${diaTurno(d.fecha)}: no fichó`, "mal"] : null, d.sin_turno ? [`${diaTurno(d.fecha)}: sin turno`, "gris"] : null, d.tarde_min ? [`${diaTurno(d.fecha)}: ${d.tarde_min} min tarde`, "aviso"] : null].filter(Boolean));
  const baja = () => { const hoyDia = hoyISO(), form = ventana("Descargar el registro", null, [h("p", { class: "tenue" }, "Una hoja con las jornadas de todos, las correcciones y lo que dijo cada persona. Es lo que pide la Inspección: el registro se guarda cuatro años (ET, art. 34.9) y el programa no borra nada."), h("div", { class: "fila" }, campoDia("desde", "Desde", `${hoyDia.slice(0, 8)}01`), campoDia("hasta", "Hasta", hoyDia)), h("label", {}, "De quién", h("select", { name: "quien" }, h("option", { value: "" }, "De todo el equipo"), r.personas.map((p) => h("option", { value: p.id }, p.nombre))))], "Descargar", async () => { const v = valor(form, "quien"); await descargaRegistro(`desde=${valor(form, "desde")}&hasta=${valor(form, "hasta")}&${v ? `persona_id=${v}` : "todos=true"}`); cierraDialogo(); avisa("Descargado. Lleva datos personales: guárdalo en un sitio seguro."); }); };
  pinta(cabeceraHosteleria("Horas del equipo", "Lo previsto frente a lo fichado. No calcula nóminas ni dice qué son horas extra.", h("button", { type: "button", onclick: baja }, "Descargar el registro")), barra,
    abiertas.length ? h("section", { class: "tarjeta" }, h("h2", {}, "Piden una corrección"), h("div", { class: "lista-hoy" }, abiertas.map((x) => h("div", { class: "aviso-hoy partida" }, h("div", {}, h("strong", {}, `${x.persona}, del ${fecha(x.fecha)}`), h("span", { class: "tenue" }, x.texto)), h("span", { class: "botones-partida" }, h("button", { type: "button", class: "secundario", onclick: intenta(() => dialogoDiaFichajes(x.persona_id, x.persona, x.fecha)) }, "Ver ese día"),
      h("button", { type: "button", class: "secundario", onclick: () => ventana(`Contestar a ${nombreCorto(x.persona)}`, x.texto, [h("label", {}, "Qué has hecho", h("input", { name: "texto", required: true, minlength: 3, maxlength: 300 }))], "Contestar", async (f) => { await api("POST", `/api/turnos/peticiones/${x.id}/contestar`, { texto: valor(f, "texto") }); cierraDialogo(); await pintaTurnos(); }) }, "Contestar")))))) : null,
    navegaSemana("semanaHoras"), r.publicado ? null : h("div", { class: "alerta" }, "Esa semana no se publicó: no hay previsto con que comparar."),
    h("div", { class: "tarjeta" }, h("div", { class: "tabla-desliza" }, h("table", { class: "tabla-tickets" }, h("thead", {}, h("tr", {}, h("th", {}, "Quién"), h("th", { class: "num" }, "Previsto"), h("th", { class: "num" }, "Hecho"), h("th", { class: "num" }, "Diferencia"), h("th", {}, "Qué mirar"))), h("tbody", {}, r.personas.map((p) => { const dif = p.hecho_min - p.previsto_ya_min, en = p.previsto_ya_min !== p.previsto_min; return filaClicable({}, intenta(() => verRegistro(p.id, r.dias[0], r.dias[6])), h("td", {}, h("strong", {}, p.nombre), h("span", { class: "tenue pequeno bloque" }, [p.puesto, p.semana_min !== null ? `contrato de ${horasMinutos(p.semana_min)}` : null].filter(Boolean).join(" · "))),
      h("td", { class: "num" }, horasMinutos(p.previsto_ya_min), en ? h("span", { class: "tenue pequeno bloque" }, `hasta ahora, de ${horasMinutos(p.previsto_min)}`) : null), h("td", { class: "num" }, horasMinutos(p.hecho_min)), h("td", { class: "num" }, r.publicado ? h("span", { class: Math.abs(dif) > 60 ? "texto-aviso" : null }, `${dif > 0 ? "+" : ""}${horasMinutos(dif)}`) : ""), h("td", {}, h("span", { class: "alergenos" }, senal(p).map(([t, c]) => h("span", { class: `pastilla ${c}` }, t))))); }))))),
    h("p", { class: "tenue pequeno" }, "La jornada que está en marcha no suma hasta que se ficha la salida. Las pausas van aparte: si cuentan como trabajo lo dice tu convenio."));
}
async function verRegistro(id, desde, hasta) {
  const r = await api("GET", `/api/turnos/registro?persona_id=${id}&desde=${desde}&hasta=${hasta}`), abre = r.puede_corregir ? (d) => intenta(() => dialogoDiaFichajes(id, r.persona, d))() : null;
  abreDialogo(h("div", { class: "dialogo-ancho" }, h("div", { class: "cabecera-dialogo" }, h("div", {}, h("span", { class: "tenue pequeno" }, rangoFechas(desde, hasta)), h("h2", {}, r.persona))), tablaRegistro(r, abre), abre ? h("p", { class: "tenue pequeno" }, "Toca un día para corregirlo.") : h("p", { class: "tenue pequeno" }, "Tu propio registro lo corrige el dueño."), listaCorrecciones(r, false),
    h("div", { class: "acciones" }, abre ? h("button", { type: "button", class: "secundario", onclick: () => dialogoCorregir(id, r.persona, null, hasta > hoyISO() ? hoyISO() : hasta) }, "Añadir un fichaje que falta") : null, h("button", { type: "button", class: "secundario", onclick: () => imprimeDocumento(documentoRegistro(r)) }, "Ver e imprimir"), h("button", { type: "button", onclick: cierraDialogo }, "Cerrar"))));
  document.getElementById("dialogo").scrollTop = 0;
}
async function dialogoDiaFichajes(id, nombre, dia) {
  const r = await api("GET", `/api/turnos/fichajes?persona_id=${id}&fecha=${dia}`);
  abreDialogo(h("div", {}, h("div", { class: "cabecera-dialogo" }, h("div", {}, h("span", { class: "tenue pequeno" }, fechaLarga(dia)), h("h2", {}, nombre))), r.fichajes.length ? h("ul", { class: "lista-recibida" }, r.fichajes.map((f) => h("li", {}, h("div", {}, h("strong", {}, `${TIPO_FICHAJE[f.tipo]}, ${horaRegistro(f.momento, dia)}`), f.motivo ? h("span", { class: "tenue pequeno" }, `Corregido: ${f.motivo}`) : null), h("button", { type: "button", class: "enlace", onclick: () => dialogoCorregir(id, nombre, f, dia) }, "Corregir")))) : h("p", { class: "tenue" }, "Ese día no hay nada fichado."),
    h("div", { class: "acciones" }, h("button", { type: "button", class: "secundario", onclick: cierraDialogo }, "Cerrar"), h("button", { type: "button", onclick: () => dialogoCorregir(id, nombre, null, dia) }, "Añadir uno que falta"))));
}
function dialogoCorregir(id, nombre, f, dia) {
  const cambia = h("div", {}, h("div", { class: "fila" }, campoDia("fecha", "Día", f ? f.momento.slice(0, 10) : dia), h("div", { class: "campo" }, h("span", { class: "etiqueta-campo" }, "Hora"), campoHora("hora", f ? horaDe(f.momento) : "", { paso: 1 }))));
  const quita = f ? interruptor("No tenía que estar: quitarlo", false, (ev) => { cambia.hidden = ev.target.checked; }) : null;
  ventana(f ? `Corregir: ${TIPO_FICHAJE[f.tipo].toLowerCase()} de las ${horaDe(f.momento)}` : "Añadir un fichaje que falta", nombre, [f ? null : desplegable("tipo", "Qué falta", TIPO_FICHAJE, "salida"), cambia, h("p", { class: "tenue pequeno" }, "Si fue pasada la medianoche, pon el día siguiente."), quita, h("label", {}, "Por qué", h("input", { name: "motivo", required: true, minlength: 5, maxlength: 200 })), h("p", { class: "tenue pequeno" }, `Lo de antes no se borra. ${nombreCorto(nombre)} verá la corrección y dirá si está de acuerdo.`)], "Guardar la corrección", async (form) => {
    const fuera = quita && quita.querySelector("input").checked;
    await api("POST", "/api/turnos/correcciones", { motivo: valor(form, "motivo"), persona_id: id, fichaje_id: f ? f.id : null, tipo: f ? f.tipo : valor(form, "tipo"), momento: fuera ? null : `${valor(form, "fecha")}T${leeHora(form, "hora", "Hora")}:00`, quitar: !!fuera });
    cierraDialogo(); avisa("Corregido, y queda escrito lo que había."); await pintaTurnos();
  });
}

// ---------- equipo y límites ----------
async function pintaAjustesTurnos(barra) {
  const r = await api("GET", "/api/turnos"), a = r.ajustes;
  const persona = (p) => ventana(p.nombre, null, [desplegable("puesto", "Dónde trabaja casi siempre", Object.fromEntries(r.puestos.map((x) => [x.id, x.nombre])), String(p.puesto_id || ""), { vacio: "Sin decir" }), h("label", {}, "Horas de contrato a la semana", h("input", { name: "horas", inputmode: "decimal", value: p.semana_min === null ? "" : String(p.semana_min / 60).replace(".", ",") })), interruptor("Tiene menos de 18 años", p.menor, null, { name: "menor" }), h("p", { class: "tenue pequeno" }, "Con menos de 18, avisa a las ocho horas al día y a las cuatro y media seguidas (ET, art. 34.3 y 34.4).")], "Guardar", async (f) => {
    const t = valor(f, "horas"), n = t ? Number(t.replace(",", ".")) : null;
    if (n !== null && (!Number.isFinite(n) || n < 0 || n > 60)) throw new Error("Las horas de contrato, entre 0 y 60.");
    await api("PUT", `/api/turnos/personas/${p.id}`, { puesto_id: valor(f, "puesto") ? Number(valor(f, "puesto")) : null, semana_min: n === null ? null : Math.round(n * 60), menor: f.elements.menor.checked }); cierraDialogo(); avisa("Guardado."); await pintaTurnos();
  });
  const limites = () => ventana("Límites del local", null, [h("div", { class: "fila" }, h("label", {}, "Máximo al día (horas)", h("input", { name: "dia", inputmode: "decimal", required: true, value: String(a.max_dia_min / 60).replace(".", ",") })), h("label", {}, "Descanso entre jornadas (horas)", h("input", { name: "descanso", inputmode: "decimal", required: true, value: String(a.descanso_min / 60).replace(".", ",") }))), h("label", {}, "Qué convenio o acuerdo lo dice", h("input", { name: "convenio", maxlength: 200, value: a.convenio || "" })), h("p", { class: "tenue pequeno" }, "La ley pone nueve horas al día, salvo convenio o acuerdo, y doce de descanso (ET, art. 34.3). Más de nueve, solo diciendo quién lo permite. Confírmalo con tu asesor.")], "Guardar", async (f) => {
    const m = (n) => { const x = Number(valor(f, n).replace(",", ".")); if (!Number.isFinite(x)) throw new Error("Escribe las horas con un número."); return Math.round(x * 60); };
    await api("PUT", "/api/turnos/ajustes", { max_dia_min: m("dia"), descanso_min: m("descanso"), convenio: valor(f, "convenio") || null }); cierraDialogo(); avisa("Guardado."); await pintaTurnos();
  });
  pinta(cabeceraHosteleria("Equipo y límites", "Con esto avisa el cuadrante."), barra, h("div", { class: "columnas" },
    h("section", { class: "tarjeta" }, h("h2", {}, "Equipo"), h("table", { class: "tabla-tickets" }, h("thead", {}, h("tr", {}, h("th", {}, "Quién"), h("th", {}, "Puesto"), h("th", { class: "num" }, "Contrato"))), h("tbody", {}, r.equipo.filter((p) => p.activa).map((p) => filaClicable({}, () => persona(p), h("td", {}, h("strong", {}, p.nombre), p.menor ? h("span", { class: "pastilla aviso" }, "Menor de 18") : null), h("td", {}, p.puesto || h("span", { class: "tenue" }, "Sin decir")), h("td", { class: "num" }, p.semana_min === null ? h("span", { class: "tenue" }, "Sin decir") : horasMinutos(p.semana_min))))))),
    h("section", { class: "tarjeta" }, h("div", { class: "titulo-bloque" }, h("h2", {}, "Límites"), esDireccion() ? h("button", { type: "button", class: "secundario", onclick: limites }, "Cambiar") : null), h("ul", { class: "efectos" }, h("li", {}, `${horasMinutos(a.max_dia_min)} al día como máximo`), h("li", {}, `${horasMinutos(a.descanso_min)} entre una jornada y la siguiente`), h("li", {}, "Con menos de 18 años, 8 h al día")), h("p", { class: "tenue pequeno" }, a.convenio ? `Según: ${a.convenio}` : "Son los del Estatuto de los Trabajadores, art. 34.3."))));
}
