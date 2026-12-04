# Lista de terminado: Clínicas y centros

Un sector está **terminado** cuando cada línea de su lista está en ✔ con su prueba, se ve según [ESTILO.md](ESTILO.md) y ha pasado el recorrido de un día entero como recepcionista y como profesional. Hasta que los ocho estén en ✔ no se empieza Oficios (D-040).

Estados: ✘ no hecho · ◐ hecho por detrás pero sin pantalla o a medias · ✔ hecho, con pantalla y prueba. Estado inicial a 03/12/2026, tras la noche 1.

## Común a los ocho

| # | Qué tiene que hacer | Cómo se comprueba | Estado |
|---|---|---|---|
| N1 | Primer arranque en menos de 3 minutos: sector, datos del centro, equipo con PIN, horario y salas | Prueba de extremo a extremo y captura | ✔ (04/12, B2: una pantalla con cuatro pasos (centro, equipo, horario ya puesto de lunes a sábado con «copiar el lunes», salas del sector con su nombre); recorrido de punta a punta con Playwright (rellenar, crear, entrar y ver la agenda) en 1,3 s de máquina; `test_centros_gestion.py`; [arranque](../../docs/informes/capturas/2026-12-04/estetica-primer-arranque-1440.png), [tableta](../../docs/informes/capturas/2026-12-04/estetica-primer-arranque-820.png), [después](../../docs/informes/capturas/2026-12-04/estetica-tras-arranque-horario-1440.png)) |
| N2 | Entrar con PIN por persona; bloqueo tras fallos; cierre por inactividad | Pruebas de API | ◐ (falta inactividad) |
| N3 | Roles: dirección, recepción, profesional, con permisos por pantalla y API | Pruebas de permisos | ✘ |
| N4 | Agenda de día y de semana por profesional y por sala, sin dobles citas, buscar hueco, arrastrar y mover con botones | Pruebas y capturas | ✔ (04/12, B0: vista de día y de semana con filtro por profesional, «Buscar hueco» con varias horas libres, arrastrar y mover con botones o con las flechas del teclado, línea de la hora actual; `test_centros_agenda_semana.py`; [día](../../docs/informes/capturas/2026-12-04/peluqueria-agenda-dia-1440.png), [semana](../../docs/informes/capturas/2026-12-04/peluqueria-agenda-semana-1440.png), [hueco](../../docs/informes/capturas/2026-12-04/peluqueria-buscar-hueco-1440.png)) |
| N5 | Estados de la cita: pendiente, confirmada, llegó, hecha, no vino, anulada; color y filtro | Pruebas y captura | ✔ (04/12, B0: «confirmada» con migración 0007; cada estado con texto, icono y color, no solo color; filtro por estado con recuento; las anuladas solo con su filtro; [filtro](../../docs/informes/capturas/2026-12-04/peluqueria-agenda-filtro-confirmadas-1440.png), [detalle](../../docs/informes/capturas/2026-12-04/peluqueria-detalle-cita-1440.png)) |
| N6 | Lista de espera que propone a quién avisar cuando se libera un hueco | Prueba | ✘ |
| N7 | Recordatorio por correo la víspera y enlace de WhatsApp «con un toque» (el mensaje se abre listo en WhatsApp; nada se envía solo) | Prueba con correo simulado | ✔ (04/12, B3: el servidor prepara los avisos del día solo (cada media hora y al abrir «Hoy»); con «También por correo» el recordatorio sale por correo la víspera a quien tiene correo, **en modo de prueba**: el mensaje se compone entero (remitente del centro, asunto, fecha, texto) y se guarda en la «Bandeja de correo», sin salir del ordenador; a mano, botones «WhatsApp» (abre el mensaje listo) y «Correo». Migración 0010, `correo.py`, `test_centros_peluqueria.py`; [avisos de hoy](../../docs/informes/capturas/2026-12-04/peluqueria-avisos-de-hoy-1440.png), [bandeja](../../docs/informes/capturas/2026-12-04/peluqueria-bandeja-correo-1440.png), [correo](../../docs/informes/capturas/2026-12-04/peluqueria-correo-1440.png), [tableta](../../docs/informes/capturas/2026-12-04/peluqueria-recepcion-avisos-820.png). El envío de verdad necesita la cuenta de correo del centro: noche 6 y decisión) |
| N8 | Avisos automáticos con interruptor: cumpleaños, clientes que llevan tiempo sin venir, reseña en Google, facturas sin cobrar | Pruebas y pantalla de interruptores | ✔ (04/12, B2 y B3: cinco interruptores con días, texto propio con huecos y vista previa; **reseña con el enlace de la ficha de Google** (sin enlace no se enciende); **visitas sin cobrar** (vino y no pagó: el día después y cada 7 días, hasta 90 días; también en «Hoy» con «Cobrar»); se preparan solos y no se duplican; [interruptores](../../docs/informes/capturas/2026-12-04/peluqueria-gestion-avisos-1440.png), [tableta](../../docs/informes/capturas/2026-12-04/peluqueria-gestion-avisos-820.png), [Hoy](../../docs/informes/capturas/2026-12-04/peluqueria-hoy-avisos-1440.png)) |
| N9 | Fichas de cliente con búsqueda rápida, alergias y avisos visibles en la agenda, fotos y documentos, historial | Pruebas y captura | ✔ (04/12, B0: pestaña «Citas y cobros» como línea de tiempo por meses con próximas citas, ticket de cada cita y ventas sueltas; resumen, bonos con barra y documentos (facturas, consentimientos y presupuestos) que se abren desde la ficha; [ficha](../../docs/informes/capturas/2026-12-04/peluqueria-ficha-historial-1440.png), [tableta](../../docs/informes/capturas/2026-12-04/peluqueria-ficha-historial-820.png)) |
| N10 | Consentimientos firmados con el dedo en la tablet; PDF con firma, fecha y hora en la ficha | Prueba y PDF de ejemplo | ✔ (04/12, B4: documento A4 con centro, versión, cliente, fecha y hora, quién lo recogió, el texto exacto firmado, la firma y la comprobación de las huellas; «Imprimir o guardar como PDF»; se abre desde la ficha y desde «Citas y cobros»; retirar con motivo en ventana propia; `test_centros_estetica.py`; [firma en la tablet](../../docs/informes/capturas/2026-12-04/estetica-firma-tablet-820.png), [documento](../../docs/informes/capturas/2026-12-04/estetica-consentimiento-1440.png), [PDF de ejemplo](../../docs/informes/capturas/2026-12-04/estetica-consentimiento-ejemplo.pdf)) |
| N11 | Bonos de sesiones: vender, gastar, ver lo que queda | Pruebas y captura | ✔ (04/12, B1: vender desde la caja; gastar una sesión desde la caja con o sin cita («Gastar una sesión» en el ticket, sin pasar de las que quedan); lo que queda, con barra, en la caja y en la ficha; si el ticket se anula, la sesión vuelve; `test_centros_caja_completa.py`; [caja con bono](../../docs/informes/capturas/2026-12-04/peluqueria-caja-cobrar-1440.png)) |
| N12 | Caja: cobrar servicios y productos, varias formas de pago, ticket o factura, anular, cierre del día con descuadre | Pruebas y captura | ✔ (04/12, B1: «Ticket, Factura o Factura con datos» al cobrar, en la misma operación; anular con motivo, que dice antes qué pasa y devuelve stock, sesiones y cita y emite la rectificativa; tickets de cualquier día; cierre con la cuenta del efectivo en vivo y confirmación; cierre imprimible; [cobrar](../../docs/informes/capturas/2026-12-04/peluqueria-caja-cobrar-1440.png), [tableta](../../docs/informes/capturas/2026-12-04/peluqueria-caja-cobrar-820.png), [anular](../../docs/informes/capturas/2026-12-04/peluqueria-caja-anular-1440.png), [cierre](../../docs/informes/capturas/2026-12-04/peluqueria-caja-tickets-cierre-1440.png), [cerrada](../../docs/informes/capturas/2026-12-04/peluqueria-caja-dia-cerrado-1440.png)) |
| N13 | Facturación: series, simplificada y completa, rectificativa, exención por servicio, libro para la gestoría | Pruebas | ✔ (04/12, B1: pestaña «Facturas» con periodo, totales, factura imprimible, rectificar con motivo, libro CSV descargable, NIF del centro y series; datos fiscales en la ficha; [listado](../../docs/informes/capturas/2026-12-04/peluqueria-caja-facturas-1440.png), [factura](../../docs/informes/capturas/2026-12-04/peluqueria-caja-factura-1440.png), [exenta en dental](../../docs/informes/capturas/2026-12-04/dental-caja-factura-1440.png), [PDF de ejemplo](../../docs/informes/capturas/2026-12-04/peluqueria-factura-ejemplo.pdf). Sin VERI*FACTU: N14) |
| N14 | VERI*FACTU: huella encadenada, QR en el ticket y la factura, envío con el certificado del cliente | Pruebas contra los ejemplos de la AEAT | ✘ (faltan los PDF de la AEAT) |
| N15 | Gastos e impuestos del centro (gastos por categoría, IVA trimestral orientativo) | Pruebas | ✘ |
| N16 | Productos y stock con mínimo y aviso; ventas que descuentan | Pruebas y captura | ✔ (04/12, B2: alta de producto con precio, mínimo y stock inicial (queda como entrada), cambios y baja; entrada y recuento con motivo en ventana propia (antes, `prompt` del navegador); aviso «Pedir» en Gestión y en Hoy; las ventas descuentan desde C3; [productos](../../docs/informes/capturas/2026-12-04/peluqueria-gestion-productos-1440.png), [recepción](../../docs/informes/capturas/2026-12-04/peluqueria-gestion-recepcion-820.png)) |
| N17 | Comisiones del equipo por servicios y producto, en pantalla | Pruebas y captura | ✔ (04/12, B3: periodo (este mes, mes pasado, trimestre, año o fechas), totales del equipo, tabla por persona con base, porcentaje y comisión de servicios y de producto, y **liquidación por persona** línea a línea (fecha, ticket, cliente, venta, %, comisión) imprimible; dirección ve a todos, cada profesional solo lo suyo (403 en la API); [equipo](../../docs/informes/capturas/2026-12-04/peluqueria-comisiones-1440.png), [liquidación](../../docs/informes/capturas/2026-12-04/peluqueria-comisiones-detalle-1440.png), [profesional en tableta](../../docs/informes/capturas/2026-12-04/peluqueria-mis-comisiones-820.png)) |
| N18 | Gestión desde la pantalla: equipo, servicios y precios, horario y festivos, salas, plantillas | Pruebas y capturas | ✔ (04/12, B2: solo dirección (403 en la API para el resto). Equipo con rol, comisión, agenda, horario propio, PIN y baja (siempre queda alguien de dirección; no se da de baja con citas pendientes; la baja, el cambio de rol o de PIN cierran sus sesiones); servicios con duración, precio e IVA exento; salas; horario semanal y festivos o ausencias por rangos, que respetan la agenda, el buscador de huecos y mover; plantillas de consentimiento del centro con versión (lo firmado no cambia); textos de avisos con huecos y vista previa. Migración 0009; `test_centros_gestion.py` (17 pruebas); [equipo](../../docs/informes/capturas/2026-12-04/peluqueria-gestion-equipo-1440.png), [persona](../../docs/informes/capturas/2026-12-04/peluqueria-gestion-persona-1440.png), [servicios](../../docs/informes/capturas/2026-12-04/peluqueria-gestion-servicios-1440.png), [horario](../../docs/informes/capturas/2026-12-04/peluqueria-gestion-horario-1440.png), [puestos](../../docs/informes/capturas/2026-12-04/peluqueria-gestion-salas-820.png), [consentimientos](../../docs/informes/capturas/2026-12-04/peluqueria-gestion-consentimientos-1440.png), [avisos](../../docs/informes/capturas/2026-12-04/peluqueria-gestion-avisos-1440.png), [agenda con vacaciones](../../docs/informes/capturas/2026-12-04/peluqueria-agenda-vacaciones-1440.png)) |
| N19 | Informes: facturación por profesional y servicio, ocupación, clientes nuevos | Pruebas y captura | ✘ |
| N20 | Copias cada noche a una carpeta, 30 días, restaurar | Prueba de restauración | ✘ |
| N21 | Tablets y móviles por la wifi con QR para entrar | Prueba y captura en 820×1180 | ◐ (sin QR) |
| N22 | Importar clientes desde Excel o CSV; exportar todo | Pruebas | ✘ |
| N23 | Estilo de [ESTILO.md](ESTILO.md) en todas las pantallas, en ordenador y tablet | Capturas | ◐ (base hecha el 03/12; 04/12, B0: agenda, detalle de cita, buscar hueco y ficha revisados en 1440 y 820; dinero siempre «1.234,50 €» y fechas «03/12/2026» en todas las pantallas; contraste del texto tenue subido a 4,5:1. 04/12, B1: caja (cobrar, tickets y cierre, facturas) en 1440 y 820. 04/12, B2: gestión (ocho pestañas), primer arranque y agenda con horario propio y ausencias en 1440 y 820; los horarios van en desplegables de 24 horas para que no salgan con a. m./p. m. en navegadores en inglés. 04/12, B3: avisos, bandeja de correo, comisiones y fórmulas en 1440 y 820; en tableta los módulos de la ficha van a una columna. 04/12, B4: estética (agenda por cabina, detalle de cita, ficha con fotos, notas y consentimientos, firma y documento) en 1440 y 820; arreglados «null» escrito bajo «Entregar» en la caja y los enlaces «WhatsApp» pintados como acción principal. Falta la revisión completa, B6) |

## Listón de producto (los ocho, además de su lista)
| # | Qué tiene que hacer | Estado |
|---|---|---|
| P1 | Pantalla «Hoy» al entrar: citas del día, llegadas, pendiente de cobrar, avisos y caja | ✔ (03/12, de día; `test_centros_hoy.py`) |
| P2 | Búsqueda global de clientes desde cualquier pantalla y atajos de teclado en recepción | ✔ (03/12, de día; comprobado con Playwright) |
| P3 | Confirmaciones, estados de carga, vacío y error cuidados; confirmar o deshacer antes de borrar o anular | ◐ (04/12, B1: en la caja, confirmación propia antes de anular un ticket y de cerrar la caja, estados vacíos con acción y avisos «Cobrado…», «Ticket anulado. Devuelve…»; B4: retirar un consentimiento pide el motivo en una ventana propia (antes, `prompt`); notas con estado vacío y «Corregir» sin borrar; falta revisar el resto de pantallas, B6) |
| P4 | Datos de demostración ricos e inventados (semanas de citas, historial, bonos, tickets, facturas) | ✔ (04/12, B1: la demo completa trae NIF del centro, unas 100 facturas con completas y una rectificativa, dos tickets anulados y sesiones de bono gastadas) |
| P5 | Revisión «¿parece un producto de 10.000 €?» con capturas en ordenador y tablet: quien paga 2.000 € siente que se lleva una ganga | ✘ |

## Peluquería (peluquerías y barberías)
| # | Qué tiene que hacer | Estado |
|---|---|---|
| PE1 | Agenda con recordatorios, felicitaciones y reseñas en Google automáticas (N7, N8) | ✔ (04/12, B3: ver N7 y N8) |
| PE2 | Ficha técnica con la fórmula de color de cada visita, comparable con las anteriores | ✔ (04/12, B3: historial como línea de tiempo (la última arriba) con quién la aplicó; «Comparar» dos o tres visitas lado a lado con lo que cambia resaltado; «Repetir» copia la fórmula al formulario para ajustarla; [ficha](../../docs/informes/capturas/2026-12-04/peluqueria-ficha-formulas-1440.png), [tres visitas](../../docs/informes/capturas/2026-12-04/peluqueria-ficha-formulas-comparar-tres-1440.png), [tableta](../../docs/informes/capturas/2026-12-04/peluqueria-ficha-formulas-820.png), [repetir](../../docs/informes/capturas/2026-12-04/peluqueria-ficha-formula-repetir-820.png)) |
| PE3 | Caja rápida táctil con servicios, productos y bonos a un toque | ✔ (03/12, de día) |
| PE4 | Stock de producto con aviso de mínimo | ✔ (04/12, B2: mínimo por producto en Gestión, aviso «Pedir» en Gestión y en Hoy; ver N16) |
| PE5 | Comisiones del equipo en pantalla | ✔ (04/12, B3: ver N17) |
| PE6 | Facturación con VERI*FACTU e impuestos (N13 a N15) | ◐ |

## Estética (estética, uñas y medicina estética)
| # | Qué tiene que hacer | Estado |
|---|---|---|
| ES1 | Agenda por profesional y por cabina, con recordatorios y reseñas | ✔ (04/12, B4: vista de día con «Equipo» o «Cabinas» y columna «Sin cabina» (`/api/agenda?por=sala`), sin dobles citas por persona ni por cabina; recordatorios y reseñas de B3; [cabinas](../../docs/informes/capturas/2026-12-04/estetica-agenda-cabinas-1440.png), [tableta](../../docs/informes/capturas/2026-12-04/estetica-agenda-cabinas-820.png), [equipo](../../docs/informes/capturas/2026-12-04/estetica-agenda-equipo-1440.png)) |
| ES2 | Ficha con datos de salud (contraindicaciones), notas de cada sesión y fotos antes y después comparables lado a lado | ✔ (04/12, B4: contraindicaciones y alergias en rojo en cada cita y en la cabecera de la ficha; notas de cada sesión con zona y ajustes, ligadas a la cita, solo para profesionales y dirección, sin cambios ni borrado («Corregir» escribe otra); fotos lado a lado por zona con los días entre ellas; [ficha](../../docs/informes/capturas/2026-12-04/estetica-ficha-fotos-1440.png), [tableta](../../docs/informes/capturas/2026-12-04/estetica-ficha-fotos-820.png), [notas](../../docs/informes/capturas/2026-12-04/estetica-ficha-notas-1440.png), [nota desde la cita](../../docs/informes/capturas/2026-12-04/estetica-nota-sesion-1440.png)) |
| ES3 | Bonos de sesiones | ✔ (04/12, B4: bono de fotodepilación vendido y gastado desde la caja con lo que queda, en caja y ficha (N11); la demo trae bonos de seis sesiones; [caja](../../docs/informes/capturas/2026-12-04/estetica-caja-bono-producto-1440.png)) |
| ES4 | Venta de productos con stock y comisiones del equipo | ✔ (04/12, B4: cuatro productos con mínimo; la venta descuenta stock y da comisión de producto a quien vende (prueba); [caja](../../docs/informes/capturas/2026-12-04/estetica-caja-bono-producto-1440.png), [comisiones](../../docs/informes/capturas/2026-12-04/estetica-comisiones-1440.png)) |
| ES5 | Consentimientos firmados en la tablet (láser, peeling, micropigmentación) | ✔ (04/12, B4: fotodepilación (láser), peeling y micropigmentación, cada uno pedido por su tratamiento; si falta, «Falta firmar» en la agenda, la cita, «Hoy» y la ficha con «Firmar ahora»; documento imprimible (N10); qué pide cada servicio, en Gestión; plantillas en borrador para el abogado; [aviso en la cita](../../docs/informes/capturas/2026-12-04/estetica-detalle-cita-falta-firma-1440.png), [Hoy](../../docs/informes/capturas/2026-12-04/estetica-hoy-1440.png), [servicio](../../docs/informes/capturas/2026-12-04/estetica-gestion-servicio-consentimiento-1440.png)) |
| ES6 | Facturación con VERI*FACTU e impuestos | ◐ |

## Dental
| # | Qué tiene que hacer | Estado |
|---|---|---|
| DE1 | Agenda por doctor y por gabinete, sin dobles citas, recordatorios por correo y WhatsApp | ◐ |
| DE2 | Historia clínica y odontograma visual por pieza y cara, con historial | ◐ |
| DE3 | Plan de tratamiento que pasa a presupuesto con un clic; lo hecho y lo pendiente en la ficha | ◐ |
| DE4 | Presupuesto en PDF para el paciente y firma de aceptación | ✘ |
| DE5 | Consentimientos firmados en la tablet y fotos clínicas | ◐ |
| DE6 | Caja, facturación exenta de IVA y VERI*FACTU, gastos, impuestos y correo | ◐ |
| DE7 | Avisos de alergias y anticoagulantes en la cita | ✔ |

## Fisio (fisioterapia y osteopatía)
| # | Qué tiene que hacer | Estado |
|---|---|---|
| FI1 | Agenda por fisioterapeuta y por box con recordatorios | ✘ (perfil por hacer) |
| FI2 | Historia clínica con escala de dolor y su evolución en gráfica | ✘ |
| FI3 | Planes de ejercicios para enviar por WhatsApp o en PDF | ✘ |
| FI4 | Bonos de sesiones | ◐ (común) |
| FI5 | Consentimientos, también de punción seca, en la tablet | ✘ |
| FI6 | Facturación exenta con VERI*FACTU | ◐ |

## Psicología
| # | Qué tiene que hacer | Estado |
|---|---|---|
| PS1 | Notas de sesión confidenciales: solo las ve quien las escribe, ni la dirección | ✘ |
| PS2 | Sesiones online por videollamada con un clic (enlace configurable) | ✘ |
| PS3 | Tareas para el paciente por WhatsApp o en PDF, y bonos | ✘ |
| PS4 | Consentimientos de menores (dos progenitores) y de terapia online | ✘ |
| PS5 | Facturación exenta con VERI*FACTU | ◐ |

## Nutrición (dietistas-nutricionistas)
| # | Qué tiene que hacer | Estado |
|---|---|---|
| NU1 | Mediciones (peso, grasa, músculo, perímetros) con gráfica e IMC | ✘ |
| NU2 | Planes de dieta y menús por WhatsApp o en PDF | ✘ |
| NU3 | Consultas online por videollamada y bonos de revisiones | ✘ |
| NU4 | Agenda con recordatorios y facturación exenta con VERI*FACTU | ◐ |

## Veterinaria
| # | Qué tiene que hacer | Estado |
|---|---|---|
| VE1 | Clientes con sus animales: especie, raza, chip, peso e historia | ✘ |
| VE2 | Cartilla de vacunas con aviso por WhatsApp cuando toca | ✘ |
| VE3 | Agenda por veterinario y quirófano; autorizaciones de cirugía en la tablet | ✘ |
| VE4 | Caja con pienso y antiparasitarios, stock y VERI*FACTU (con IVA) | ◐ |

## Fit (gimnasios y estudios de pilates y yoga)
| # | Qué tiene que hacer | Estado |
|---|---|---|
| FT1 | Horario de clases con plazas, reservas, lista de espera y asistencia | ✘ |
| FT2 | Reserva online de clases para los socios | ✘ |
| FT3 | Cuotas mensuales con factura y remesa SEPA (fichero para el banco) | ✘ |
| FT4 | Recibos devueltos, tarifas y entrenamientos personales | ✘ |
| FT5 | VERI*FACTU | ✘ |
