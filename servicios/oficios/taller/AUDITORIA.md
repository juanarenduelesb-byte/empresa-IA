# Auditoría del Taller (T15, 14/12/2026)

Recorrido de un día con la demo del Taller (todo inventado) como jefe de taller, mecánico y recepción, y la recepción de un coche de un cliente nuevo medida (TP2 y TP4 de [TERMINADO.md](../TERMINADO.md#taller-talleres-mecánicos)). Los fallos se apuntaron en T15; lo que arregló T16 está en [Arreglos de T16](#arreglos-de-t16-14122026). Lista de terminado y guía: [TERMINADO.md](../TERMINADO.md), [GUIA.md](GUIA.md).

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

## Arreglos de T16 (14/12/2026)

Pruebas en `tests/centros/test_taller_t16.py` (con la API) y capturas `t16-*` en 1440 y 820 en [docs/informes/capturas/2026-12-14/](../../../docs/informes/capturas/2026-12-14/) sobre la demo recién arrancada, sin errores en la consola ni páginas más anchas que la pantalla. ✔ arreglado, ◐ en parte, ✘ sin tocar.

| # | Estado | Qué se ha hecho | Qué queda |
|---|---|---|---|
| F1 | ✔ | `caja.resumen_dia` trae `cobrado_cent` (la suma de las formas de pago: tickets, recibos devueltos y cobros de facturas del taller). Lo usan la cabecera de Caja, el cierre (y lo que guarda), su impresión y «Cobrado hoy» de «Hoy», con «Incluye N cobros de facturas del taller» (`t16-r-caja-cierre`: 76,80 € con 0 tickets). Arregla también los recibos devueltos de Fit | — |
| F2 | ✔ | La API da la orden al mecánico sin cliente (solo su número de ficha) ni ningún importe (ninguna clave `_cent`), sin factura ni texto del aviso al cliente; `/api/clientes`, la ficha y `/api/cobros` le dan 403 en el taller; su «Hoy» trae las citas sin nombre ni teléfono y sin cumpleaños. En la web, sin Clientes, Caja ni buscador (`t16-m-hoy`, `t16-m-orden`). En los demás sectores, igual que antes (prueba) | Completado el 22/12 (L3): faltaban siete puertas de la API (ficha del coche, presupuesto, factura, repuestos, espera, recepción e historia de la orden) y los consentimientos. Quedan los documentos firmados de recepción, presupuesto y entrega, pendientes de aprobación (docs/21) |
| F3 | ✔ | «Entregar el coche» sin factura o con algo por cobrar pide confirmación («¿Entregar … así?», con lo que falta) y lo repite en la entrega; no bloquea (`t16-r-entrega-sin-factura-aviso`, `t16-r-entrega-sin-factura`). Lo que debe la aseguradora se dice aparte | — |
| F4 | ◐ | En el taller la cita ya no tiene «Cobrar» (ni en la agenda ni en «Hoy»); en su lugar, «Recibir el coche» abre la ficha del cliente con sus coches. La ficha del cliente no tiene «Cobrar» | Cita con su coche; «Recibir un coche» en «Hoy» y «Taller» |
| F5 | ✔ | En el taller la caja solo vende productos: la API rechaza servicios y bonos (arts. 14 y 15.1, citado en código y prueba) y la web solo enseña productos, con la explicación | La demo sigue teniendo tickets de citas en el historial (de antes de T16) |
| F6 | ✔ | La orden trae `sin_terminar` (mano de obra aceptada sin terminar en «Mi trabajo») y «Está listo» pide confirmación si hay alguna | — |
| F7 | ◐ | Los kilómetros apuntados hoy al dar de alta el coche vienen puestos al recibirlo | El domicilio del cliente se sigue pidiendo en el presupuesto y en el resguardo |
| F8 | ✔ | «El resto, bien (N)» marca de una vez los puntos sin tocar; cada uno se cambia después con su botón. en TP2, la inspección pasa de 27 a unos 7 toques y el total de 58 a unos 38 (contados, no medidos) | — |
| F9 | ◐ | Taller sin «Fecha de nacimiento» ni «alergias» en el cliente nuevo; consentimientos, Informes («Cómo va el taller») y Gestión («textos del taller») con palabras de taller; Caja sin bonos | «Hoy» del mecánico con «Citas de hoy · N hechas» y «Ha llegado» |
| F10 | ✔ | Quitado «el cobro de la factura todavía no está» del pie de la orden | — |
| F11 | ✘ | — | Anclar las horas de la demo al horario del taller |
| F12 | ◐ | El Tesla Model 3 de la demo ya no es anterior a 2019 (si el alta del cliente lo permite) | Siniestro en una revisión de ITV; existencias del almacén |
| F13 | ✔ | El teléfono de la cabecera de la orden, con espacios como en el resto | — |
| F14 | ✘ | — | Enseñar la huella de la aceptación |
| F15 | ✔ | «Pedida hoy» y «pedida ayer» en vez de «hace 0 días» | — |
| F16 | ◐ | La foto, con un botón «Hacer o elegir foto» del programa y el nombre de la foto elegida | Las fechas del navegador del resguardo y del pedido |

## Lo que queda fuera
- Que lo mire un dueño de taller (TP5): socios.
- Lo que ya está apuntado en TERMINADO: TA3 (asesor fiscal), TA5 (VERI*FACTU), TA10 (fotos e inspecciones juntas en la ficha del coche).

## Repaso del 22/12/2026 (otra tanda, leyendo el código con la norma delante)

Pruebas en `tests/centros/test_taller_repaso.py`; capturas `r-taller-cobro-*` en [docs/informes/capturas/2026-12-22/](../../../docs/informes/capturas/2026-12-22/). Ninguna prueba existente cambiada.

| # | Importancia | Qué pasaba | Estado |
|---|---|---|---|
| Q1 | Alta | **Se pedía dos veces lo ya pagado.** Si se rectificaba una factura cobrada (un NIF mal), la nueva salía entera por cobrar, y al cobrarla la caja sumaba el doble | ✔ Lo pagado con la rectificada cuenta en la que la sustituye, por separado para el cliente y la aseguradora. Si pagó de más, dice cuánto devolver (RD 1457/1986, art. 16.7) |
| Q2 | Alta | **Un cobro mal apuntado no tenía arreglo** (tarjeta por efectivo, 1.000 € por 100 €) | ✔ Se anula con el motivo, como en Reformas; con la caja de ese día cerrada, no (migración 0070) |
| Q3 | Media | **La estancia seguía contando cuando el retraso era del taller:** si el coche volvía al taller tras avisar, o si se cambiaba el presupuesto (art. 15.2) | ✔ El aviso deja de contar; hay que avisar otra vez |
| Q5 | Alta | **Las piezas «del almacén» no bajaban del stock:** la orden lo decía, pero las existencias no cambiaban y el aviso de «por debajo del mínimo» no llegaba | ✔ Bajan al pasar la orden a «listo», una vez (migración 0071). Si el stock dice que no hay tantas, no se para el coche: el movimiento pide un recuento |
| Q4 | Alta | Efectivo de 1.000 € o más, y errores tapados por el diálogo | ✔ En el [repaso de Reformas](../reformas/AUDITORIA.md) |

**No hecho y dicho:** el programa no apunta en la caja el dinero que se devuelve al cliente. Las órdenes que ya estaban listas o entregadas no se descuentan solas: hace falta un recuento. Leídos sin fallos: el reloj del mecánico y las averías ocultas. El tablero, la recepción y los resguardos se repasaron el 24/12 (abajo).

## Repaso del 24/12/2026: el tablero, la recepción y los resguardos

Leídos enteros por una tanda que no los construyó. Ocho fallos, reproducidos antes de tocar nada, con su prueba en `tests/centros/test_taller_repaso_recepcion.py`. Ninguna prueba existente cambiada.

| # | Importancia | Qué pasaba | Estado |
|---|---|---|---|
| S1 | Alta | **Con el presupuesto ya aceptado, un punto en «cambiar» entraba como un trabajo más.** Se saltaba la avería oculta: avisar al cliente con su importe y esperar su conformidad (RD 1457/1986, art. 14.6). A mano sí estaba cerrado | ✔ Dice que es una avería oculta y dónde apuntarla; el botón ya no sale |
| S2 | Alta | **El resguardo para la reparación podía no decir qué se iba a reparar.** Con la renuncia firmada y sin líneas, salía «Importes todavía sin conocer» y nada más (art. 14.7.1.d: «Descripción sucinta de la reparación») | ✔ Lleva lo que el cliente encargó en la renuncia. Los ya emitidos no cambian |
| S3 | Alta | **La fecha de entrega que firmó el cliente se podía mover** desde una recepción sin firmar, y el retraso desaparecía del tablero (art. 14.2.f) | ✔ Con el presupuesto aceptado no se cambia ahí. Solo pasaba por la API: la pantalla no la ofrece |
| S4 | Media | **Con el coche entregado, la recepción sin firmar se podía cambiar y firmar** | ✔ Cerrada, también en la pantalla |
| S5 | Media | **El tablero contaba el retraso con la fecha apuntada al entrar**, aunque el resguardo de la reparación diera otra al cliente (art. 14.7.1.e) | ✔ Manda el presupuesto aceptado; después, el resguardo; después, lo apuntado |
| S6 | Media | **Los coches de quien ya no está en el equipo se quedaban a su nombre** sin que nadie lo viera: ni en «sin nadie» ni en el filtro | ✔ Aviso rojo en el coche y su nombre en el filtro, con «ya no está» |
| S7 | Media | **El mecánico podía poner el precio de un trabajo** por la API, aunque no ve importes | ✔ Elige servicio u horas, como en su pantalla |
| S8 | Baja | Buscar «begona» o «gutierrez» no encontraba a «Begoña» ni a «Gutiérrez» | ✔ Sin tildes, como el buscador de arriba |

**No hecho y dicho:** el mecánico sigue leyendo los documentos firmados con el teléfono del cliente (pide cambiar tres pruebas: está en [«Pendiente de tu aprobación»](../../../docs/21-trabajo-nocturno.md)); y la nota de «esperando piezas» sale tal cual en la pantalla grande, así que no conviene escribir ahí el nombre de un cliente.
