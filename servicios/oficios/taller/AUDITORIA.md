# Auditoría del Taller (T15, 14/12/2026)

Recorrido de un día con la demo del Taller (todo inventado) como jefe de taller, mecánico y recepción, y la recepción de un coche de un cliente nuevo medida (TP2 y TP4 de [TERMINADO.md](../TERMINADO.md#taller-talleres-mecánicos)). **Aquí solo se apunta; los arreglos son de T16.** Lista de terminado y guía: [TERMINADO.md](../TERMINADO.md), [GUIA.md](GUIA.md).

## Cómo se hizo
- Demo recién arrancada (`python3 -m centros --demo --sector taller`), una vez en 1440×900 y otra en 820×1180 (tablet), con el mismo guion: [auditoria/recorrido.py](auditoria/recorrido.py) (Playwright y Chrome, la herramienta de capturas de [ESTILO.md](../../clinicas-y-centros/ESTILO.md); no es una prueba de CI ni una dependencia del programa).
- Orden del día: **jefe de taller** (Laura: Hoy, tablero y asignar un coche sin nadie, pedir una pieza, dar entrada al kit de distribución, intentar «Está listo» con una avería oculta sin responder, Recambios, Horas, Gestión, Informes); **mecánico** (Marta: Hoy, Mi trabajo con empezar y terminar, la orden, Clientes, Caja, Agenda); **recepción** (Sara: Hoy, avisar una avería oculta, apuntar la conformidad de otra, cobrar y entregar un coche listo, abrir la entrega de un coche sin factura, Caja y cierre, Gestión); y al final **TP2**.
- Capturas `t15-*` en [docs/informes/capturas/2026-12-14/](../../../docs/informes/capturas/2026-12-14/), en 1440 y 820. Ningún error de JavaScript en la consola en ninguno de los cuatro papeles (el único aviso es el 400 esperado de «Está listo» bloqueado, art. 14.6) y ninguna página más ancha que la pantalla.
- Todos los pasos del guion salen bien: lo que se apunta abajo son fallos de producto, no de que algo se rompa.

## TP2: recepción de un coche de un cliente nuevo

Del menú a la firma del cliente en el presupuesto, en la tablet (820), con un cliente nuevo, un coche nuevo, la inspección de 23 puntos (21 «bien», 1 «vigilar», 1 «cambiar» que pasa al presupuesto), una foto con su zona, la firma de la recepción, el presupuesto firmado por el taller y la aceptación firmada por el cliente.

| Paso | Toques | Teclas |
|---|---|---|
| Cliente nuevo (nombre, apellidos, teléfono) | 6 | 32 |
| Alta del coche (matrícula, marca, modelo, km) | 6 | 22 |
| Recibir el coche (km otra vez, combustible, a qué viene) | 5 | 31 |
| Inspección (23 puntos) y «Al presupuesto» | 27 | 0 |
| Foto con su zona | 4 | 18 |
| Firma de la recepción | 2 | 0 |
| Ir a «Presupuesto y depósito» | 2 | 0 |
| Presentar (domicilio, firma del taller) | 3 | 27 |
| Aceptación (firma del cliente) | 3 | 0 |
| **Total** | **58** | **130** |

- **Máquina:** unos 19 s de punta a punta con el guion (con sus esperas y capturas). No dice cuánto tarda una persona.
- **Estimación para una persona (hipótesis, no medida):** con el *Keystroke-Level Model* (Card, Moran y Newell, 1980, *Communications of the ACM* 23(7): 396–410; valores en [Wikipedia](https://en.wikipedia.org/wiki/Keystroke-level_model)): cada toque como señalar y pulsar (P 1,1 s + B 0,1 s), cada tecla entre 0,5 s (letras sueltas) y 1,2 s (el peor mecanógrafo, teclado desconocido), una preparación mental (M 1,35 s) por paso, y, supuestos nuestros, 5 s por firma y 10 s por foto: **entre unos 2 min 45 s y 4 min 20 s**. Por debajo de 5 minutos, pero con poco margen en el caso malo y **sin contar** el tiempo de mirar el coche.
- **Para ✔ falta** que una persona lo haga con cronómetro en la tablet (se puede hacer con TP5). Lo que más lo acorta: F8 (23 toques de la inspección) y F7 (datos que se piden dos veces).

## TP4: el día por papeles
- **Jefe de taller:** asigna, pide y da entrada a piezas (el coche vuelve solo a «en el taller»), Horas y Recambios cuadran con lo hecho; «Está listo» se bloquea con una avería oculta sin responder (art. 14.6). Fallos: F6, F11, F15.
- **Mecánico:** Mi trabajo va bien (empezar, terminar con confirmación, sin importes). Fallos: **F2** (la orden, Clientes, Caja y la agenda de «Hoy» le enseñan clientes e importes), F9.
- **Recepción:** avisar y apuntar la conformidad de una oculta, cobrar con tarjeta y entregar con el presupuesto firmado van bien. Fallos: **F1, F3, F4, F5**, F7, F9, F10.

## Fallos (para T16)

Importancia: **alta** (dinero, datos o ley), **media** (el taller lo notaría el primer día), **baja** (aspecto o texto).

| # | Importancia | Qué pasa | Dónde (captura) | Propuesta |
|---|---|---|---|---|
| F1 | Alta | **El cierre de caja no suma los cobros de facturas del taller.** «Cobrado hoy» de Caja y «Total cobrado» del cierre salen a 0,00 € con 163,70 € en «Tarjeta» de dos facturas del taller cobradas; «Hoy» dice otra cifra. `caja.resumen_dia` devuelve `total_cent` solo de tickets y la pantalla lo usa en la cabecera, el cierre (y su impresión). Por el código, pasa igual con los recibos devueltos de Fit (F3, 08/12) | Caja › Tickets y cierre (`t15-r-caja-cierre`, `t15-r-caja`) | Un total del día que sume tickets, recibos y cobros de facturas, usado en la cabecera, el cierre y lo impreso; prueba con una factura del taller cobrada |
| F2 | Alta | **El mecánico ve clientes e importes**, al contrario de lo que dicen TA15 y TP1. «Ver la orden» desde Mi trabajo enseña nombre y teléfono del cliente, el precio de cada trabajo, el total aceptado y el borrador de la factura (la API `/api/ordenes/{id}` los da); su menú tiene **Clientes** (ficha con teléfono, fecha de nacimiento, gasto total y «Cobrar») y **Caja** (precios, y puede cobrar tickets: `/api/cobros` no mira el rol); la agenda de su «Hoy» lleva los nombres de los clientes | `t15-m-orden`, `t15-m-ficha-cliente`, `t15-m-caja`, `t15-m-hoy-agenda` | En el perfil taller: la orden del mecánico sin cliente ni importes (en la API), sin Clientes ni Caja en su menú y sin nombres en su agenda; pruebas de API como las de T14 |
| F3 | Alta | **Se entrega un coche sin factura y sin cobrar sin ningún aviso.** 0959IEA (listo, sin factura emitida) abre «Entregar el coche» como si nada | `t15-r-entrega-sin-factura` | En la entrega, avisar de «sin factura» o «falta por cobrar X €» y pedir que se confirme (no bloquear: el taller decide) |
| F4 | Alta | **La cita de la agenda no sabe de coches.** No dice qué coche trae, «Ha llegado» no abre la recepción y su «Cobrar» cobra la cita como un ticket de centro, sin orden ni factura del art. 15.1. No hay «Recibir un coche» en Hoy ni en Taller: hay que buscar la matrícula o el cliente (apuntado ya en T14) | `t15-r-agenda-cita`, Hoy | En el taller: cita con coche (opcional), «Ha llegado» → «Recibir el coche», sin «Cobrar» en la cita; botón «Recibir un coche» en Hoy y Taller |
| F5 | Alta | **La caja vende mano de obra como ticket.** Caja › Cobrar ofrece «Cambio de embrague 240 €» y el resto de servicios: se cobra un trabajo sin presupuesto, resguardo ni factura desglosada (arts. 14 y 15.1). Además, «Vender un bono de sesiones» | `t15-r-caja` | En el taller, la caja solo con productos (venta de mostrador); los servicios se cobran en la factura de la orden |
| F6 | Media | **«Está listo» no mira si los trabajos están hechos.** Con la conformidad ya apuntada, 4384IEE pasó a «listo» con la revisión aceptada sin empezar (0 min) y la avería oculta recién aceptada sin hacer | Exploración (texto) | Aviso «N trabajos sin terminar» y confirmar |
| F7 | Media | **Se pide dos veces lo mismo.** Los kilómetros al dar de alta el coche y otra vez al recibirlo; el domicilio del cliente en el presupuesto y otra vez en el resguardo, y no se guarda en la ficha | `t15-tp2-2-vehiculo`, `t15-tp2-3-recibir`, `t15-tp2-7-presentar` | Traer los km recién apuntados y el domicilio de la ficha (y guardarlo en ella) |
| F8 | Media | **La inspección se marca punto a punto:** 23 de los 58 toques de TP2 | `t15-tp2-4-inspeccion` | «El resto, bien» (lo que quede sin tocar), se puede deshacer punto a punto |
| F9 | Media | **Textos de centro en el taller:** cliente nuevo con «Fecha de nacimiento» y «Avisos (alergias…)»; ficha con «Consentimientos: antes de un tratamiento…»; Informes «Cómo va el centro»; Gestión «textos del centro»; Caja «Vender un bono de sesiones»; «Hoy» del mecánico con «Citas de hoy · 0 hechas» y «Ha llegado» | `t15-tp2-1-cliente-nuevo`, `t15-j-informes`, `t15-j-gestion`, `t15-m-hoy` | Textos del perfil taller (sin nacimiento ni alergias; «taller» en vez de «centro»; sin bonos) |
| F10 | Media | **Texto viejo en la orden:** el pie dice «el cobro de la factura todavía no está» (está desde T13) | Orden, al final | Quitarlo |
| F11 | Media | **La demo usa la hora de arrancar:** arrancada de madrugada, «la vio Marta Ruiz a las 01:13», «avisado a las 04:13», Marta «35 min en coches» a las cuatro; y la oculta de 4384IEE sale «avisada fuera de las 48 horas», cuando la guía dice «avisada esta mañana» | `t15-r-oculta-conformidad`, `t15-j-horas` | Anclar lo de «hoy» de la demo al horario del taller (de 9:00 en adelante) y avisar la oculta dentro de plazo |
| F12 | Baja | **Demo poco creíble:** un siniestro con aseguradora en una «Revisión antes de la ITV» (0685AEA); un Tesla Model 3 de 2015 (el modelo es posterior); 53 baterías y 54 filtros en el almacén frente a 1 aceite | `t15-m-ficha-cliente`, `t15-r-caja` | Siniestro en una reparación de chapa o lunas; año del coche posible; existencias de taller pequeño |
| F13 | Baja | Teléfono sin espacios en la cabecera de la orden («600000127») y con espacios en el resto | `t15-m-orden` | El mismo formato |
| F14 | Baja | El documento de la aceptación solo enseña una huella («Huella del texto», que es la del presupuesto); la de la aceptación no se ve | `t15-tp2-9-aceptado` | Enseñar las dos |
| F15 | Baja | Recambios: «pedida hace 0 días» | `t15-j-recambios` | «Pedida hoy» |
| F16 | Baja | Campo de foto del navegador sin estilo («Choose File», en el idioma del navegador) y fechas del navegador en el resguardo y el pedido, distintas del selector del resto | `t15-tp2-5-fotos-y-firma`, `t15-j-pedir` | Botón «Hacer foto» con el estilo de ESTILO.md y el selector de fecha común |

## Lo que queda fuera
- Que lo mire un dueño de taller (TP5): socios.
- Lo que ya está apuntado en TERMINADO: TA3 (asesor fiscal), TA5 (VERI*FACTU), TA10 (fotos e inspecciones juntas en la ficha del coche).
