# Catálogo de herramientas de Esclusa

Qué hace cada programa y servicio que ha construido o planificado la oficina, con su estado real según las listas de terminado (`servicios/*/TERMINADO.md`) a 24/12/2026. Que coincidan lo comprueba `tests/test_catalogo.py`. Para preparar precios: el precio del competidor es **lo que él publica** (Saasophy, pago único más IVA, leído el 03/12/2026, [análisis](../servicios/00-analisis-competidor.md)); **Esclusa no tiene ningún precio propio todavía**.

Estados: ✔ hecho con prueba · ◐ a medias (casi siempre por algo de fuera: VERI*FACTU, asesor, abogado) · ✘ sin hacer.

## Resumen

| Familia | Programa | Qué es, en una línea | Hecho | Precio del competidor |
|---|---|---|---|---|
| Clínicas y centros | Común a los ocho | Base común de los ocho centros: agenda, fichas, caja, facturas, bonos, stock, avisos, informes y copias | 22 de 23 (+1 a medias) | — |
| Clínicas y centros | Listón de producto | Calidad común a los ocho: pantalla «Hoy», búsqueda global, estados cuidados, demo rica | 4 de 5 (+1 a medias) | — |
| Clínicas y centros | Peluquería | Peluquerías y barberías: fórmulas de color, caja táctil, comisiones | 5 de 6 (+1 a medias) | 790 € |
| Clínicas y centros | Estética | Estética y medicina estética: cabinas, fotos antes y después, bonos, consentimientos | 5 de 6 (+1 a medias) | 1.190 € |
| Clínicas y centros | Dental | Clínicas dentales: odontograma, plan de tratamiento a presupuesto, facturación exenta | 6 de 7 (+1 a medias) | 1.690 € |
| Clínicas y centros | Fisio | Fisioterapia: escala de dolor, planes de ejercicios, bonos, punción seca | 5 de 6 (+1 a medias) | 1.290 € |
| Clínicas y centros | Psicología | Psicología: notas confidenciales, videollamada, tareas, consentimientos de menores | 4 de 5 (+1 a medias) | 990 € |
| Clínicas y centros | Nutrición | Nutrición: mediciones con gráfica, planes de dieta, consulta online | 3 de 4 (+1 a medias) | 890 € |
| Clínicas y centros | Veterinaria | Veterinarias: animales con su cartilla de vacunas, quirófano, pienso | 3 de 4 (+1 a medias) | 1.490 € |
| Clínicas y centros | Fit | Gimnasios y estudios: clases con plazas, reservas de socios, cuotas con remesa SEPA | 3 de 5 (+2 a medias) | 1.190 € |
| Oficios | Reformas | Empresas de reformas: banco de precios, presupuesto por capítulos, certificaciones, partes, coste real | 12 de 20 (+4 a medias) | 990 € |
| Oficios | Concesionario | Compraventa de coches en subastas: puja máxima, stock, factura REBU | 0 de 18 (+17 a medias) | 1.490 € |
| Oficios | Alojamientos | Apartamentos turísticos y casas rurales: reservas, parte de viajeros, calendarios, limpiezas | 11 de 21 (+9 a medias) | 790 € |
| Oficios | Taller | Talleres mecánicos: órdenes, presupuesto legal, averías ocultas, garantía, recambios, mecánico | 14 de 21 (+6 a medias) | 1.490 € |
| Empresas y autónomos | Gestión | Autónomos y pymes: facturas, gastos e impuestos (303, 130, 111) | 9 de 16 (+5 a medias) | 650 € |
| Empresas y autónomos | Facturas | Facturas de proveedor: las electrónicas se leen solas; PDF y fotos, a mano | 4 de 6 (+2 a medias) | 450 € |
| Empresas y autónomos | Presupuestos | Presupuestos con IA a partir de la descripción | 13 de 16 (+2 a medias) | 350 € |
| Complementos con IA | Recepcionista | Contesta por escrito y con reglas: da, cambia y anula citas, dice cómo va el coche y deja recados; falta la voz y conectar un canal | 0 de 5 (+5 a medias) | 690 € |
| Complementos con IA | Lectura IA | Complemento de Gestión: rellena gastos desde el PDF | 2 de 4 (+1 a medias) | 190 € |
| Hostelería | Carta y alérgenos | Bares y restaurantes: alérgenos por receta, carta con versiones y alergias de una mesa | 5 de 5 | — |
| Hostelería | Escandallo, compras y almacén | Bares y restaurantes: coste y margen de cada plato, qué pedir a cada proveedor, recepción con temperatura, lote y caducidad, recuento, mermas y ventas del TPV | 6 de 6 | — |
| Hostelería | APPCC del día | Bares y restaurantes: temperaturas, enfriado, limpieza, comidas testigo y carpeta para la inspección | 6 de 6 | — |
| Hostelería | Personal: turnos y registro de jornada | Bares y restaurantes: cuadrante con avisos del Estatuto de los Trabajadores, fichar con PIN, correcciones con rastro y previsto frente a hecho | 2 de 3 (+1 a medias) | — |
| Hostelería | Sala y reservas | Bares y restaurantes: reservas por teléfono con las alergias cruzadas con la carta, plano de mesas, lista de espera y grupos con menú cerrado | 3 de 3 | — |
| Hostelería | Listón de producto de Hostelería | Bares y restaurantes: pantalla «Hoy», demo y recorrido de un día; falta que lo mire un dueño | 2 de 5 (+2 a medias) | — |
| Hostelería | Hostelería (5 módulos) | Los cinco están empezados | 0 de 0 | — |

Clínicas y centros es **un solo programa** con un perfil por sector; Taller, Reformas y Alojamientos son perfiles del mismo programa (D-051). Concesionario, Presupuestos y Gestión también, y están **sin activar**: esperan a los socios. El competidor también vende un solo instalador para los ocho centros.

## Qué hace cada programa, punto por punto

### Clínicas y centros

**Común a los ocho**

- ✔ Primer arranque en menos de 3 minutos: sector, datos del centro, equipo con PIN, horario y salas
- ✔ Entrar con PIN por persona; bloqueo tras fallos; cierre por inactividad
- ✔ Roles: dirección, recepción, profesional, con permisos por pantalla y API
- ✔ Agenda de día y de semana por profesional y por sala, sin dobles citas, buscar hueco, arrastrar y mover con botones
- ✔ Estados de la cita: pendiente, confirmada, llegó, hecha, no vino, anulada; color y filtro
- ✔ Lista de espera que propone a quién avisar cuando se libera un hueco
- ✔ Recordatorio por correo la víspera y enlace de WhatsApp «con un toque» (el mensaje se abre listo en WhatsApp; nada se envía solo)
- ✔ Avisos automáticos con interruptor: cumpleaños, clientes que llevan tiempo sin venir, reseña en Google, facturas sin cobrar
- ✔ Fichas de cliente con búsqueda rápida, alergias y avisos visibles en la agenda, fotos y documentos, historial
- ✔ Consentimientos firmados con el dedo en la tablet; PDF con firma, fecha y hora en la ficha
- ✔ Bonos de sesiones: vender, gastar, ver lo que queda
- ✔ Caja: cobrar servicios y productos, varias formas de pago, ticket o factura, anular, cierre del día con descuadre
- ✔ Facturación: series, simplificada y completa, rectificativa, exención por servicio, libro para la gestoría
- ◐ VERI*FACTU: huella encadenada, QR en el ticket y la factura, envío con el certificado del cliente
- ✔ Gastos e impuestos del centro (gastos por categoría, IVA trimestral orientativo)
- ✔ Productos y stock con mínimo y aviso; ventas que descuentan
- ✔ Comisiones del equipo por servicios y producto, en pantalla
- ✔ Gestión desde la pantalla: equipo, servicios y precios, horario y festivos, salas, plantillas
- ✔ Informes: facturación por profesional y servicio, ocupación, clientes nuevos
- ✔ Copias cada noche a una carpeta, 30 días, restaurar
- ✔ Tablets y móviles por la wifi con QR para entrar
- ✔ Importar clientes desde Excel o CSV; exportar todo
- ✔ Estilo de ESTILO.md en todas las pantallas, en ordenador y tablet

**Listón de producto**

- ✔ Pantalla «Hoy» al entrar: citas del día, llegadas, pendiente de cobrar, avisos y caja
- ✔ Búsqueda global de clientes desde cualquier pantalla y atajos de teclado en recepción
- ✔ Confirmaciones, estados de carga, vacío y error cuidados; confirmar o deshacer antes de borrar o anular
- ✔ Datos de demostración ricos e inventados (semanas de citas, historial, bonos, tickets, facturas)
- ◐ Revisión «¿parece un producto de 10.000 €?» con capturas en ordenador y tablet: quien paga 2.000 € siente que se lleva una ganga

**Peluquería** · competidor: 790 €

- ✔ Agenda con recordatorios, felicitaciones y reseñas en Google automáticas (N7, N8)
- ✔ Ficha técnica con la fórmula de color de cada visita, comparable con las anteriores
- ✔ Caja rápida táctil con servicios, productos y bonos a un toque
- ✔ Stock de producto con aviso de mínimo
- ✔ Comisiones del equipo en pantalla
- ◐ Facturación con VERI*FACTU e impuestos (N13 a N15)

**Estética** · competidor: 1.190 €

- ✔ Agenda por profesional y por cabina, con recordatorios y reseñas
- ✔ Ficha con datos de salud (contraindicaciones), notas de cada sesión y fotos antes y después comparables lado a lado
- ✔ Bonos de sesiones: vender, gastar, ver lo que queda
- ✔ Venta de productos con stock y comisiones del equipo
- ✔ Consentimientos firmados en la tablet (láser, peeling, micropigmentación)
- ◐ Facturación con VERI*FACTU e impuestos (N13 a N15)

**Dental** · competidor: 1.690 €

- ✔ Agenda por doctor y por gabinete, sin dobles citas, recordatorios por correo y WhatsApp
- ✔ Historia clínica y odontograma visual por pieza y cara, con historial
- ✔ Plan de tratamiento que pasa a presupuesto con un clic; lo hecho y lo pendiente en la ficha
- ✔ Presupuesto en PDF para el paciente y firma de aceptación
- ✔ Consentimientos firmados en la tablet y fotos clínicas
- ◐ Caja, facturación exenta de IVA y VERI*FACTU, gastos, impuestos y correo
- ✔ Avisos de alergias y anticoagulantes en la cita

**Fisio** · competidor: 1.290 €

- ✔ Agenda por fisioterapeuta y por box con recordatorios
- ✔ Historia clínica con escala de dolor y su evolución en gráfica
- ✔ Planes de ejercicios para enviar por WhatsApp o en PDF
- ✔ Bonos de sesiones: vender, gastar, ver lo que queda
- ✔ Consentimientos, también de punción seca, en la tablet
- ◐ Facturación exenta con VERI*FACTU

**Psicología** · competidor: 990 €

- ✔ Notas de sesión confidenciales: solo las ve quien las escribe, ni la dirección
- ✔ Sesiones online por videollamada con un clic (enlace configurable)
- ✔ Tareas para el paciente por WhatsApp o en PDF, y bonos
- ✔ Consentimientos de menores (dos progenitores) y de terapia online
- ◐ Facturación exenta con VERI*FACTU

**Nutrición** · competidor: 890 €

- ✔ Mediciones (peso, grasa, músculo, perímetros) con gráfica e IMC
- ✔ Planes de dieta y menús por WhatsApp o en PDF
- ✔ Consultas online por videollamada y bonos de revisiones
- ◐ Agenda con recordatorios y facturación exenta con VERI*FACTU

**Veterinaria** · competidor: 1.490 €

- ✔ Clientes con sus animales: especie, raza, chip, peso e historia
- ✔ Cartilla de vacunas con aviso por WhatsApp cuando toca
- ✔ Agenda por veterinario y quirófano; autorizaciones de cirugía en la tablet
- ◐ Caja con pienso y antiparasitarios, stock y VERI*FACTU (con IVA)

**Fit** · competidor: 1.190 €

- ✔ Horario de clases con plazas, reservas, lista de espera y asistencia
- ✔ Reserva online de clases para los socios
- ◐ Cuotas mensuales con factura y remesa SEPA (fichero para el banco)
- ✔ Recibos devueltos, tarifas y entrenamientos personales
- ◐ VERI*FACTU: huella encadenada, QR en el ticket y la factura, envío con el certificado del cliente

### Oficios

**Reformas** · competidor: 990 €

- ✘ Presupuesto con IA: describes la obra y monta capítulos, partidas y mediciones con tus precios
- ✔ Certificaciones a origen que generan su factura, con IVA del 10 % en vivienda cuando corresponde (cuándo corresponde: RE11)
- ✔ Partes de trabajo con fotos y firma del cliente, y pedidos a proveedores
- ✔ Coste real de cada obra frente a lo presupuestado
- ✔ Avisos de cobro automáticos
- ✘ Lectura con IA de las facturas de proveedores
- ◐ Facturación con VERI*FACTU e impuestos (N13 a N15)
- ✔ Banco de precios propio: partidas con código, unidad, precio sin IVA y su descompuesto (mano de obra, material, maquinaria y subcontrata), importable desde CSV y exportable
- ✔ Presupuesto a mano por capítulos, partidas y mediciones (largo, ancho, alto y unidades por línea de medición) desde el banco, con totales por capítulo, aceptación del cliente con firma en la tablet y versión imprimible. Es RE1 sin IA
- ✔ Obras con cliente, dirección, tipo (vivienda particular, comunidad, vivienda alquilada como habitual, local, obra para otra constructora), estado y fechas (inicio, fin previsto, fin real)
- ◐ IVA de cada obra comprobado con la ley: el 10 % del 91.Uno.2.10.º solo si se cumplen a la vez a) destinatario, b) vivienda terminada hace al menos dos años y c) materiales hasta el 40 % de la base, calculado con el descompuesto
- ✔ Factura de obra con lo que pide el Reglamento: precio unitario sin IVA por partida (6.1.f), tipo y cuota aparte (6.1.g y h), periodo certificado como fecha de la operación (6.1.i), base por tipo si hay dos (6.2.c)
- ◐ Inversión del sujeto pasivo cuando la empresa trabaja como subcontratista de otra en una construcción o rehabilitación: factura sin cuota, con NIF del destinatario y la mención «inversión del sujeto pasivo»
- ✔ Subcontratas por obra: quién hace qué partida, su presupuesto y sus facturas, que cuentan en el coste real (RE4)
- ✘ Importar y exportar BC3 (FIEBDC-3), el formato con el que se pasan presupuestos y bancos de precios entre programas
- ✔ Pantalla «Hoy» de la empresa de reformas: obras en curso por estado, partes de hoy y los que faltan, certificaciones por emitir este mes, obras con desvío (RE4), pendiente de cobrar y caja
- ◐ Presupuesto de una reforma de baño (unas 20 partidas en 5 capítulos) desde el banco de precios, aceptado y firmado, medido en la prueba de extremo a extremo en la tablet y en el ordenador (objetivo de partida, hipótesis: menos de 15…
- ✔ Demo rica e inventada: una empresa de reformas, unas 12 obras en todos los estados, banco de unas 150 partidas, certificaciones de varios meses, partes con fotos, pedidos, una obra con desvío, una al 10 %, una que no llega al 10 %…
- ✔ Recorrido de un día entero como dueño, jefe de obra y oficina, con capturas en 1440 y 820
- ✘ Revisión «¿parece un producto de 10.000 €?» con capturas en ordenador y tablet: quien paga 2.000 € siente que se lleva una ganga

**Concesionario** · competidor: 1.490 €

- ◐ Mesa de compra: puja máxima y margen neto de cada lote (transporte, puesta a punto, gestoría, garantía e impuestos)
- ◐ Los lotes entran desde el archivo que se baja de la subasta (solos, no: depende de la fase E)
- ◐ Los coches que encajan con lo que buscas, con el aviso para copiar (no se manda solo)
- ◐ Stock y gastos por coche: entrada con su documento de compra, gastos con su IVA, coste real, días en stock y precio de venta
- ◐ Factura en régimen especial de bienes usados (REBU) con VERI*FACTU: base sobre el margen y sin desglosar la cuota
- ◐ Aprende de las ventas reales para afinar la puja: lo previsto en la mesa contra lo que pasó (precio, gastos y días), con cuentas y no con IA, y desde un mínimo de ventas
- ◐ Qué régimen de IVA cabe en cada coche según cómo se compró
- ◐ Libro registro del REBU con los siete datos que pide el Reglamento del IVA
- ◐ El año para vender: aviso antes de que se cumpla un año desde la compra (ITP y DGT)
- ◐ Documentos de cada coche con su fecha (permiso, ficha técnica, contrato o factura de compra, ITV, informe de la DGT) y lo que falta para poder venderlo
- ◐ Señal y reserva: el coche queda reservado, con importe, plazo y qué pasa si no se compra; se avisa de que un pago a cuenta devenga IVA y pide factura
- ◐ Entrega y garantía: tres años a un consumidor, o lo pactado por escrito y nunca menos de uno
- ◐ Margen real de cada coche vendido: venta menos compra, gastos e IVA, y resumen del mes
- ◐ Pantalla «Hoy» por rol: el dueño ve lotes por decidir, coches parados, el año que vence y el dinero metido en stock; Administración, papeles, señales y entregas; el comercial, su stock y sus entregas, sin precios de compra ni márgenes
- ◐ De un lote a la puja máxima en menos de un minuto, medido (objetivo de partida, hipótesis)
- ◐ Demo rica e inventada («Coches Ejemplo»): lotes de los dos regímenes, stock con coches recién llegados y parados, uno reservado, ventas en REBU y en general, una con pérdida y una garantía abierta; `GUIA.md`
- ◐ Recorrido de un día como dueño, comercial y Administración, con capturas en 1440 y 820
- ✘ Revisión «¿parece un producto de 10.000 €?» por una persona, mejor un compraventa

**Alojamientos** · competidor: 790 €

- ◐ Parte de viajeros que se envía solo al Ministerio del Interior (SES.Hospedajes) y comprueba que lo aceptan
- ◐ DNI o pasaporte leído con una foto; aviso si falta algún dato antes del check-in
- ◐ Las reservas de Airbnb, Booking y Vrbo entran solas en el calendario
- ✔ Limpiezas con cada salida
- ◐ Reseña pedida sola
- ◐ Factura con VERI*FACTU
- ✔ Alojamiento y unidades: el alojamiento dice si es profesional o no (anexo I A o B del RD 933/2021) y lleva los datos de los incisos 1 y 2 (titular y establecimiento, con la URL del anuncio)
- ✔ Reservas a mano sin solapes: unidad, titular, llegada y salida con hora, número de viajeros, precio, origen (directa, Airbnb, Booking, Vrbo, otra) y número de referencia
- ✔ Ficha de cada viajero con el anexo I (A.3 o B.3 según el alojamiento) y «falta para el parte» calculado del anexo, con el inciso citado
- ✔ Los dos plazos de 24 horas del art. 6.3: al reservar, cambiar o anular, y a la llegada. Cuenta atrás por reserva, aviso en «Hoy» de lo que vence y registro de cuándo se comunicó (a mano, con el justificante que dé la plataforma)
- ✔ Firma del parte en la tablet por cada viajero de 14 años o más (reutiliza la firma de los consentimientos)
- ◐ Conservación de tres años desde la salida y propuesta de borrado pasado el plazo (lo confirma el dueño); el no profesional, según el abogado
- ◐ Datos del pago del anexo I A.4.d (tipo, titular, fecha) sin guardar el número completo de la tarjeta hasta que lo diga el abogado
- ◐ Exportar el calendario propio en .ics por unidad (para pegarlo en Airbnb, Booking o Vrbo) e importar el suyo desde archivo, con aviso de solape y sin duplicar al reimportar (por UID); el enlace, preparado y apagado hasta decidir D-044
- ✔ Limpieza por salida con checklist y fotos, asignada a una persona de limpieza que la ve en el móvil sin datos de los viajeros ni importes, y estado de la unidad (sucia, limpiando, lista)
- ✔ IVA de cada reserva con la ley: desde el 1/12/2026, apartamento o vivienda amueblados de 30 noches o menos, o con servicios hoteleros, al 10 % (91.Uno.2.2.º, que remite al 20.Uno.23.º e'), salvo la vivienda habitual del dueño
- ✔ Pantalla «Hoy» al entrar: llegadas y salidas por unidad, partes que vencen o a los que les falta un dato, limpiezas por hacer y solapes
- ◐ Llegada de una familia de cuatro (dos menores, uno de menos de 14) con los cuatro partes completos y firmados, medida en la tablet (objetivo de partida, hipótesis: menos de 5 minutos)
- ✔ Demo rica e inventada: un dueño con 6 unidades, unos dos meses de reservas de todos los orígenes, un calendario importado con un solape, partes en todos los estados y limpiezas hechas y pendientes
- ✔ Recorrido de un día como dueño, recepción y limpieza, con capturas en 1440 y 820
- ✘ Revisión «¿parece un producto de 10.000 €?» con capturas en ordenador y tablet: quien paga 2.000 € siente que se lleva una ganga

**Taller** · competidor: 1.490 €

- ✔ Órdenes de reparación con tablero de estados y fotos
- ◐ Recepción del coche en la tablet con firma del cliente
- ◐ Siniestros y peritaciones: factura a la aseguradora y franquicia al cliente
- ✔ Avisos solos por correo: ITV, revisión, coche listo y facturas sin cobrar
- ◐ Facturación con VERI*FACTU e impuestos (N13 a N15)
- ✔ Presupuesto previo escrito con todo lo que pide la ley (NIF y domicilio del taller, cliente, marca, modelo, matrícula y kilómetros, reparaciones con precio desglosado, fecha prevista de entrega, validez, firma del taller y hueco para la…
- ✔ Resguardo de depósito al dejar el coche (para presupuesto o para reparación), con su contenido legal; si hay presupuesto firmado por los dos, hace de resguardo. Sin resguardo no se entrega el coche: la pantalla de entrega lo pide
- ✔ Aceptación por partes: cada trabajo del presupuesto se acepta o se rechaza; con uno aceptado, la orden pasa a «en el taller». Lo rechazado se guarda y se ofrece en la siguiente visita de ese coche
- ✔ Averías ocultas: ampliación con su importe, aviso al cliente con la cuenta atrás de 48 horas a la vista, y no se repara sin su conformidad expresa apuntada (quién, cómo y cuándo). Si no la acepta, consta en la factura
- ◐ Ficha del vehículo por matrícula o bastidor: dueño (puede cambiar sin perder el historial), kilómetros de cada entrada, todas sus órdenes, fotos e inspecciones, y fechas de próxima ITV y revisión apuntadas a mano (el programa no las…
- ✔ Inspección en la recepción con plantilla propia del taller (lista de puntos con «bien», «vigilar» o «cambiar»), fotos de los daños que ya trae, nivel de combustible y kilómetros; lo que sale en «cambiar» pasa al presupuesto con un toque
- ✔ Factura desglosada como pide la ley: piezas, mano de obra con las horas y cualquier otro cargo, cada uno con su importe
- ✔ Garantía de cada reparación: 3 meses o 2.000 km como mínimo (15 días o 2.000 km en industriales
- ✔ Recambios: pedir al proveedor desde la orden, estado «esperando piezas», entrada en el almacén con proveedor, factura y precio (el taller tiene que poder justificar el origen y precio de cada recambio)
- ✔ Tablero del mecánico en la tablet: sus trabajos, empezar y parar cada uno, horas previstas frente a reales; en informes, horas facturadas frente a horas trabajadas por mecánico
- ✔ Estancia: si el cliente no decide o no recoge en 3 días hábiles desde que se le avisa, el programa cuenta los días que pasan de ese plazo y propone el cargo; nunca lo cobra solo
- ✔ Pantalla «Hoy» del taller: coches dentro por estado (esperando aceptación, en el taller, esperando piezas, listos), entregas de hoy, averías ocultas con la cuenta atrás, pendiente de cobrar y caja
- ◐ Recepción de un coche (cliente nuevo, inspección, fotos, presupuesto y firma) en menos de 5 minutos en la tablet, medido en la prueba de extremo a extremo
- ✔ Demo rica e inventada: unos 60 coches, órdenes de varias semanas en todos los estados, dos siniestros con su aseguradora, recambios pedidos y un coche en garantía
- ◐ Recorrido de un día entero como recepción, jefe de taller y mecánico, con capturas en 1440 y 820
- ✘ Revisión «¿parece un producto de 10.000 €?» con capturas en ordenador y tablet: quien paga 2.000 € siente que se lleva una ganga

### Empresas y autónomos

**Gestión** · competidor: 650 €

- ◐ Facturas con varios tipos de IVA y retención de IRPF; VERI*FACTU, apagado
- ◐ Presupuestos con seguimiento y facturas periódicas: salen preparadas y las aprueba una persona; que se emitan solas, no
- ✘ Las facturas de proveedores que llegan por correo se registran solas (hoy, a mano)
- ◐ Avisos de cobro: el aviso sale preparado y lo manda una persona; automático, no
- ◐ Libros de ingresos y gastos para la gestoría; el IVA (303), el IRPF (130) y las retenciones (111) calculados esperan al asesor
- ✔ Factura desde el presupuesto aceptado, sin volver a teclear, con las opciones que eligió el cliente
- ✔ Rectificativa que deja facturar otra vez el mismo presupuesto
- ✔ Gastos con proveedor, NIF, número, base, cuota, retención, categoría y justificante
- ✔ Qué me deben y qué debo: vencimientos, cobros y pagos a medias
- ✔ Retención del 1 % para quien está en módulos, en el presupuesto y en la factura
- ✔ Facturar por partes: una señal ya cobrada, una parte hecha y la factura final, que descuenta lo anterior
- ✔ Pantalla «Hoy»: facturas por hacer, vencidas, pagos de la semana y gastos sin justificante
- ◐ De un presupuesto aceptado a la factura en PDF, medido (4 toques, 7 si falta el NIF; falta medir a una persona)
- ✔ Demo rica e inventada, con facturas en todos los estados
- ✔ Recorrido de un día, con capturas
- ✘ Revisión «¿parece un producto de 10.000 €?» por una persona, mejor un autónomo

**Facturas** · competidor: 450 €

- ◐ Arrastrar PDF o fotos: entran y se revisan con el papel al lado; que la IA saque los datos está hecho y apagado
- ✔ Comprueba que los importes cuadran con el total del papel; si no, no se apunta
- ◐ Todo para la gestoría en un ZIP (libros, facturas y justificantes); no lo sube a un programa contable
- ✔ Carpeta vigilada: lo que se guarda ahí aparece en la bandeja
- ✔ Lee sola la factura electrónica (Facturae y UBL), sin IA; la apunta una persona
- ✔ Programa suelto, sin presupuestos ni agenda (sin activar)

**Presupuestos** · competidor: 350 €

- ◐ Describes el trabajo y la IA prepara el presupuesto con tus tarifas (el programa no trae modelo: probado con uno simulado)
- ✔ PDF con tu logo listo para enviar
- ✔ Seguimiento: avisa de los que esperan respuesta y se recuerdan con un clic (lo manda la persona)
- ✔ Tarifas propias: servicio, unidad, precio sin IVA y grupo; importar y exportar CSV
- ✔ Presupuesto a mano: líneas, cantidad, descuentos, IVA por línea que elige el autónomo, retención y total
- ✔ Numeración propia y versiones: cambiar uno ya presentado crea otra versión y se ve qué cambió
- ✔ Validez: caduca solo y nunca se acepta por silencio; se puede repetir con precios de hoy
- ✔ Líneas opcionales que el cliente elige al firmar
- ✔ Aceptación con firma en la pantalla, con copia para el cliente
- ✔ Firma en casa del cliente: información y formulario de desistimiento
- ✔ Por qué se perdieron: motivo al rechazar y cuántos se aceptan
- ✔ Pantalla «Hoy»: esperan respuesta, caducan esta semana, recordatorios, aceptados por empezar e importe en el aire
- ◐ Un presupuesto de seis líneas, de cero a PDF, medido (falta el cronómetro con una persona)
- ✔ Demo rica e inventada: un autónomo de oficio, 41 tarifas y 25 presupuestos en todos los estados
- ✔ Recorrido de un día como titular, administración y colaborador, con capturas en 1440 y 820
- ✘ Revisión «¿parece un producto de 10.000 €?» por una persona, mejor un autónomo

### Complementos con IA

**Recepcionista** · competidor: 690 €

- ◐ Contesta con voz natural en español a cualquier hora (y dice que es una IA)
- ◐ Da, cambia y anula citas en la agenda, y recibe reservas online 24 horas
- ◐ En talleres, dice a cada cliente cómo va su coche
- ◐ Toma recados y pasa la llamada a una persona cuando hace falta
- ◐ Complemento de cualquier programa de centros, de Taller o de Reformas

**Lectura IA** · competidor: 190 €

- ✔ Adjuntar el PDF o la foto de la factura del proveedor
- ◐ Proveedor, NIF, número, fechas, IVA, retención y total, rellenos solos (hecho y apagado)
- ✔ Comprueba que los importes cuadran
- ✘ Con la clave de IA del propio cliente (el competidor dice unos 2 céntimos por factura)

### Hostelería

**Carta y alérgenos**

- ✔ Ingredientes con sus alérgenos marcados a mano contra los 14 puntos del anexo II del Reglamento 1169/2011, con su nombre del anexo y sus excepciones como nota (copiado literal en normativa.md el 13/12/2026, L1)
- ✔ Platos con su receta (escandallo, HO7): los alérgenos del plato se heredan de sus ingredientes y subrecetas
- ✔ Carta con alérgenos para sala: en pantalla (tablet del camarero) y en papel, en castellano como mínimo, con fecha de versión
- ✔ Cartel y frases obligatorias listos para imprimir: dónde se consulta la información de alérgenos o que se pregunte al personal (en cada zona de venta), y que el cliente puede llevarse lo que no ha consumido (salvo bufé libre)
- ✔ Consulta rápida en sala: el camarero marca las alergias de la mesa y ve qué platos puede tomar y cuáles no, con el motivo

**Escandallo, compras y almacén**

- ✔ Proveedores y productos con unidad de compra y de receta (caja de 6 kg frente a gramos), precio del último albarán e historial de precios
- ✔ Escandallo de cada plato: ingredientes con cantidad y merma, coste por ración con el último precio, precio de carta y margen; aviso si el margen baja de lo que pone el dueño
- ✔ Pedido a proveedor sugerido desde el mínimo y lo previsto; se envía por correo o WhatsApp con un toque (nada sale solo)
- ✔ Recepción de mercancía: lo que llega frente a lo pedido, temperatura de llegada de refrigerados y congelados con aviso fuera de rango, lote y caducidad, y entrada en el almacén
- ✔ Ventas del TPV importadas (CSV o Excel del cierre del día) para descontar ingredientes y calcular el coste real de la semana. Sin conexión en directo con ningún TPV
- ✔ Inventario y mermas: recuento con la tablet, diferencia con lo teórico y mermas con motivo

**APPCC del día**

- ✔ Plan del local: puntos de control propios (cámaras, abatidor, baño maría, freidoras…) con su límite, la persona responsable y la frecuencia
- ✔ Registro del día en la tablet de cocina: cada punto con su lectura, quién y cuándo; fuera de límite pide la medida correctora; lo apuntado no se cambia (se corrige con otra lectura con nota)
- ✔ Enfriado y recalentado: de 60 °C a 10 °C en menos de dos horas y 74 °C durante 15 segundos en menos de una hora desde la cámara, con cuenta atrás y aviso
- ✔ Limpieza y desinfección por zonas con su plantilla y firma de quien la hace
- ✔ Comidas testigo solo cuando tocan (eventos de más de 40 personas por encargo, colectividades, comedores con menú común): etiqueta con fecha, 100 g, siete días, y aviso al tirarla
- ✔ Carpeta para la inspección: registros de temperaturas, limpieza, recepción y carta con alérgenos de un periodo, en PDF con su huella, a dos toques

**Personal: turnos y registro de jornada**

- ✔ Cuadrante semanal por puesto (cocina, sala, barra), con turnos partidos, copiar semana y aviso si hay menos de 12 horas entre jornadas, más de 9 horas de trabajo efectivo en un día o un menor con más de 8
- ◐ Registro de jornada: cada persona apunta inicio y fin (y pausas) en la tablet con su PIN; corregir deja rastro; se guarda cuatro años y se exporta para la persona, sus representantes o la Inspección
- ✔ Previsto frente a hecho: horas del cuadrante frente a horas registradas por persona y semana; nunca calcula nóminas

**Sala y reservas**

- ✔ Reservas por teléfono y en el local por servicio (comida, cena) y zona, con comensales, alergias avisadas y nota; confirmación por WhatsApp con un toque la víspera; lista de espera
- ✔ Plano de mesas sencillo por zona, con mesas que se juntan, y ocupación del servicio
- ✔ Grupos y eventos: menú cerrado con sus alérgenos, señal y número de personas; si son más de 40 por encargo, pide la comida testigo (HO16)

**Listón de producto de Hostelería**

- ✔ Pantalla «Hoy» del encargado: APPCC pendiente y fuera de rango, quién entra y quién falta, reservas del día, pedidos que llegan, platos con margen bajo
- ◐ El registro de temperaturas de la mañana se hace en menos de 2 minutos en la tablet de cocina, con guantes (propuesta: objetivos de 48 px, más que los 40 de ESTILO.md), medido en la prueba de extremo a extremo
- ◐ Demo rica e inventada: un restaurante con 40 platos y un mes de cocina, compras, ventas, turnos y reservas; falta el segundo local del mismo dueño
- ✔ Recorrido de un día entero como dueño, encargado, cocina y sala, con capturas en 1440 y 820
- ✘ Revisión «¿parece un producto de 10.000 €?» con capturas en ordenador y tablet: quien paga 2.000 € siente que se lleva una ganga

## Servicios que no son programas

| Servicio | Qué es | Estado | Precio |
|---|---|---|---|
| Consultoría por fases | Diagnosticar (3 semanas), Diseñar (2), Construir con piloto (4 a 8, pago 50/50 según métrica firmada) y Operar (cuota mensual) | Definida en docs/00; ningún cliente | Por decidir (hoja `precio-y-caja.xlsx` vacía a propósito) |
| Servicios a medida (10) | Automatizaciones entre herramientas, lectura de documentos, asistente interno, asistente de atención, paneles, calculadoras, webs pequeñas, documentos, formación en IA (art. 4 del Reglamento de IA) y puesta en marcha de la IA de empresa | Propuesta (D-053); nada construido | [POR CONFIRMAR] |
| Conexiones | Reservas desde la web del negocio, agenda en el móvil, WhatsApp automático | Sin decisión (D-044) | — |

## Herramientas internas (no se venden)

| Herramienta | Qué hace |
|---|---|
| Oficina de agentes | 34 puestos (28 en servicio, 1 en retoque, 5 fusionados) con ficha, examen y versiones; trabajan en tandas nocturnas programadas |
| Panel de control | Inicio, oficina, calendario, archivos, estadísticas y chat con IA sobre el estado del repositorio (`tools/panel_datos.py`) |
| Núcleo del sistema (`src/`) | CEO limitado, versiones de instrucciones con aprobación humana, adaptador de modelos |
| Proceso de referencia (seguros) | Apertura de siniestros con datos inventados: los 20 casos la recorren entera **con la IA y la aseguradora simuladas**; falta medirla con una IA de verdad y el Control B. D-011 la pide para el 12/02/2027 |
| Kit comercial | Primera conversación, hojas, objeciones y plantillas de diagnóstico y propuesta (`knowledge/comercial/`) |

