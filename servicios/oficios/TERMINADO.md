# Lista de terminado: Oficios

Todo lo que promete el competidor para cada programa (su web, 03/12/2026), con nuestras palabras. Un programa está terminado cuando cada línea está en ✔ con prueba y captura, con la estética de [ESTILO.md](../clinicas-y-centros/ESTILO.md) y el listón de producto de [clinicas-y-centros/TERMINADO.md](../clinicas-y-centros/TERMINADO.md). Esta familia se empieza cuando la anterior esté terminada ([PLAN-NOCHES.md](../PLAN-NOCHES.md)). Se pueden añadir cosas; quitar, no.

Estados: ✘ no hecho · ◐ a medias · ✔ hecho, con pantalla y prueba.

## Reformas (empresas de reformas y pequeñas constructoras)

| # | Qué tiene que hacer | Estado |
|---|---|---|
| RE1 | Presupuesto con IA: describes la obra y monta capítulos, partidas y mediciones con tus precios | ✘ |
| RE2 | Certificaciones a origen que generan su factura, con IVA del 10 % en vivienda cuando corresponde | ✘ |
| RE3 | Partes de trabajo con fotos y firma del cliente, y pedidos a proveedores | ✘ |
| RE4 | Coste real de cada obra frente a lo presupuestado | ✘ |
| RE5 | Avisos de cobro automáticos | ✘ |
| RE6 | Lectura con IA de las facturas de proveedores | ✘ |
| RE7 | Facturación con VERI*FACTU | ✘ |

## Concesionario (compraventas que compran en subastas)

| # | Qué tiene que hacer | Estado |
|---|---|---|
| CO1 | Mesa de compra: puja máxima y margen neto de cada lote (transporte, puesta a punto, gestoría, garantía e impuestos) | ✘ |
| CO2 | Los lotes entran solos desde los correos de las subastas o con un clic desde el navegador | ✘ |
| CO3 | Avisos por correo, Telegram o WhatsApp de los coches que encajan con tus reglas | ✘ |
| CO4 | Stock y gastos por coche | ✘ |
| CO5 | Factura en régimen especial de bienes usados (REBU) con VERI*FACTU | ✘ |
| CO6 | Aprende de las ventas reales para afinar la puja | ✘ |

## Alojamientos (apartamentos turísticos, casas rurales, hostales y pensiones)

| # | Qué tiene que hacer | Estado |
|---|---|---|
| AL1 | Parte de viajeros que se envía solo al Ministerio del Interior (SES.Hospedajes) y comprueba que lo aceptan | ✘ |
| AL2 | DNI o pasaporte leído con una foto; aviso si falta algún dato antes del check-in | ✘ |
| AL3 | Las reservas de Airbnb, Booking y Vrbo entran solas en el calendario | ✘ |
| AL4 | Limpiezas con cada salida | ✘ |
| AL5 | Reseña pedida sola | ✘ |
| AL6 | Factura con VERI*FACTU | ✘ |

## Taller (talleres mecánicos)

| # | Qué tiene que hacer | Estado |
|---|---|---|
| TA1 | Órdenes de reparación con tablero de estados y fotos | ✔ T6 (13/12): tablero con todos los coches por estado (en recepción, esperando aceptación, en el taller, esperando piezas, listo y entregado de la última semana), quién lleva cada uno con su historia, cuánto lleva en el estado, fotos del trabajo, filtros (persona, «los míos», sin nadie, texto, con retraso) y avisos con su artículo: retraso frente a la entrega prevista (art. 14.2.f y 14.7.1.e), validez del presupuesto (14.1) y sin resguardo (14.7); en la tablet y en la pantalla grande (sesión que solo lee el tablero, sin nombres, importes ni fotos) (`tests/centros/test_taller_t6.py`, capturas `t6-*` en `docs/informes/capturas/2026-12-13/`). Desde T5: la orden con sus estados, historia y pasos permitidos (`test_taller_t5.py`) |
| TA2 | Recepción del coche en la tablet con firma del cliente | ◐ T3 (12/12): recibir el coche abre su orden con kilómetros, combustible y motivo; inspección, fotos y firma con el dedo con su huella; si el cliente no está, se apunta por qué no firma (`tests/centros/test_taller_t3.py`, capturas `t3-*`). Desde T4 (12/12), la misma pantalla lleva a «Presupuesto y depósito» (presupuesto, renuncia y resguardo con sus firmas). Falta medirla en la prueba de extremo a extremo (TP2) |
| TA3 | Siniestros y peritaciones: factura a la aseguradora y franquicia al cliente | ✘ |
| TA4 | Avisos solos por correo: ITV, revisión, coche listo y facturas sin cobrar | ✘ |
| TA5 | Facturación con VERI*FACTU | ✘ |

**Añadido el 10/12/2026 (G5, sin construir nada).** Lo de arriba es lo que promete el competidor; esto es lo que falta para el listón de 10.000 €: lo que obliga la ley a cualquier taller (si el programa no lo hace, el taller lo hace en papel) y lo que traen los programas de taller conocidos. Cada línea dice de dónde sale; las fuentes, al final.

| # | Qué tiene que hacer | De dónde sale | Estado |
|---|---|---|---|
| TA6 | **Presupuesto previo escrito** con todo lo que pide la ley (NIF y domicilio del taller, cliente, marca, modelo, matrícula y kilómetros, reparaciones con precio desglosado, fecha prevista de entrega, validez, firma del taller y hueco para la aceptación del cliente), validez de al menos 12 días hábiles, aceptado con la firma en la tablet; o **renuncia** al presupuesto, también firmada | RD 1457/1986, art. 14.1, 14.2 y 14.5 | ✔ T4 (12/12): «Presupuesto y depósito» desde la recepción: trabajos de mano de obra y piezas, presupuesto `PT-año-0001` con cada apartado del art. 14.2 (a a h), validez de 12 días hábiles como mínimo (sin sábados, domingos ni festivos del taller), firma del taller y aceptación con la firma del cliente o de quien venga en su nombre dentro de la validez; o renuncia firmada. Sin una de las dos no se puede trabajar (art. 14.5). Lo presentado no cambia ni se borra (lo protege la base) y las huellas se comprueban (`tests/centros/test_taller_t4.py`, capturas `t4-*`; texto del artículo en [taller/normativa.md](taller/normativa.md)). Falta: el coste del presupuesto (14.3, normas de desarrollo no leídas) |
| TA7 | **Resguardo de depósito** al dejar el coche (para presupuesto o para reparación), con su contenido legal; si hay presupuesto firmado por los dos, hace de resguardo. Sin resguardo no se entrega el coche: la pantalla de entrega lo pide | RD 1457/1986, art. 14.7 | ✔ T4 (12/12) y T5 (13/12): resguardo `RD-año-0001` con el contenido del art. 14.7.1 (a a f), para presupuesto o para la reparación ya aceptada, firmado por el taller; el presupuesto aceptado hace de resguardo y no deja emitir otro. `puede_entregar` dice si falta. Desde T5, la pantalla de entrega lo pide: se enseña el resguardo o el presupuesto firmado (14.7.2) o, si se ha perdido, se apunta cómo se identifica quien lo recoge (14.7.3); firma quien lo recoge y la entrega no cambia; sin resguardo no se entrega y, si no aceptó, se devuelve sin reparar (14.4) (`tests/centros/test_taller_t5.py`, capturas `t5-entrega*`) |
| TA8 | **Aceptación por partes**: cada trabajo del presupuesto se acepta o se rechaza; con uno aceptado, la orden pasa a «en el taller». Lo rechazado se guarda y se ofrece en la siguiente visita de ese coche | Tekmetric (tablero y DVI) | ✔ T5 (13/12): el cliente marca qué acepta al firmar; el documento dice qué acepta, qué no y el importe aceptado (se comprueba recomponiéndolo); con uno aceptado, al taller; lo decidido no cambia (la base). Lo que rechazó sale en «Rechazado en otras visitas» la próxima vez que entra el coche y se añade con un toque, una vez; lo que quitó el taller no (`tests/centros/test_taller_t5.py`, captura `t5-acepta-por-partes`) |
| TA9 | **Averías ocultas**: ampliación con su importe, aviso al cliente con la cuenta atrás de 48 horas a la vista, y no se repara sin su conformidad expresa apuntada (quién, cómo y cuándo). Si no la acepta, consta en la factura | RD 1457/1986, art. 14.6 y 16.6 | ◐ T9 (13/12): «Averías ocultas» en la orden: cualquiera del equipo apunta lo que aparece con el coche en el taller (con la conformidad del art. 14.5), con su importe con IVA; corre la **cuenta atrás de 48 horas** (en la orden y en el tablero); recepción o el jefe de taller apuntan quién avisó, cómo y cuándo, con el texto del aviso que lleva el importe (pasadas las 48 horas se apunta igual, marcado fuera de plazo); la respuesta solo después del aviso, con quién, cómo y cuándo, y firma con el dedo si está delante. Solo con la conformidad la avería pasa a trabajo aceptado (el mecánico la empieza o se pide la pieza); con una sin responder la orden no pasa a «listo». Nada cambia ni se borra (la base). Texto del 14.6 citado en código y prueba (`tests/centros/test_taller_t9.py`, capturas `t9-averias-ocultas-*` y `t9-tablero-*`). Falta que lo rechazado conste en la factura: la factura del taller (TA12) no existe y el **art. 16.6 no se ha leído** en el BOE (permiso de noche) |
| TA10 | **Ficha del vehículo** por matrícula o bastidor: dueño (puede cambiar sin perder el historial), kilómetros de cada entrada, todas sus órdenes, fotos e inspecciones, y fechas de próxima ITV y revisión apuntadas a mano (el programa no las calcula: no se ha leído la norma de la ITV). Búsqueda global por matrícula desde cualquier pantalla | Vroomly y Tekmetric (historial por vehículo); P2 del listón de centros | ◐ T2 (12/12): ficha con matrícula o bastidor, dueños con su historia, kilómetros (cada lectura se queda; se corrigen), lista de órdenes, ITV y revisión a mano, búsqueda por matrícula en el buscador de arriba e importar vehículos (`tests/centros/test_taller_t2.py`, capturas `t2-*` en `docs/informes/capturas/2026-12-11/`). Faltaban fotos e inspecciones y los kilómetros de cada entrada: desde T3 (12/12) cada recepción apunta sus kilómetros en la ficha y sus fotos e inspección van en su orden; falta verlas juntas en la ficha del coche (hoy se abren orden a orden) |
| TA11 | **Inspección en la recepción** con plantilla propia del taller (lista de puntos con «bien», «vigilar» o «cambiar»), fotos de los daños que ya trae, nivel de combustible y kilómetros; lo que sale en «cambiar» pasa al presupuesto con un toque | Tekmetric (inspección digital); completa TA2 | ✔ T3 (12/12): plantilla del taller en Gestión › Inspección (copiada al abrir cada recepción), «bien», «vigilar» o «cambiar» con nota, fotos con su zona, combustible en cuartos, kilómetros en la ficha del coche y «Al presupuesto» con un servicio o por horas (`tests/centros/test_taller_t3.py`, capturas `t3-*` en `docs/informes/capturas/2026-12-11/`) |
| TA12 | **Factura desglosada** como pide la ley: piezas, mano de obra con las horas y cualquier otro cargo, cada uno con su importe; piezas usadas o reacondicionadas solo con conformidad escrita del cliente, y casilla de «piezas sustituidas entregadas» o «el cliente no las quiere» | RD 1457/1986, art. 15.1, 9.1 y 9.5 | ✘ |
| TA13 | **Garantía de cada reparación**: 3 meses o 2.000 km como mínimo (15 días o 2.000 km en industriales; si la pieza tiene más, manda esa), aviso en la recepción si el coche vuelve dentro de garantía, y la reparación en garantía sale a 0 € con su motivo | RD 1457/1986, art. 16.2 a 16.4 | ◐ T9 (13/12): plazo de garantía del taller (meses, kilómetros o los dos) en Gestión › Garantía y estancia; **el programa no trae ninguno**. Al entregar una reparación se copia en la orden (cambiarlo luego no cambia lo dado; vence con lo primero que llegue); cuando el coche vuelve, la orden avisa de qué sigue en garantía con lo que queda en días y kilómetros, y el trabajo en garantía se apunta **a 0 €** con la orden de la que es garantía y el motivo (la base no deja otra cosa) (`tests/centros/test_taller_t9.py`, capturas `t9-garantia-*` y `t9-ajustes-*`). Falta leer el **art. 16** en el BOE (permiso de noche): hasta entonces no se cita, no hay mínimo de 3 meses o 2.000 km que el taller no pueda bajar ni garantía propia de la pieza |
| TA14 | **Recambios**: pedir al proveedor desde la orden, estado «esperando piezas», entrada en el almacén con proveedor, factura y precio (el taller tiene que poder justificar el origen y precio de cada recambio) | RD 1457/1986, art. 9.6; Tekmetric («Waiting on Parts»); Vroomly (pedir piezas desde la cita) | ◐ T8 (13/12): hecho todo lo de la fila: proveedores, pedir cada pieza aceptada desde la orden (art. 14.5), «esperando piezas» al pedir y vuelta sola al taller con la última, entrada con número y fecha de la factura y coste sin IVA que no cambian, origen de cada pieza en la orden y margen por pieza y por proveedor para el jefe de taller (`tests/centros/test_taller_t8.py`, capturas `t8-*`). Falta leer en el BOE el **art. 9.6** (la lectura pedía un permiso de noche): hasta entonces no se cita y la fila no pasa a ✔ |
| TA15 | **Tablero del mecánico** en la tablet: sus trabajos, empezar y parar cada uno, horas previstas frente a reales; en informes, horas facturadas frente a horas trabajadas por mecánico | Tekmetric (Tech Board y tiempos en la tarjeta) | ✔ T7 (13/12): «Taller › Mi trabajo» en la tablet: lo que tiene en marcha con su reloj, sus coches y los que no lleva nadie, cada trabajo de mano de obra con previsto y real; empezar, parar y terminar (un reloj por persona; empezar otro para el anterior; quien empieza un coche sin nadie se lo queda). Solo con el coche en el taller y el trabajo aceptado o la renuncia firmada (art. 14.5); al salir la orden del taller, sus relojes se paran solos. «Taller › Horas» (jefe de taller): horas en coches, previstas (lo que se cobra) frente a reales de lo terminado por mecánico, lo que se pierde en cada trabajo y quién está con qué ahora, con «parar o corregir la hora» con nota. Los tiempos no se cambian ni se borran (la base). Sin nombres de clientes ni importes en la tablet del mecánico (`tests/centros/test_taller_t7.py`, capturas `t7-*`) |
| TA16 | **Estancia**: si el cliente no decide o no recoge en 3 días hábiles desde que se le avisa, el programa cuenta los días que pasan de ese plazo y propone el cargo; nunca lo cobra solo | RD 1457/1986, art. 15.2 | ◐ T9 (13/12): se apunta cuándo y cómo se avisó al cliente para que decida el presupuesto o recoja el coche (no se envía nada); pasados los días hábiles que escribe el taller, el programa cuenta los días hasta que decide o recoge y **propone** el cargo con el precio por día del taller; nunca lo cobra solo (no hay función que lo cargue) (`tests/centros/test_taller_t9.py`, captura `t9-estancia-*`). Falta leer el **art. 15.2** en el BOE (permiso de noche): el plazo de 3 días hábiles no viene puesto y cómo se cuentan los días está por confirmar |

**Estado real de TA1 a TA16 a 13/12/2026 (tras T9):** ✔ TA1, TA6, TA7, TA8, TA11 y TA15 (6); ◐ TA2, TA9, TA10, TA13, TA14 y TA16 (6); ✘ TA3, TA4, TA5 y TA12 (4). Cuatro de los ◐ (TA9, TA13, TA14 y TA16) esperan solo a leer en el BOE los arts. 9.6, 15 y 16 del RD 1457/1986, que pidieron un permiso que nadie podía dar de noche; TA2 espera a la prueba de extremo a extremo (TP2) y TA10 a ver fotos e inspecciones juntas en la ficha del coche. Lo ✘ es facturación (TA5, TA12), siniestros (TA3) y avisos por correo (TA4). TP1 a TP5, sin empezar.

### Listón de producto del Taller (como P1 a P5 de centros)
| # | Qué tiene que hacer | Estado |
|---|---|---|
| TP1 | Pantalla «Hoy» del taller: coches dentro por estado (esperando aceptación, en el taller, esperando piezas, listos), entregas de hoy, averías ocultas con la cuenta atrás, pendiente de cobrar y caja | ✘ |
| TP2 | Recepción de un coche (cliente nuevo, inspección, fotos, presupuesto y firma) en menos de 5 minutos en la tablet, medido en la prueba de extremo a extremo | ✘ |
| TP3 | Demo rica e inventada: unos 60 coches, órdenes de varias semanas en todos los estados, dos siniestros con su aseguradora, recambios pedidos y un coche en garantía | ✘ |
| TP4 | Recorrido de un día entero como recepción, jefe de taller y mecánico, con capturas en 1440 y 820 | ✘ |
| TP5 | Revisión «¿parece un producto de 10.000 €?» por una persona, mejor un dueño de taller | ✘ |

### Lo que este programa no promete (y por qué)
- **Datos del coche por la matrícula** (marca, modelo, bastidor): necesitan un servicio de pago de terceros; no se ha leído ninguno. Se escriben a mano o se importan.
- **Conexión con las plataformas de peritación** que usan las aseguradoras: son cerradas; no se ha leído su documentación. TA3 guarda la valoración del perito a mano.
- **Normativa de talleres de cada comunidad autónoma**: varias tienen la suya además del RD 1457/1986; no se ha leído ninguna. Pendiente de revisión legal antes de vender.
- **Aceptación a distancia** (el cliente aprueba desde su móvil): necesita el puente de la fase E. Mientras, se acepta en la tablet o por teléfono, y una aceptación por teléfono se apunta con quién, cuándo y cómo; si vale como «conformidad expresa» del art. 14.6 lo dice el abogado.

### Fuentes del Taller (leídas el 10/12/2026)
- Real Decreto 1457/1986, texto consolidado del BOE (última modificación que figura: 20/06/2020): https://boe.es/buscar/pdf/1986/BOE-A-1986-18896-consolidado.pdf. Leídos literalmente los artículos 1 a 17; el final del 17 al 20 y el anexo III no se leyeron completos.
- Tekmetric, inspección digital: https://tekmetric.com/digital-vehicle-inspection
- Tekmetric, tablero de trabajos (artículo de 06/09/2023; puede no reflejar la versión actual): https://www.tekmetric.com/post/repairs-management-software-job-board
- Vroomly, programa para taller mecánico: https://www.vroomly.com/es/professionals/fonctionnalites/programa-taller-mecanico
- No se pudo leer el módulo de taller de Odoo (`es_taller_ordenes`): la página dio error.
