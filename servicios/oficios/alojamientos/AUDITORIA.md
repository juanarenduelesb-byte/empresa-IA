# Auditoría de Alojamientos (A10, 19/12/2026)

Recorrido de un día con la demo de Alojamientos (todo inventado) como dueña, recepción y limpieza, y la llegada de una familia de cuatro medida (AP2 y AP4 de [TERMINADO.md](../TERMINADO.md#alojamientos-apartamentos-turísticos-casas-rurales-hostales-y-pensiones)). Los fallos se apuntan aquí para A11 (arreglos), como hicieron el Taller ([taller/AUDITORIA.md](../taller/AUDITORIA.md)) y Reformas ([reformas/AUDITORIA.md](../reformas/AUDITORIA.md)). Guía de la demo: [GUIA.md](GUIA.md).

## Cómo se hizo
- Demo recién arrancada (`python3 -m centros --demo --sector alojamientos`), una vez en 1440×900 y otra en 820×1180 (tablet), con el mismo guion: [auditoria/recorrido.py](auditoria/recorrido.py) (Playwright y Chrome, la herramienta de capturas de [ESTILO.md](../../clinicas-y-centros/ESTILO.md); no es una prueba de CI ni una dependencia del programa). Se pasó de madrugada (01:30 a 02:00): a esa hora todavía no ha salido nadie.
- Orden del día: **dueña** (Laura: Hoy, Reservas, calendarios de plataformas con el solape, conservación de partes, unidades, datos del alojamiento, Limpiezas, Informes, impuestos, Gestión, una ficha de cliente, Agenda y Caja); **recepción** (Sara: Hoy, la llegada del Ático firmada en la tablet, «Han llegado» y lo comunicado apuntado, la factura de una salida, asignar una limpieza, una reseña, Agenda, Caja y «Hoy» al final); **limpieza** (Marta: Hoy, «Mis limpiezas», empezar la del Ático, la lista con un punto sin hacer, una foto, una incidencia y terminar; la Agenda); y al final **AP2**.
- Además, por la API, cada `GET` con la sesión de Limpieza: qué claves de personas o importes trae.
- Capturas `a10-*` en [docs/informes/capturas/2026-12-14/](../../../docs/informes/capturas/2026-12-14/) (la carpeta de toda la línea de Alojamientos), en 1440 y 820. **Todos los pasos salen bien**, ningún error de JavaScript en la consola en ninguno de los tres papeles y ninguna página más ancha que la pantalla. Lo de abajo son fallos de producto, no de que algo se rompa.

## AP2: llegada de una familia de cuatro

En la tablet (820), como recepción. Familia inventada: dos adultos, una hija de 15 años (firma, art. 4.2) y un hijo de 9 (sin firma, con su madre y el parentesco, anexo I A.3.o). Todos con DNI. La demo tiene las seis unidades ocupadas esta noche, así que antes (sin medir) la dueña da de alta una más, «Segundo», de 4 plazas.

| Paso | Toques | Teclas |
|---|---|---|
| Apuntar la reserva (cliente nuevo, unidad, salida, 4 viajeros, precio). No es la llegada: se hace antes, por teléfono | 10 | 21 |
| **Llegada:** los cuatro partes del anexo I A.3 (15 datos cada uno; «no consta» en el fijo y en lo que no tienen los niños; adulto y parentesco de los dos menores) | 83 | 432 |
| «He visto el documento» (art. 4.3), uno por viajero | 4 | 0 |
| El pago (A.4.d): transferencia, con fecha | 4 | 21 |
| Firman los tres de 14 años o más (art. 4.2) | 6 | 0 (3 firmas) |
| «Han llegado» (empieza el plazo del art. 6.3 b) | 1 | 0 |
| **Total de la llegada** | **98** | **453** |

- **Resultado:** RS-2026-85 con los cuatro partes completos, tres firmados y la llegada apuntada. Igual en 1440 y 820.
- **Máquina:** unos 30 s de punta a punta con el guion (con esperas y capturas). No dice cuánto tarda una persona.
- **Estimación para una persona (hipótesis, no medida):** con el mismo *Keystroke-Level Model* que el Taller y Reformas (Card, Moran y Newell, 1980; valores en [Wikipedia](https://en.wikipedia.org/wiki/Keystroke-level_model)): cada toque 1,2 s, cada tecla entre 0,5 s y 1,2 s, una preparación mental de 1,35 s por dato copiado del documento y por paso (83) y, supuesto nuestro, 5 s por firma: **entre unos 8 y 13 minutos**. **No llega al objetivo de partida** (menos de 5 minutos, hipótesis de TERMINADO), y eso **sin contar** que el viajero dé el documento, leer un pasaporte extranjero, desplazarse por el formulario ni la fecha de nacimiento en el selector de la tablet (se ha contado como 8 teclas).
- **De dónde salen las teclas:** la residencia y la nacionalidad, iguales para los cuatro, se escriben cuatro veces (56 teclas por viajero: **168 de sobra**), y el primer viajero es el titular, cuyo nombre ya está en la reserva. Ver F5.
- **Para ✔ falta** que una persona lo haga con cronómetro en la tablet (con AP5) y, para acercarse a los 5 minutos, leer el documento con una foto (AL2, complemento de IA). Copiar los datos repetidos lo bajaría a unos 6,5 a 10 minutos (misma estimación).

## AP4: el día por papeles
- **Dueña:** «Hoy» da lo que vence a Interior con su artículo, el solape del Bajo A, llegadas y salidas por unidad, firmas que faltan, salidas sin factura y la ocupación del mes (93 %, 20.775 € vendidos); calendarios de plataformas, conservación (ninguno por bloquear), unidades y datos del alojamiento van bien. Fallos: **F2, F3**, F6, F7, F11.
- **Recepción:** la llegada del Ático: parte completo, «Firmar en la tablet», «Han llegado» y «Apuntar que ya está comunicado» con su justificante, todo bien y con el plazo a la vista; la factura de la salida del Bajo A sale simplificada al 10 % con su artículo y la estancia como fecha de la operación; asignar una limpieza y marcar una reseña como mandada, bien. Fallos: **F3, F4**, F7, F8, F9, F10.
- **Limpieza:** «Hoy» y «Mis limpiezas» sin nombres de huéspedes, reservas, plataforma ni importes (también por la API: `/api/limpiezas` y `/api/hoy` no traen ninguno); empezar, marcar, foto, incidencia y terminar con un punto sin hacer y su motivo, bien. Fallos: **F1**, F3.

## Fallos (para A11)

Importancia: **alta** (dinero, datos o ley), **media** (el alojamiento lo notaría el primer día), **baja** (aspecto o texto).

| # | Importancia | Qué pasa | Dónde (captura) | Propuesta |
|---|---|---|---|---|
| F1 | Alta | **Limpieza ve la lista de espera con nombre, teléfono y precio de clientes.** `GET /api/espera` con la sesión de Limpieza da tres clientes con su teléfono y el precio del servicio, y en su Agenda está el botón «Lista de espera 4». Además puede **apuntar** a un cliente (`POST /api/espera` → 201). A1 prometió que Limpieza no ve huéspedes ni importes; R11 lo arregló para el jefe de obra de Reformas, no para Limpieza | `a10-l-agenda` | Como R11: en alojamientos, Limpieza con la lista vacía y 403 al apuntar, avisar o quitar, sin el botón; prueba por la API |
| F2 | Alta | **Informes no ven las estancias.** Informes › Resumen da «Facturado 2.600,00 €», «Ticket medio 24,07 €» (108 tickets), «Ocupación de la agenda 31 %» y «Por profesional» con lo que «facturó» cada persona de limpieza: sale de los tickets de caja y de la agenda de la demo genérica. «Hoy» dice 20.775 € vendidos y 93 % de ocupación. Los impuestos del 4.º trimestre (`/api/impuestos`) suman al 21 % 2.342,98 € de base de esos tickets y al 10 % 327,27 € (las estancias facturadas) | `a10-d-informes` | Como R11 F2: en el perfil alojamientos, Informes desde las facturas de estancia (y sus rectificativas) y la ocupación por unidades, con prueba; los demás perfiles sin cambios |
| F3 | Alta | **La agenda y la caja de la demo contradicen las reservas.** Hoy hay 18 citas de la demo genérica: «Entrega de llaves y bienvenida» por la mañana a huéspedes que no llegan hoy (las llegadas son a las 16:00) y «Cambio de ropa de cama y toallas» con nombre de cliente; cada una con «Ha llegado» y cobro. Las limpiezas ya van en su módulo: la agenda las duplica. Es lo primero que ve un dueño debajo de «Hoy». Ya lo apuntó la GUIA (A9) | `a10-d-hoy`, `a10-d-agenda`, `a10-l-agenda` | En la demo de alojamientos, sin citas de agenda ni tickets de servicios de centro. Si la agenda tiene sitio en un alojamiento (visitas, mantenimiento) lo dice AP5 |
| F4 | Media | **La caja vende servicios de centro.** Caja › Cobrar ofrece «Cambio de ropa de cama y toallas 15,00 €», «Entrega de llaves y bienvenida 0,00 €», «Limpieza a mitad de estancia 40,00 €» y «Vender un bono de sesiones». La estancia se factura en su ficha | `a10-d-caja` | Como el Taller (F5 de T15) y Reformas (F4 de R10): en alojamientos, sin servicios de agenda ni bonos en la caja; los extras, como productos sueltos o en la factura de la estancia |
| F5 | Media | **La llegada de cuatro cuesta 453 teclas** (AP2, 8 a 13 minutos estimados frente a menos de 5). La residencia y la nacionalidad se repiten en cada viajero (168 teclas de sobra) y el titular hay que escribirlo otra vez como primer viajero | `a10-ap2-2-primer-viajero`, `a10-ap2-5-parte-completo` | En el formulario del viajero, «Misma residencia y nacionalidad que …» (de otro viajero de la reserva) y, en el parte vacío, «El titular es el primer viajero» con su nombre; medir otra vez con la persona del cronómetro (AP5) |
| F6 | Media | **Textos de centro en Alojamientos:** Informes «Cómo va el centro», «Ticket medio», «Ocupación de la agenda», «Clientes atendidos»; Gestión «textos del centro», «Servicios», «Recepciones», «Horario del centro»; Clientes con «Última visita» y «Próxima cita»; la ficha con «5 visitas · 45,00 € en total», «Cobrar», «Buscar hueco» y «Nueva cita» | `a10-d-informes`, `a10-d-ficha-cliente` | Textos del perfil («alojamiento», «estancia», «reserva»), como F7 de Reformas; en la ficha, las estancias del titular arriba |
| F7 | Media | **Dos «llegó» distintos en «Hoy».** «Llegadas de hoy» abre el parte y su «Han llegado» empieza el plazo de 24 horas (art. 6.3 b); debajo, «Agenda de hoy» tiene 18 botones «Ha llegado» de citas que no tienen nada que ver con Interior. Recepción puede tocar el que no es | `a10-d-hoy` | Se va con F3; si la agenda se queda, sin «Ha llegado» en alojamientos |
| F8 | Baja | La anulación de RS-2026-11 de la demo vence a los minutos de arrancar: la demo la apunta justo 24 horas antes, así que en el recorrido pasa de «pendiente» a «vencido» | `a10-d-hoy` | Apuntarla unas horas antes de arrancar, para que se vea pendiente |
| F9 | Baja | «Para hoy» dice «al parte le faltan 2 datos (el primero: Faltan 2 de 2 viajeros, A.3.n)»: lo que falta son los partes de dos viajeros, no dos datos | `a10-d-hoy` | «Faltan los partes de 2 viajeros (A.3.n)» |
| F10 | Baja | En la reserva del Ático de hoy, la titular (Marina Molina Rey) no es la viajera (Lucía García Prieto, 56 años); «Hoy» dice «Marina Molina Rey · 1 persona». Puede pasar (quien paga no viaja), pero en la demo confunde | `a10-r-llegadas` | En la demo, el titular es uno de los viajeros salvo en un caso explicado en la GUIA |
| F11 | Baja | En la ficha de cliente (1440), el mes de la fecha de nacimiento sale cortado («r» por «nov») | `a10-d-ficha-cliente` | Ancho mínimo del selector del mes, como en Informes |

## Lo que queda fuera
- Que lo mire un dueño de apartamentos turísticos (AP5): socios. Para esa visita, este recorrido, AP2 y las preguntas de F3 (¿agenda en un alojamiento?) y F5.
- El cronómetro de AP2 con una persona en la tablet.
- Lo que ya está apuntado en TERMINADO: AL1 (formato de SES.Hospedajes, no leído), AL2 (foto, IA), AL3 y AL14 (D-044), AL5 (no sale sola), AL6 (VERI*FACTU), AL12 y AL13 (abogado) y la pregunta 20 de docs/21.
- No se ha leído norma nueva: lo que se enseña ya estaba leído en el BOE (RD 933/2021, arts. 4.2, 4.3, 5.3 y 6.3 y anexo I; Ley 37/1992 y RD 1619/2012) y copiado en [normativa.md](normativa.md).

## Arreglos de A11 (19/12/2026)

Pruebas en `tests/centros/test_alojamientos_a11.py` (14, con la API) y capturas `a11-*` en 1440 y 820 en [docs/informes/capturas/2026-12-14/](../../../docs/informes/capturas/2026-12-14/) sobre la demo recién arrancada, sin errores en la consola ni páginas más anchas que la pantalla. Las pruebas de los demás perfiles, sin tocar y en verde. Sin norma nueva: lo citado ya estaba leído (RD 933/2021, art. 6.3 y anexo I A.3; RD 1619/2012, art. 15). ✔ arreglado, ◐ en parte, ✘ sin tocar.

| # | Estado | Qué se ha hecho | Qué queda |
|---|---|---|---|
| F1 | ✔ | Limpieza recibe la lista de espera vacía (`GET /api/espera`), 403 al apuntar, avisar, citar o quitar, y sin el botón en su agenda. Además (no estaba en A10): al anular una cita, Limpieza y el jefe de obra de Reformas ya no reciben los candidatos de la lista de espera con su teléfono | — |
| F2 | ✔ | Informes › Resumen suma las facturas de estancia (y resta sus rectificativas) por su fecha de expedición: «Facturado» y «Estancias facturadas»; en lugar de ticket medio y ocupación de la agenda, **ocupación de las unidades** (noches ocupadas de reservas confirmadas sobre las posibles) con su barra por unidad; sin «Por profesional» ni servicios (`a11-d-informes`). Impuestos ya contaba las estancias (A7); los 2.342,98 € al 21 % eran los tickets de F3. Sin unidades (los demás perfiles) no cambia nada (prueba) | «Clientes atendidos» sigue saliendo de citas y tickets (en alojamientos, 0): que cuente titulares con estancia es otra tarea. Las unidades dadas de alta a mitad de periodo cuentan el periodo entero (se dice en la pantalla) |
| F3 | ✔ | La demo de alojamientos ya no crea citas, tickets, bonos ni lista de espera de un centro. Su agenda sale de las reservas: una «Entrega de llaves y bienvenida» a la hora de llegada de cada reserva confirmada de hoy a 10 días, con su titular, si cabe en el horario (`alojamientos_demo._agenda`) | Si la agenda tiene sitio en un alojamiento lo dicen los dueños (AP5). El horario de ejemplo cierra los sábados por la tarde: ese día no hay entregas en la agenda |
| F4 | ✔ | La caja solo vende productos (los extras): la API rechaza servicios y bonos y la web lo explica («las estancias se facturan desde su reserva») y quita «Cobrar» de la ficha y de las citas (`a11-d-caja`). No hay norma que lo pida: es del producto, como el Taller y Reformas | — |
| F5 | ◐ | En el parte, «El titular es el primer viajero: …» (en el primero) y «Misma residencia y nacionalidad que …» (de otro viajero ya apuntado): rellenan sin guardar (`a11-r-viajero-titular`). Con la misma estimación de A10, la familia de cuatro baja unos 190 toques de teclado (168 de residencia y nacionalidad y unos 20 del nombre del titular) | Medir otra vez AP2 con una persona y cronómetro (AP5); la foto del documento es IA (AL2) |
| F6 | ◐ | «el alojamiento» / «del alojamiento» en Informes, Gestión y horario; la ficha del cliente abre en «Reservas» y sin «N visitas · X € en total» ni «Cobrar» (`a11-d-ficha-cliente`) | Clientes sigue con «Última visita» y «Próxima cita» (de la agenda); «Recepciones» y «Servicios» en Gestión vienen del perfil |
| F7 | ✔ | Las citas del alojamiento no llevan «Ha llegado» ni «Cobrar», ni en «Hoy» ni en el detalle: «Han llegado» es de la reserva (art. 6.3 b) | — |
| F8 | ✔ | La anulación de la demo se apunta 20 horas antes de arrancar: su baja se ve pendiente unas 4 horas (`a11-d-hoy`) | — |
| F9 | ✔ | «Faltan los partes de 2 de los 2 viajeros (A.3.n) y 1 dato más» en lugar de «faltan 3 datos (el primero: Faltan 2 de 2 viajeros…)», en «Hoy» y en «Para hoy» | — |
| F10 | ✔ | En la demo, el titular de cada reserva es su primer viajero, con su nombre, apellidos y fecha de nacimiento de la ficha | — |
| F11 | ✔ | En la ficha del cliente el mes de la fecha de nacimiento tiene ancho mínimo y no se corta | — |

Además: el recorrido de A10 (`auditoria/recorrido.py`) arranca en cuanto se importa; quien quiera usar sus ayudantes tiene que copiar las funciones, no importarlo (las capturas de A11 se hicieron así).

## Repaso crítico (19/12/2026, tras A11)

Repaso de seguridad por papeles: cada `GET` de la API con la sesión de Limpieza, **también los que piden parámetros** (A10 solo miró los que no), y las escrituras sin comprobación de rol. Pruebas en `tests/centros/test_alojamientos_repaso.py`, cada una con su control (recepción sí puede), para que un «no» no pase por no haber nada que ver.

| # | Qué pasaba | Arreglo |
|---|---|---|
| R1 | `GET /api/espera/candidatos` (a quién le cabe un hueco) daba a Limpieza, y al jefe de obra de Reformas, el nombre, el teléfono y el precio de quien espera: F1 se cerró en `/api/espera` y al anular, no por esta puerta | Lista vacía para los dos, como `/api/espera` |
| R2 | Limpieza no ve los huéspedes (`GET /api/clientes` da 403), pero podía **darlos de alta y cambiarles el teléfono** a ciegas (`POST` y `PATCH /api/clientes`). Lo mismo el mecánico del Taller y el jefe de obra, a los que la web también quita Clientes (`sinClientesNiCaja`) | 403 para los tres (`sin_mecanico`); las pruebas de Taller y Reformas, sin tocar y en verde |
| R3 | La prueba de A11 «al anular una cita, Limpieza no recibe candidatos» no tenía control y dejaría de probar nada el 11/01/2027 (`espera.candidatos` descarta los huecos pasados con el reloj); la de «citar» aceptaba un 422 | Prueba nueva con hora fija y control; la de citar pide 403 |
| R4 | Textos viejos: la nota de IVA del perfil decía que el programa «todavía no lo propone por reserva (AL16)» y el módulo `alojamientos.py`, que no hacía el IVA; AL16 está ✔ desde A7 | Al día |

Queda sin tocar, para AP5: Limpieza puede crear, mover, confirmar o marcar «no vino» citas de la agenda (sin ver de quién son). Si la agenda tiene sitio en un alojamiento lo dicen los dueños (F3).

## Segundo repaso crítico (22/12/2026)

Lo hace una tanda que no construyó Alojamientos, leyendo A1 a A11 enteros (los ocho módulos, sus migraciones y la API). El repaso del 19/12 miró solo los permisos. Cada fallo se reprodujo antes de tocar nada. Pruebas en `tests/centros/test_alojamientos_repaso2.py`; ninguna existente cambiada. Sin norma nueva: lo citado ya estaba leído en el BOE ([normativa.md](normativa.md) y, el efectivo, [concesionario/normativa.md](../concesionario/normativa.md)).

| # | Importancia | Qué pasaba | Arreglo |
|---|---|---|---|
| R5 | Alta | **Anular una estancia ya empezada borraba de lo pendiente la comunicación de la llegada** (RD 933/2021, art. 6.3 b), y su parte ya no se podía rellenar | Con la llegada apuntada no se anula. Si la llegada se apuntó por error, lo dice el dueño y queda escrito en el motivo |
| R6 | Alta | **Una llegada olvidada no se podía apuntar nunca** después de la salida, así que tampoco comunicarla. Y apuntada al día siguiente daba 24 horas nuevas, escondiendo el retraso | Se dice cuándo llegaron y el plazo cuenta desde ahí. La migración `0072` guarda también cuándo se apuntó |
| R7 | Alta | En una estancia de **una noche**, quien llegaba pasada la medianoche no se podía apuntar | Vale hasta la hora de salida |
| R8 | Alta | **«Documento visto» seguía puesto aunque después cambiara el número, el nombre o la fecha de nacimiento** (art. 4.3) | Si cambia un dato que sale en el documento, hay que volver a verlo. El correo o el teléfono no lo piden |
| R9 | Media | Cambiar las **notas o el precio** abría otro plazo de 24 horas con el aviso de infracción grave: avisos falsos que tapan los de verdad | Solo abre plazo lo que va en el anexo I: unidad, fechas, horas, viajeros y fecha del contrato |
| R10 | Media | El adulto que acompaña a un menor podía acabar siendo menor (al corregir su fecha después) y el parte salía completo | Sale en «Falta» (art. 4.2) |
| R11 | Media | Con la llegada apuntada, la estancia se podía mover a otro mes | La estancia tiene que incluir el día en que llegaron |
| R12 | Media | Un bloqueo de Airbnb, Booking o Vrbo cuya reserva se anuló (titular equivocado, por ejemplo) no se podía volver a completar | Se decide otra vez mientras la plataforma siga con esas noches |
| R13 | Media | El precio de una estancia pasada no se podía corregir si la unidad ya estaba de baja, y sin eso la factura salía mal | Se corrige sin tocar fechas ni unidad |
| R14 | Media | Si el parte cambiaba después de comunicarlo, nadie lo decía | Aviso en el plazo de la llegada: mirar si hay que corregirlo en SES.Hospedajes |
| R15 | Media | Una estancia de 1.000 € o más apuntada en **efectivo** no avisaba (Ley 7/2012, art. 7.Uno) | Avisa y no impide: el parte tiene que decir cómo se pagó de verdad |
| R16 | Baja | Al pasar el alojamiento a no profesional, los partes de antes no se podían cambiar (error por el número de soporte) | Al guardarlos se quita el soporte, que el anexo I B.3 no pide |
| R17 | Baja | Si la reserva baja de viajeros, el resumen decía «1 viajero» y listaba dos partes | Lo avisan el parte y el resumen |

**Queda, y no se ha tocado:** un viajero que al final no viene no se puede quitar del parte (nada se borra) ni marcar como «no ha venido»: pregunta 20.i de [docs/21](../../../docs/21-trabajo-nocturno.md). Una rectificativa de estancia admite una fecha futura por la API, como en casi todos los sectores: ya está en «Pendiente de tu aprobación». La base no obliga a decir cuándo se apuntó una llegada, solo que no sea antes de ocurrir.
