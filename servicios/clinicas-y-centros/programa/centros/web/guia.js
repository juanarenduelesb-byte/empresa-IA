// Guía dentro del programa (N4, 27/12/2026): lo que se busca el primer día en un bar, una peluquería y un taller. Usa las
// ayudas de app.js. Es texto fijo: no guarda nada ni pide nada al servidor. Lo que va entre «» es lo que pone en la
// pantalla, y «Abrir» lleva a ese sitio: `tests/centros/test_guia_n4.py` falla si una pantalla cambia de nombre.
//   [título, texto, a dónde lleva («vista/pestaña») o null, quién lo ve: d dirección, r recepción, e equipo]
"use strict";

const SUB_VISTA = { gestion: "pestanaGestion", caja: "pestanaCaja", taller: "subTaller", sala: "subSala", carta: "subCarta", cocina: "subCocina", almacen: "subAlmacen", turnos: "subTurnos" };

const GUIA_COPIAS = ["Haz la primera copia e imprime la clave", "En «Carpeta de las copias» elige una que esté también fuera de este ordenador, como la de Google Drive u OneDrive. Después, «Hacer una copia ahora» y «Ver e imprimir la clave»: guarda ese papel en otro sitio, porque sin la clave no se abren.", "gestion/copias"];
const GUIA_TABLETS = ["Pon las tablets", "Se marca en la ventana pequeña del ordenador y se entra apuntando con la cámara a un código.", "gestion/tablets"];
const GUIA_ARCHIVO = "Vale un Excel o un CSV. Ves qué entra antes de guardar, y luego se puede «Deshacer».";

const GUIA = {
  hosteleria: {
    empezar: [
      ["Da de alta al equipo", "Cada persona con su PIN, en «Añadir persona». Pon al menos dos con el rol «Dueño»: si solo hay una y olvida su PIN, nadie puede darle otro.", "gestion/equipo"],
      ["Trae la carta y los ingredientes", `Son dos archivos. ${GUIA_ARCHIVO}`, "gestion/importar"],
      ["Di qué alérgenos lleva cada ingrediente", "Con la etiqueta delante. Lo que no se ha mirado sale «Sin revisar», y en sala pone «Preguntar en cocina».", "carta/ingredientes"],
      ["Pon la receta a cada plato", "De ahí salen sus alérgenos y su coste. Al terminar, marca «En la carta». Empieza por los diez que más se piden.", "carta/platos"],
      ["Di qué IVA llevan los precios", "En «IVA y margen». Sin eso no sale lo que deja cada plato. El tipo te lo confirma tu asesor.", "carta/platos"],
      ["Haz el plan de cocina", "Las cámaras con su límite y las zonas que se limpian. Lo firma quien responda de ello, en «Firmar el plan».", "cocina/plan"],
      ["Pon las mesas", "«Nueva zona» (comedor, terraza, barra) y, dentro, sus mesas.", "sala/local"],
      ["Di dónde trabaja cada uno", "Su puesto y sus horas de contrato. Con eso avisa el cuadrante.", "turnos/ajustes"],
      GUIA_COPIAS, GUIA_TABLETS,
    ],
    dia: [
      ["Una mesa avisa de una alergia", "Marca lo que no puede tomar y sale la carta, plato por plato. Si la alergia es grave, confírmalo siempre con cocina.", "carta/mesa", "dre"],
      ["Apuntar las temperaturas", "Escribe los grados de cada cámara. Si está fuera de su límite, te pide qué has hecho.", "cocina/ronda", "dre"],
      ["Enfriar o recalentar una olla", "Empieza la cuenta al sacarla del fuego: el programa dice cuánto tiempo queda.", "cocina/procesos", "dre"],
      ["Ha llegado un pedido", "«Ha llegado», y pon la temperatura, el lote y la fecha. Si no estaba pedido, «Ha llegado algo sin pedido».", "almacen/recibir", "dre"],
      ["Se ha tirado algo", "Di qué, cuánto y por qué. Si no se apunta, luego sale como «Sin explicar».", "almacen/mermas", "dre"],
      ["Apuntar una reserva", "«Nueva reserva»: con la hora y cuántos son, te dice dónde caben. Las alergias, en la misma ventana.", "sala/reservas", "dre"],
      ["Fichar", "Toca tu nombre y pon tu PIN, al entrar y al salir.", "turnos/fichar", "dre"],
      ["Me equivoqué al fichar", "«Pedir una corrección». Queda apuntado quién la pide y quién la contesta.", "turnos/mias", "dre"],
      ["Qué hay que pedir", "Sale lo que baja del mínimo. «Preparar este pedido» lo deja escrito; mandarlo, lo mandas tú.", "almacen/pedidos", "dr"],
      ["Hacer los turnos", "Toca un hueco de la semana. El equipo no los ve hasta que los publicas.", "turnos/semana", "dr"],
      ["Traer las ventas del TPV", "Saca el archivo de cierre de tu TPV y elígelo en «Traer ventas».", "almacen/ventas", "dr"],
      ["Viene una inspección", "«Ver e imprimir la carpeta»: temperaturas, limpieza y género recibido, entre las fechas que pidan.", "cocina/carpeta", "dre"],
    ],
    no: ["No cobra ni factura: eso sigue en tu TPV, y no se conecta solo con él.", "No hay reservas por internet.", "No manda mensajes ni pedidos: los deja escritos y los mandas tú.", "No hace nóminas ni conoce tu convenio.", "No dice si el local cumple: el plan es tuyo y lo firma quien responda de él."],
  },
  peluqueria: {
    empezar: [
      ["Da de alta al equipo", "Cada persona con su PIN y su comisión, en «Añadir persona». Pon al menos dos con el rol «Dirección»: si solo hay una y olvida su PIN, nadie puede darle otro.", "gestion/equipo"],
      ["Trae la tarifa y, después, la clientela", `En ese orden, en dos archivos. ${GUIA_ARCHIVO}`, "gestion/importar"],
      ["Repasa los precios", "Los que ponen «Precio de ejemplo» son inventados: toca cada uno y pon el tuyo.", "gestion/servicios"],
      ["Mira el horario y los festivos", "Fuera de ese horario no se pueden dar citas. Las vacaciones de cada uno van en el mismo sitio.", "gestion/horario"],
      ["Decide qué avisos quieres", "Recordatorio de cita, cumpleaños, reseña. El programa los escribe y los mandas tú.", "gestion/avisos"],
      GUIA_COPIAS, GUIA_TABLETS,
    ],
    dia: [
      ["Dar una cita", "Toca un hueco o pulsa «Nueva cita». Si no sabes cuándo cabe, «Buscar hueco».", "agenda", "dre"],
      ["¿Qué color le pusimos la última vez?", "Busca su ficha y entra en «Color y documentos». «Repetir» copia esa fórmula para que cambies lo que haga falta.", "clientes", "dre"],
      ["Se cae una cita", "Ábrela y pulsa «Anular cita»: sale quién de la lista de espera cabe en ese hueco.", "agenda", "dre"],
      ["Cobrar", "Toca lo que se lleva, elige a la persona en «Quién lo ha hecho o vendido» y la forma de pago. Desde la cita sale ya puesto.", "caja/cobrar", "dre"],
      ["Cerrar la caja", "Cuenta el efectivo, escríbelo en «Contado ahora (€)» y pulsa «Cerrar la caja». Dice si sobra o falta.", "caja/tickets", "dr"],
      ["Mandar los recordatorios", "Salen cada mañana, ya escritos. Tocas uno, se abre WhatsApp, lo envías y pulsas «Hecho».", "hoy", "dr"],
      ["¿Cuánto le toca a cada una?", "Elige el periodo. «Ver detalle» lo abre ticket a ticket.", "gestion/comisiones", "d"],
      ["¿Cuánto llevo de comisión?", "Lo tuyo, en servicios y en producto, en las fechas que elijas.", "gestion/comisiones", "re"],
      ["Queda poco de un producto", "Cada uno tiene su mínimo. Lo que entra y lo que se cuenta se apunta aquí.", "gestion/productos", "dr"],
    ],
    no: ["Todavía no vale para facturar de verdad: falta conectarlo con Hacienda (VERI*FACTU).", "No hay citas por internet: las da la peluquería.", "No manda WhatsApp solo: abre el mensaje escrito y lo envías tú.", "No cobra con tarjeta: apunta que se ha pagado así. El datáfono es el tuyo.", "No hace nóminas: calcula las comisiones."],
  },
  taller: {
    empezar: [
      ["Da de alta al equipo", "Cada persona con su PIN, en «Añadir persona». Pon al menos dos con el rol «Jefe de taller»: si solo hay una y olvida su PIN, nadie puede darle otro.", "gestion/equipo"],
      ["Trae los clientes y, después, los coches", `En ese orden, en dos archivos, para que cada coche encuentre a su dueño. ${GUIA_ARCHIVO}`, "gestion/importar"],
      ["Pon tus trabajos y sus horas", "Los que ponen «Precio de ejemplo» son inventados: toca cada uno y pon el tuyo.", "gestion/servicios"],
      ["Mira los puntos de la inspección", "Es lo que se revisa al recibir un coche. Vienen unos de ejemplo.", "gestion/inspeccion"],
      ["Di qué garantía das", "Nunca menos que la de la ley, que ya está puesta.", "gestion/ajustes-taller"],
      GUIA_COPIAS, GUIA_TABLETS,
    ],
    dia: [
      ["Recibir un coche", "Busca su matrícula en el buscador, o pulsa «Cliente nuevo» y da de alta su coche. En la ficha del coche, «Recibir el coche»: kilómetros, inspección, fotos y firma.", "clientes", "dr"],
      ["¿Cómo va el coche de…?", "Cada coche está en su columna, con quién lo lleva y qué pieza espera.", "taller/tablero", "dre"],
      ["¿Cuándo se puede empezar a trabajar?", "Cuando el cliente acepta el presupuesto o firma que renuncia a él. Se hace en la orden, en «Presupuesto y depósito».", "taller/tablero", "dr"],
      ["Apuntar mi tiempo", "«Empezar» en el trabajo que vas a hacer, y «Parar» o «Terminar». Si empiezas otro, el primero se para solo.", "taller/mecanico", "de"],
      ["Ha salido otra avería", "En la orden, «Apuntar una avería oculta». Hay 48 horas para avisar al cliente, y no se repara hasta que diga que sí.", "taller/tablero", "dre"],
      ["El cliente contesta a esa avería", "«Apuntar que se le ha avisado» y, cuando responda, «Da su conformidad» o «No la acepta».", "taller/tablero", "dr"],
      ["Qué piezas faltan", "Lo aceptado que está por pedir y lo pedido que no ha llegado, con su coche.", "taller/recambios", "dr"],
      ["Entregar y cobrar", "Con el coche en «Listo», en su orden: «Emitir la factura», el cobro y «Entregar el coche». En Caja solo se vende lo de mostrador.", "taller/tablero", "dr"],
      ["Cerrar la caja", "Cuenta el efectivo, escríbelo en «Contado ahora (€)» y pulsa «Cerrar la caja». Dice si sobra o falta.", "caja/tickets", "dr"],
      ["¿Cuánto se ha trabajado en cada coche?", "Las horas de verdad frente a las previstas, por mecánico.", "taller/horas", "d"],
    ],
    no: ["Todavía no vale para facturar de verdad: falta conectarlo con Hacienda (VERI*FACTU).", "No saca los datos del coche con la matrícula: se escriben o se traen de un archivo.", "No se conecta con catálogos de recambios, peritos ni la DGT.", "No llama ni escribe al cliente: apunta que lo has hecho tú.", "No es un registro de jornada: mide el tiempo de cada trabajo."],
  },
};

// Si algo va mal: lo mismo en los tres. `caja` solo donde hay caja.
const GUIA_APUROS = [
  ["Alguien ha olvidado su PIN", "Toca a esa persona y pon otro en «Cambiar PIN».", "gestion/equipo", "d"],
  ["He olvidado mi PIN", "Pide otro a quien dirige el negocio: se cambia en un momento. Si has fallado cinco veces, espera cinco minutos.", null, "re"],
  ["La tablet no entra", "Mira que el ordenador esté encendido, con la ventana «Esclusa está encendido» abierta, y que la tablet use la misma wifi. Si sigue igual, vuelve a apuntar al código con la cámara.", "gestion/tablets", "dr"],
  ["La tablet no entra", "Mira que use la misma wifi que el ordenador del programa y que ese ordenador esté encendido. Si sigue igual, pide que te enseñen otra vez el código.", null, "e"],
  ["He cobrado mal", "Abre el ticket y pulsa «Anular ticket»: pide el motivo y no se borra. Después, cóbralo bien. Si era una factura, se cambia con «Rectificar».", "caja/tickets", "dr", "caja"],
  ["He traído el archivo que no era", "Baja hasta las importaciones hechas y pulsa «Deshacer». Lo demás no se toca.", "gestion/importar", "d"],
  ["Se ha ido la luz o se ha cerrado todo", "Lo guardado sigue ahí. Enciende el ordenador y abre Esclusa con doble clic.", null, "dre"],
  ["No hay internet", "Se puede seguir trabajando. Lo que no funcionará es abrir WhatsApp.", null, "dre"],
  ["Se ha roto el ordenador", "En otro, abre Esclusa y pulsa «Recuperar una copia» en la primera pantalla. Hacen falta la carpeta de las copias y la clave impresa.", null, "d"],
];

function guiaDeAqui() { return estado.cat ? GUIA[estado.cat.centro.sector] : null; }

async function pintaGuia() {
  const guia = guiaDeAqui(), yo = { admin: "d", recepcion: "r" }[estado.yo.rol] || "e";
  const mias = (lista) => lista.filter((x) => (x[3] || "d").includes(yo) && !(x[4] === "caja" && sinCitas()));  // en un bar no hay caja
  const abre = (destino) => { const [vista, sub] = destino.split("/"); if (sub) estado[SUB_VISTA[vista]] = sub; muestra(vista); };
  const fila = ([titulo, texto, destino]) => h("li", {}, h("div", {}, h("strong", {}, titulo), h("span", { class: "tenue" }, texto)),
    destino ? h("button", { type: "button", class: "secundario pequeno no-imprimir", "aria-label": `Abrir: ${titulo}`, onclick: () => abre(destino) }, "Abrir") : null);
  const bloque = (titulo, filas, tag = "ul") => filas.length ? h("section", { class: "tarjeta" }, h("h2", {}, titulo), h(tag, { class: "guia-lista" }, filas.map(fila))) : null;
  const empezar = yo === "d" ? bloque("Para empezar, en este orden", guia.empezar, "ol") : null;
  const apuros = bloque("Si algo va mal", mias(GUIA_APUROS));
  const no = h("section", { class: "tarjeta" }, h("h2", {}, "Lo que no hace"), h("ul", { class: "guia-no" }, guia.no.map((x) => h("li", {}, x))));
  const dia = bloque("Cada día", mias(guia.dia));
  pinta(h("div", { class: "cabecera-vista" }, h("div", {}, h("h1", {}, "Guía"), h("p", { class: "tenue" }, "Lo que se busca el primer día.")),
    h("div", { class: "acciones-cabecera no-imprimir" }, h("button", { type: "button", class: "secundario", onclick: () => window.print() }, "Imprimir"))),
  h("div", { class: "columnas guia" }, h("div", { class: "pila" }, empezar ? [empezar, apuros] : dia), h("div", { class: "pila" }, empezar ? dia : apuros, no)));
}
