# Auditoría de Reformas (R10, 16/12/2026)

Recorrido de un día con la demo de Reformas (todo inventado) como dueña, jefe de obra y oficina, y el presupuesto de un baño medido (RP2 y RP4 de [TERMINADO.md](../TERMINADO.md#reformas-empresas-de-reformas-y-pequeñas-constructoras)). Los fallos se apuntan aquí para R11 (arreglos), como hizo el Taller en T15 y T16 ([taller/AUDITORIA.md](../taller/AUDITORIA.md)). Guía de la demo: [GUIA.md](GUIA.md).

## Cómo se hizo
- Demo recién arrancada (`python3 -m centros --demo --sector reformas`), una vez en 1440×900 y otra en 820×1180 (tablet), con el mismo guion: [auditoria/recorrido.py](auditoria/recorrido.py) (Playwright y Chrome, la herramienta de capturas de [ESTILO.md](../../clinicas-y-centros/ESTILO.md); no es una prueba de CI ni una dependencia del programa).
- Orden del día: **dueña** (Laura: Hoy, Obras con los desvíos, coste real de la reforma integral y del baño, banco de precios, Informes, Gestión, una ficha de cliente); **jefe de obra** (Marta: Hoy, el parte de hoy del baño con horas, foto y firma del cliente, un pedido, «Qué se hace», subcontratas, los partes de una obra de otro jefe, la agenda); **oficina** (Sara: una certificación al 10 % de la reforma integral cobrada en efectivo, la primera certificación de la promoción con inversión del sujeto pasivo, subcontratas del local, Caja y cierre, Gestión › Avisos y «Hoy» al final del día); y al final **RP2**.
- Además, por la API, qué le llega al jefe de obra en cada `GET` (sin importes ni teléfonos donde no toca).
- Capturas `r10-*` en [docs/informes/capturas/2026-12-16/](../../../docs/informes/capturas/2026-12-16/), en 1440 y 820. **Todos los pasos salen bien**, ningún error de JavaScript en la consola en ninguno de los tres papeles y ninguna página más ancha que la pantalla. Lo de abajo son fallos de producto, no de que algo se rompa.

## RP2: presupuesto de una reforma de baño

Del menú a la aceptación firmada, en la tablet (820), como oficina: obra nueva con un cliente nuevo, **20 partidas del banco en 5 capítulos** (Demoliciones 5, Fontanería 7, Alicatados y solados 4, Electricidad 3, Falsos techos 1), las de superficie con sus mediciones (paredes largas y cortas menos la puerta, suelo, techo, una hornacina) y las de unidades con su cantidad; presentado, aceptado y firmado por el cliente en la tablet. Baño inventado de 2,00 × 1,60 m y 2,50 m de alto.

| Paso | Toques | Teclas |
|---|---|---|
| Obra nueva con cliente nuevo (nombre, obra, dirección, CP, municipio, año de la vivienda, jefe de obra) | 12 | 83 |
| 20 partidas: buscar por código, elegir, cantidad o mediciones (10 mediciones en 6 partidas) | 141 | 320 |
| Presentar (y confirmar) | 2 | 0 |
| Aceptar y firmar en la tablet | 3 | 0 |
| **Total** | **158** | **403** |

- **Resultado:** presupuesto PO-2026-0014, 3.984,01 € sin IVA, aceptado y firmado. **Sale al 21 %**: ver F6.
- **Máquina:** unos 70 s de punta a punta con el guion (con esperas y capturas). No dice cuánto tarda una persona.
- **Estimación para una persona (hipótesis, no medida):** con el mismo *Keystroke-Level Model* que el Taller (Card, Moran y Newell, 1980; valores en [Wikipedia](https://en.wikipedia.org/wiki/Keystroke-level_model)): cada toque 1,2 s (señalar y pulsar), cada tecla entre 0,5 s y 1,2 s, una preparación mental de 1,35 s por partida y por paso (23) y, supuesto nuestro, 5 s por la firma: **entre unos 7 y 12 minutos**. Dentro del objetivo de partida (menos de 15 minutos, hipótesis de TERMINADO), pero **sin contar** desplazarse por la pantalla (F5), leer el banco ni tomar las medidas en la obra: se escriben de una nota.
- **Para ✔ falta** que una persona lo haga con cronómetro en la tablet (con RP5). Lo que más lo acorta: F5 (unos 5 toques por partida y volver arriba cada vez) y escribir el código (140 de las 403 teclas).

## RP4: el día por papeles
- **Dueña:** «Hoy» da obras por estado, partes, certificaciones por emitir, desvíos, pendiente de cobrar y caja; el banco de precios y la ficha de cliente con sus obras van bien. Fallos: **F1, F2**, F7, F8.
- **Jefe de obra:** el parte de hoy con horas en su partida, foto y firma del cliente va bien y queda «✓ Comprobado»; el pedido sale sin importes y con el texto para el proveedor; «Qué se hace» y Subcontratas, sin importes (también en la API: ninguna clave `_cent` en obras, presupuesto, partes, pedidos ni subcontratas). Fallos: **F3**, F7, F9, F11, F14.
- **Oficina:** la certificación al 10 % propone bien el tipo con los tres requisitos a la vista; cobrarla en efectivo avisa con el art. 91.Uno.2.10.º a), pide marcar «Lo sé y lo cobro así igualmente» y la deja marcada; la de la promoción sale **sin cuota**, con el NIF del destinatario y la mención (art. 84.Uno.2.º f; RD 1619/2012, art. 6.1.d 2.º y m), «✓ Comprobado»; el cierre de caja suma los cobros de certificaciones (114,38 € en efectivo y 6.909,10 € por transferencia); los avisos de la subcontrata sin REA ni Libro salen con su artículo. Fallos: **F4**, F10, F12.

## Fallos (para R11)

Importancia: **alta** (dinero, datos o ley), **media** (la empresa lo notaría el primer día), **baja** (aspecto o texto).

| # | Importancia | Qué pasa | Dónde (captura) | Propuesta |
|---|---|---|---|---|
| F1 | Alta | **La demo enseña un desvío falso de 67.445,96 €.** El pedido PE-2026-0005 de la reforma integral lleva como coste **por unidad** 416,00 €/m² de gres y 1.178,00 €/m² de tarima (en `demo.py`, `PEDIDOS_DEMO`, se pasaron los totales de cada línea, 41.600 y 117.800 céntimos, como precio unitario). Material: 79.692,00 € de coste real frente a 5.336,84 € presupuestados; «Hoy», Obras y el coste real de la obra lo ponen en primer lugar. Es lo primero que vería un dueño en la demo | `r10-d-hoy`, `r10-d-obras`, `r10-d-coste-integral` | Coste unitario (2.600 y 1.900 céntimos: 416 € y 1.178 € en total) y una prueba de que ninguna parte del coste de la demo pasa del doble de lo presupuestado salvo los desvíos buscados (baño y pintura) |
| F2 | Alta | **Informes no ven las certificaciones.** Informes › Resumen da «Facturado 0,00 €» y «0 tickets» y la estimación de impuestos del 4.º trimestre da ventas 0 € y cuota repercutida 0 € (`/api/impuestos`), con certificaciones emitidas al 10 % y al 21 % y una sin cuota. Salen de los tickets de caja y de la agenda; en Reformas todo se factura por certificación. La caja y Caja › Facturas sí las ven | `r10-d-informes` | En el perfil reformas, Informes e impuestos desde las facturas de certificación, con las de inversión del sujeto pasivo aparte (sin cuota) y prueba. Qué casilla del modelo 303 lleva cada una lo dice el asesor (no leído) |
| F3 | Alta | **El jefe de obra ve datos de clientes que no necesita.** Su «Hoy» trae la agenda de todo el equipo (16 citas con nombre y «Ha llegado») y los cumpleaños de clientes con «Felicitar por WhatsApp»; por la API, `/api/hoy` le da el teléfono de esos clientes, y `/api/agenda` y `/api/espera`, nombre y teléfono de clientes de otros jefes. R9 le quitó cobros y caja, pero no esto (en el Taller, F2 de T15 quedó igual: «La pestaña Agenda sigue enseñando los nombres») | `r10-j-hoy-entera`, `r10-j-agenda` | En reformas, el jefe de obra con sus citas solo y sin cumpleaños, en la web y en la API; prueba como las de R9. El teléfono del cliente de **sus** obras sí lo necesita (llamar antes de ir) |
| F4 | Media | **La caja vende servicios de centro.** Caja › Cobrar ofrece «Repaso final y entrega», «Visita de seguimiento de obra» y «Visita para medir y presupuestar» a 0,00 € y «Vender un bono de sesiones». Una obra se cobra por certificación; la caja de reformas solo tendría sentido para cobros sueltos | `r10-o-caja` | Como en el Taller (F5 de T15): en reformas, sin servicios de agenda ni bonos en la caja; si un cliente paga una visita, que sea con factura |
| F5 | Media | **Añadir 20 partidas cuesta 141 toques.** Cada partida son unos 5 (añadir, buscar, elegir, cantidad, guardar) y, al volver, el presupuesto se pinta desde arriba: con 20 partidas, «Añadir partida del banco» queda al final y hay que bajar cada vez (no contado en RP2) | `r10-rp2-2-primeras`, `r10-rp2-4-presupuesto` | Volver a la partida añadida (o tener los botones arriba y abajo) y, en el buscador, «Añadir y otra» con la cantidad en la misma línea |
| F6 | Media | **Un baño normal sale al 21 % y no se ve claro por qué.** El presupuesto de RP2 propone el 21 %: la mampara del banco no tiene descompuesto (puesto así a propósito en la demo) y el requisito c) queda «Falta un dato»; pero, además, con lo que sí se sabe el material ya es el 44 % de la base (plato, inodoro, mueble, mampara, grifo), así que tampoco cumpliría con la mampara descompuesta. El texto del requisito solo dice lo de la partida sin descompuesto. Que el 40 % se mida así (precio de venta, sanitarios como material aportado) es la pregunta 19.d del asesor | `r10-rp2-4-presupuesto`, `r10-rp2-7-aceptado` | Enseñar los dos datos en el requisito c) (el % conocido y lo que falta) y llevar este caso, un baño con sanitarios, a la pregunta 19.d |
| F7 | Media | **Textos de centro en Reformas:** Clientes con «Última visita» y «Próxima cita»; Informes «Cómo va el centro» con «Ocupación de la agenda» y «Ticket medio»; Gestión con «Servicios», «Consentimientos» y «textos del centro»; Equipo con «Horario del centro»; «Hoy» del jefe con «Citas de hoy · 0 hechas» | `r10-d-clientes`, `r10-d-informes`, `r10-d-gestion`, `r10-j-hoy` | Textos del perfil reformas («empresa», «obra»), como F9 del Taller |
| F8 | Media | **Un desvío de 23,12 € pesa como uno de 770 €.** La pintura del piso alquilado sale en «Hoy» y en Obras como obra desviada por 23,12 € de mano de obra (un 2,6 % de esa parte), al lado del baño (770 € de subcontrata) | `r10-d-hoy`, `r10-d-obras` | Un umbral (por ejemplo, un importe o un % mínimo, a decidir con RP5: hipótesis) o los desvíos ordenados por importe |
| F9 | Media | **El jefe de obra puede llevar los partes de cualquier obra y apuntar horas a la dueña o a la oficina.** En la cocina, que es de Irene, Marta ve «Parte nuevo»; en «Añadir horas», «Quién» ofrece a Laura Méndez y a Sara Pons | `r10-j-partes-cocina`, `r10-j-parte-abierto` | Pregunta para RP5: ¿un jefe de obra cubre a otro? Si no, partes solo de sus obras (y la dueña y la oficina, de todas). En «Quién», solo jefes de obra y operarios escritos |
| F10 | Baja | Teléfonos sin espacios en Obras y en la ficha de la obra («600000118») y con espacios en Clientes | `r10-d-obras` | El mismo formato |
| F11 | Baja | La foto del parte usa el campo del navegador («Choose File · No file chosen», en el idioma del navegador). En el Taller se arregló en T16 (F16) solo para la recepción | `r10-j-parte-abierto` | El botón «Hacer o elegir foto» del Taller |
| F12 | Baja | Gestión › Avisos › Certificaciones sin cobrar: el «Así se verá» deja `{certificacion}` y `{obra}` sin rellenar y pone de ejemplo «la factura T2027-00012 del 17/12/2026» (serie de tickets) | `r10-o-gestion` | Ejemplo con todos los huecos y una factura de la serie F |
| F13 | Baja | Mediciones con tres decimales en el presupuesto del cliente: «16,538 m²», «= -1,462» | `r10-rp2-3-mediciones`, `r10-rp2-7-aceptado` | Pregunta para RP5 (¿dos decimales?); el importe ya se redondea al céntimo |
| F14 | Baja | Los atajos de la barra («N cita · C caja») salen al jefe de obra, que no tiene caja | `r10-j-hoy` | Atajos por rol |

## Lo que queda fuera
- Que lo mire un dueño de una empresa de reformas (RP5): socios. Para esa visita, este recorrido y las preguntas de F6, F8, F9 y F13.
- El cronómetro de RP2 con una persona en la tablet.
- Lo que ya está apuntado en TERMINADO: RE1 y RE6 (IA), RE7 (VERI*FACTU), RE15 (BC3) y las preguntas 19 (asesor) y 21 (abogado) de docs/21.

## Arreglos de R11 (16/12/2026)

Pruebas en `tests/centros/test_reformas_r11.py` (con la API) y capturas `r11-*` en 1440 y 820 en [docs/informes/capturas/2026-12-16/](../../../docs/informes/capturas/2026-12-16/) sobre la demo recién arrancada, sin errores en la consola ni páginas más anchas que la pantalla. ✔ arreglado, ◐ en parte, ✘ sin tocar.

| # | Estado | Qué se ha hecho | Qué queda |
|---|---|---|---|
| F1 | ✔ | El pedido de la reforma integral lleva el coste **por unidad** (26 €/m² de gres y 19 €/m² de tarima: 416 € y 1.178 €). La obra ya no sale desviada; prueba de que ninguna parte del coste de la demo pasa del doble de lo presupuestado salvo los dos desvíos buscados (baño y pintura) (`r11-d-hoy`) | — |
| F2 | ✔ | Informes › Resumen suma las facturas de las certificaciones (y resta sus rectificativas) por su fecha de expedición: «Facturado» y «Certificaciones facturadas» en lugar de «Ticket medio» y «Ocupación de la agenda» (`r11-d-informes`: 14.664,99 € en diciembre). Impuestos: una fila por tipo (10 % y 21 %, con la cuota de cada factura tal como salió) y las de inversión del sujeto pasivo aparte, sin cuota (Ley 37/1992, art. 84.Uno.2.º f), también en el CSV (`r11-d-impuestos`). En los demás perfiles no cambia nada (prueba) | En qué casilla del modelo 303 va cada una lo dice la gestoría (no leído). El Taller tiene el mismo hueco con sus facturas de orden: no se ha tocado (es otro perfil) |
| F3 | ✔ | El jefe de obra: «Hoy» solo con **sus** visitas (con el cliente y el teléfono: llama antes de ir) y sin cumpleaños ni «Felicitar por WhatsApp»; en la agenda, las citas de los demás sin nombre, teléfono, avisos ni notas («Cita»); sin precio en ninguna; la lista de espera vacía por la API (403 al apuntar, avisar o quitar) y sin el botón (`r11-j-hoy`, `r11-j-agenda`) | — |
| F4 | ✔ | En reformas la caja solo vende productos sueltos: la API rechaza visitas y bonos y la web lo explica («las obras se cobran por certificación, con su factura»). No hay norma que lo pida: es del producto, como el Taller (`r11-o-caja`) | — |
| F5 | ◐ | «Añadir partida del banco» también arriba del presupuesto; al elegir una partida, el cursor va a la cantidad (o a la medición) y «Guardar y añadir otra» vuelve al buscador con la última búsqueda (`r11-o-anadir-otra`) | Medir otra vez RP2 con esto (con la persona del cronómetro, RP5) |
| F6 | ✔ | El requisito c) dice, además de la partida sin descompuesto, lo que ya se sabe del material («los materiales ya son …, el …% de la base») y, si ya pasa del 40 %, que con el descompuesto que falta tampoco se cumple (el material conocido solo puede crecer) | El caso del baño con sanitarios sigue en la pregunta 19.d del asesor |
| F7 | ◐ | «Cómo va la empresa», «textos de la empresa», «Horario de la empresa», Gestión › «Visitas», Clientes «Próxima visita», Informes sin ocupación de la agenda ni ticket medio, «Tus visitas de hoy» del jefe | «Consentimientos» se queda (son las firmas de comunicaciones); Clientes sigue con «Última visita» (de la agenda: no dice la última obra) |
| F8 | ◐ | Las obras desviadas van de la que más dinero se desvía a la que menos (`de_mas_cent`): el baño (770 €) delante de la pintura (23,12 €) | Un umbral para no avisar de desvíos pequeños: lo dicen los dueños (RP5) |
| F9 | ✘ | — | Pregunta para RP5: ¿un jefe de obra cubre a otro? ¿La dueña o la oficina trabajan en obra (y apuntan horas)? |
| F10 | ✔ | Teléfonos con espacios en Obras, en la ficha de la obra y en los proveedores del pedido | — |
| F11 | ✔ | La foto del parte, con el botón «Hacer o elegir foto» del Taller (`r11-j-parte`) | — |
| F12 | ✔ | «Así se verá» de las certificaciones sin cobrar con todos los huecos (obra y certificación) y una factura de la serie F (`r11-o-aviso`) | — |
| F13 | ✘ | — | Pregunta para RP5: ¿mediciones con dos decimales en el presupuesto del cliente? |
| F14 | ✔ | Atajos de la barra por rol: el jefe de obra (y el mecánico y Limpieza) ven «H hoy · A agenda»; la tecla C no les lleva a la caja | — |

## Repaso del 22/12/2026 (otra tanda, leyendo el código con la norma delante)

Pruebas en `tests/centros/test_reformas_repaso.py`; capturas `r-reformas-*` en [docs/informes/capturas/2026-12-22/](../../../docs/informes/capturas/2026-12-22/), en 1440 y 820. Ninguna prueba existente cambiada.

| # | Importancia | Qué pasaba | Estado |
|---|---|---|---|
| Q1 | Alta | **Se podía cobrar en efectivo una obra de cualquier importe.** La Ley 7/2012, art. 7.Uno, lo prohíbe desde 1.000 €, también por partes. Pasaba también en el **Taller** y en la **caja de todos los sectores** | ✔ `limite_efectivo.py`. En Reformas cuenta la obra entera; en el Taller, lo facturado de la orden al mismo cliente; en la caja, el ticket |
| Q2 | Alta | **El presupuesto no decía al cliente que puede echarse atrás.** Firmado en su casa, un consumidor tiene 14 días (30 si la visita no la pidió); sin decírselo ni su petición de empezar antes, no paga lo hecho (RDLeg 1/2007, arts. 99.3, 102.1 y 108.5.a) | ✔ Migración 0069: quién contrata y dónde firma, información y formulario en el documento, la pregunta al firmar y el aviso al empezar la obra. Texto sin abogado |
| Q3 | Alta | **Los errores no se veían con un diálogo abierto, en todos los sectores**: «Falta la firma» o «Elige…» salían debajo, tapados | ✔ El aviso va dentro del diálogo |
| Q4 | Media | La factura de una obra ya terminada decía un periodo hasta hoy, no hasta que terminó (RD 1619/2012, art. 6.1.i). La demo traía una así | ✔ |
| Q5 | Media | El inicio de la obra se podía mover después de los partes y certificaciones, y de él depende el requisito de los dos años del 10 % | ✔ |
| Q6 | Media | La rectificativa de una certificación admitía una fecha futura, que para la numeración hasta ese día | ◐ Cerrado en la ficha de la obra. Desde Caja › Facturas sigue: es la fila de «Pendiente de tu aprobación» para todos los sectores |
| Q7 | Baja | La copia de datos en ZIP lleva las obras y el banco de precios, pero no los presupuestos, las certificaciones ni los costes | ✘ Dicho; las facturas sí salen en su libro |

**No hecho y dicho:** la excepción de 10.000 € para quien no tiene su domicilio fiscal en España (solo está en Concesionario) y sumar tickets separados de un mismo plan de tratamiento dental.
