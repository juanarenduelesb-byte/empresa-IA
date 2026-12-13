# Plan de noches: los 17 programas del catálogo, familia a familia

Plan para construir todos los programas de `servicios/` en tandas nocturnas. **Rehecho el 03/12 a las 17:20 por decisión de Juan: profundidad antes que amplitud.** Una familia no se da por cerrada hasta que cada programa cumple todo lo que promete, con nuestra estética y funcionando de verdad. Solo entonces se pasa a la siguiente: Clínicas y centros → Oficios → Empresas y autónomos → Complementos con IA. Juan lo lanza cada día con una frase: **«lanza la noche»**. Basado en D-040 y D-041 (propuestas). Creado el 03/12/2026.

## Cómo se lanza una noche

Cuando Juan dice «lanza la noche», Claude:
1. Mira en la tabla «Estado» cuál es la primera noche sin lanzar. Si la anterior dejó tareas a medias, las pone delante.
2. Copia sus tareas en la «Lista de esta noche» de `docs/21-trabajo-nocturno.md`, con las reglas comunes de abajo.
3. Programa las tandas a partir de la siguiente hora libre: 22:17, 23:47, 01:17, 02:47, 04:17, 05:37 y 06:47, y el informe a las 07:31 con aviso al móvil. Si es tarde, solo las horas que quedan, y las tareas que no quepan pasan a la noche siguiente.
4. Marca la noche como lanzada en «Estado» y lo sube.

**Las tandas se aprueban solas** (modo automático): nadie tiene que aceptar nada de noche. Lo que necesita a una persona (pagar, firmar, un abogado o un asesor, leer una web que pide permiso) no se hace: se apunta en «Pendiente de tu aprobación» y la tanda sigue con lo demás.

## Reglas comunes a todas las noches
- **Puerta para pasar a Oficios (Juan, 04/12 09:13; sustituida por D-050 el 09/12, se deja como historia):** no se empieza Oficios hasta que los **ocho** programas de Clínicas y centros (peluquería, estética, dental, fisio, nutrición, psicología, veterinaria y fit) tengan **todas** sus líneas de TERMINADO.md en ✔, cada uno con su demo completa, su guía y su recorrido de auditoría con capturas, y Juan los haya probado y dado el visto bueno. Lo único que puede quedar abierto es lo que depende de los socios (VERI*FACTU sin los PDF de la AEAT, declaración responsable, revisión legal). Si una noche no llega, la siguiente sigue con lo mismo; no se salta.
- **Regla de profundidad:** cada familia tiene su lista de terminado (la de centros es [clinicas-y-centros/TERMINADO.md](clinicas-y-centros/TERMINADO.md)). Una tarea solo se marca hecha si sus líneas pasan a ✔ con prueba y captura. No se abre la familia siguiente mientras quede algo en ✘ o ◐ en la actual, salvo lo que dependa de vosotros (VERI*FACTU sin los PDF, firma, sociedad).
- **Estética:** todas las pantallas cumplen [clinicas-y-centros/ESTILO.md](clinicas-y-centros/ESTILO.md). Cada tarea con pantalla deja capturas (Playwright y Chrome, 1440×900 y 820×1180) en `docs/informes/capturas/<fecha>/` y el informe las enlaza.
- **Documentos para el cliente** (consentimientos, presupuestos, planes, facturas): página imprimible bien maquetada con «Imprimir o guardar como PDF» del navegador. Sin librerías de PDF salvo decisión.
- Solo datos inventados. Nada se envía de verdad (correo, WhatsApp, SMS, AEAT, Interior, bancos).
- Código en `servicios/<familia>/programa/` y pruebas en `tests/<familia>/`. Cada tarea termina con pruebas y `bash tools/comprobar.sh` en verde.
- Stack de D-041 (Python, FastAPI, Pydantic, `sqlite3`). Cualquier librería nueva va antes como propuesta a `DECISIONS.md` con su motivo.
- No se copian textos, nombres ni diseño del competidor. Formatos oficiales (VERI*FACTU, SEPA, SES.Hospedajes, modelos de Hacienda) solo leídos de la fuente oficial; si no se puede leer, no se inventan.
- Cada programa termina con su guía de uso propia (`servicios/<familia>/<programa>/GUIA.md`) y su ficha actualizada (estado y qué falta para venderlo).
- La última tanda de trabajo de cada noche, si le sobra tiempo, hace un **repaso crítico** de lo de la noche.

## Estado

| Fase | Noche | Contenido | Estado |
|---|---|---|---|
| A · Clínicas y centros | 1 | Primera base: datos, agenda, caja, peluquería, estética, dental y facturación | Hecha (verde: base sin pulir) |
| A | 2 | Pantallas profesionales y Peluquería, Estética y Dental terminados | Hecha (7 de 7; los tres sectores en ✔ salvo VERI*FACTU e impuestos; queda P5 y N23 por revisión humana; [informe](../docs/informes/2026-12-04.md)) |
| A | 3 | Cierre de lo común (copias, importar, lista de espera, QR, informes, gastos, correo) y Fisio | Hecha (7 de 7; lo común en ✔ salvo VERI*FACTU; Fisio en ✔ salvo VERI*FACTU; 4 de 8 sectores completos; queda P5 por revisión humana; [informe](../docs/informes/2026-12-05.md)) |
| A | 4 | Psicología y Nutrición terminados, y cifrado (D-042) | Hecha (7 de 7, D0 a D6, recuperada el 06/12 tras una noche sin créditos; cifrado de D-042 hecho salvo la base, que va con el instalador; Psicología y Nutrición en ✔ salvo VERI*FACTU; [informe](../docs/informes/2026-12-07.md)) |
| A | 5 | Veterinaria terminada | Hecha (3 de 3, V1 a V3; Veterinaria en ✔ salvo VERI*FACTU; 7 de 8 sectores completos; queda P5 por revisión humana; [informe](../docs/informes/2026-12-07.md)) |
| A | 6 | Fit terminado (clases, reservas online, cuotas y remesas SEPA) | Hecha a medias (3 de 3, F1 a F3; FT1, FT2 y FT4 en ✔; **FT3 ◐**: remesa pain.008 sin validar contra el XSD oficial, que no se pudo leer; FT5 ✘ VERI*FACTU; sin recorrido de auditoría de Fit; siguen 7 de 8 sectores completos salvo VERI*FACTU; [informe](../docs/informes/2026-12-08.md)) |
| A | 7 | Cierre: Fit auditado, SEPA y VERI*FACTU listos para enchufar (G1 a G4) | Hecha (G1 a G4; FT3 y VERI*FACTU listos para enchufar a la espera de documentos; [cierre](clinicas-y-centros/CIERRE.md)). **Fase A cerrada el 10/12/2026 (D-050):** 60 de 71 líneas en ✔, 11 en ◐ que dependen de fuera, ninguna en ✘ |
| A | — | Cuando lleguen el XSD de SEPA y los PDF de la AEAT: subirlos y ejecutar el comando de su README | Pendiente de Juan |
| B · Oficios | 8 | Taller I: base del taller (vehículos, recepción, presupuesto y orden) | Hecha a medias (lanzada el 11/12; 4 de 5: T1 a T4 hechas, **T5 sin empezar**: TA1 y TA8 en ✘; TA6 y TA11 en ✔, TA2, TA7 y TA10 en ◐; el kit V1 también; [informe](../docs/informes/2026-12-12.md)) |
| B | 9 | Taller II: tablero, mecánico, recambios, averías ocultas y garantía | Planificada |
| B | 10 | Taller III: siniestros, factura desglosada, avisos, informes y demo | Planificada |
| B | 11 | Auditoría del Taller hasta el ✔ | Planificada |
| B | 12 en adelante | Reformas, Alojamientos y Concesionario, en ese orden (D-051, aprobada; [lista](oficios/TERMINADO.md)) | A grandes rasgos; se detallan al cerrar el Taller |
| C · Empresas y autónomos | — | Gestión, Facturas y Presupuestos ([lista](empresas-y-autonomos/TERMINADO.md)) | Cuando B esté en ✔ |
| D · Complementos con IA | — | Recepcionista y Lectura IA ([lista](complementos-ia/TERMINADO.md)) | Cuando C esté en ✔ |
| E · Conexiones | — | Reservas desde la web del negocio, ver la agenda desde casa o el móvil, WhatsApp automático y teléfono | Para decidir (D-044) |

## Noche 2 · Pantallas profesionales y tres sectores terminados
Detalle en `docs/21-trabajo-nocturno.md` (tareas B0 a B6). Objetivo: Peluquería, Estética y Dental con sus líneas de TERMINADO.md en ✔, salvo VERI*FACTU.

## Noche 3 · Fisio y Nutrición
- Perfil de fisio con «box» y de nutrición; historia clínica común de salud (antecedentes, alergias, medicación, evolución por sesión).
- FI1 a FI6: escala de dolor de 0 a 10 con gráfica, biblioteca de ejercicios propia y plan en página imprimible y enlace de WhatsApp, consentimiento de punción seca.
- NU1 a NU4: mediciones con gráfica e IMC, planes de dieta y menús imprimibles, enlace de videollamada configurable, bonos de revisión.
- N3 roles con permisos por pantalla y API; N2 cierre por inactividad.
- Auditoría de la noche contra TERMINADO.md con capturas.

## Noche 4 · Psicología y Nutrición (corregida el 05/12)
Esta sección decía «Psicología y Veterinaria» y la tabla «Nutrición y Psicología»; manda la tabla. Detalle en `docs/21-trabajo-nocturno.md` (tareas D0 a D6): cifrado de D-042, PS1 a PS4, NU1 a NU3, ideas del informe del 05/12 y auditoría. Veterinaria pasa a la noche 5 (VE1 a VE4: cliente con animales, cartilla de vacunas con aviso, quirófano, autorización de cirugía, venta de pienso con IVA).

## Noche 6 · Fit (antes numerada 5; manda la tabla)
- FT1 a FT5: clases con plazas, reservas, lista de espera y asistencia; página de reserva para socios en la red del centro; tarifas y cuotas que generan factura; remesa SEPA (pain.008) validada contra el esquema oficial; recibos devueltos; entrenamientos personales.
- Auditoría con capturas.

## Noche 7 · Lo común que falta (antes numerada 6)
- N14 VERI*FACTU con los PDF de la AEAT (si están); N15 gastos e IVA orientativo; N19 informes; N21 QR para tablets; N7 correo de recordatorio (servidor de correo del cliente, configurable, probado con uno simulado).
- Propuesta de instalador (D-043) y flujo que genera los instaladores sin firmar.

## Noche 8 y siguientes · Auditoría hasta el ✔
- Recorrido completo de los ocho sectores como recepcionista y como profesional, con capturas. Cada ✘ o ◐ que quede se arregla esa misma noche o pasa a la siguiente. Se repite hasta que TERMINADO.md esté entero en ✔ (salvo lo que dependa de vosotros).

## Fase B · Oficios (planificada el 10/12/2026, G5)

Orden de D-051 (aprobada por Juan el 11/12; el Taller es un perfil del programa de centros): Taller → Reformas → Alojamientos → Concesionario. Lista de cada programa en [oficios/TERMINADO.md](oficios/TERMINADO.md); qué se reutiliza de centros, en [oficios/taller/README.md](oficios/taller/README.md). **Ninguna noche de Oficios se lanza hasta que Juan lo diga.**

Antes de la noche 8 (lo deciden los socios, no una tanda):
- ~~Aprobar D-051~~: aprobada por Juan el 11/12.
- ~~Taller como perfil o programa aparte~~: **perfil**, decidido por Juan el 11/12. La propuesta era perfil (reutiliza casi todo el núcleo; ver la tabla del README del Taller). Si es aparte, la noche 8 crece una tanda.
- **Cómo se factura un siniestro** (a la aseguradora, al cliente o a los dos): lo dice el asesor fiscal. Sin respuesta, TA3 se construye con las dos formas apagadas y queda en ◐.

Reglas de estas noches, además de las comunes: cada línea del RD 1457/1986 se construye citando su artículo en el código y en la prueba; lo que no se ha leído (normativa autonómica, ITV, plataformas de peritación, datos por matrícula) no se inventa. El taller de la demo es inventado («Talleres Ejemplo»), con matrículas que no existen.

### Noche 8 · Taller I: base (unas 5 tandas) · lanzada el 11/12 · hecha a medias el 12/12 (T5 sin empezar)
- Perfil `taller` (datos, roles con nombres del taller, servicios de ejemplo con horas de mano de obra) y migración de vehículos y órdenes.
- **TA10** ficha del vehículo y búsqueda por matrícula; importar vehículos.
- **TA2 y TA11** recepción en la tablet: inspección con plantilla, fotos, kilómetros y combustible, firma.
- **TA6 y TA7** presupuesto con el contenido del art. 14.2, validez de 12 días hábiles, firma o renuncia, y resguardo de depósito (reutiliza `planes.py` y `consentimientos.py`).
- **TA8** aceptación por partes y **TA1** primera versión de la orden con sus estados.
- Pruebas de cada artículo citado y capturas en 1440 y 820.

### Noche 9 · Taller II: el trabajo dentro del taller (unas 5 tandas) · lanzada el 13/12 con T5
- **TA1** tablero de estados completo (esperando aceptación, en el taller, esperando piezas, listo, entregado) con fotos.
- **TA15** tablero del mecánico: empezar y parar trabajos, horas previstas y reales.
- **TA14** recambios: proveedor, pedido desde la orden, «esperando piezas», entrada con factura y precio.
- **TA9** averías ocultas con la cuenta atrás de 48 horas y la conformidad apuntada.
- **TA13** garantía de cada reparación y aviso cuando el coche vuelve dentro de ella.
- **TA16** días de estancia propuestos, nunca cobrados solos.

### Noche 10 · Taller III: cobrar y avisar (unas 5 tandas)
- **TA12** factura desglosada (piezas, horas, otros cargos), piezas sustituidas entregadas o no, piezas usadas con conformidad.
- **TA3** siniestros: datos de la aseguradora y del perito, valoración a mano, factura a la aseguradora y franquicia al cliente, según lo que diga el asesor (si no ha contestado, ◐).
- **TA4** avisos: ITV y revisión por vehículo, coche listo al cambiar de estado, facturas sin cobrar (reutiliza `avisos.py`).
- **TA5** VERI*FACTU: se enchufa igual que en centros; sigue ◐ por lo mismo (CIERRE.md).
- **TP1** pantalla «Hoy» del taller, **TP3** demo rica y guía `oficios/taller/GUIA.md`.

### Noche 11 · Auditoría del Taller
- **TP2** recepción en menos de 5 minutos, medida; **TP4** recorrido de un día como recepción, jefe de taller y mecánico, con capturas.
- Cada ✘ o ◐ que quede se arregla o pasa a otra noche, como en la fase A. **TP5** (revisión por una persona, mejor un dueño de taller) queda para los socios.

### Después del Taller (a grandes rasgos; se detallan cuando el Taller esté en ✔)
- **Reformas (unas 3 noches más auditoría).** Presupuesto por capítulos y partidas con precios propios, certificaciones a origen que generan factura, partes con fotos y firma, coste real frente a presupuesto. Reutiliza del Taller el presupuesto con aceptación, las fotos con firma y los pedidos a proveedor. RE1 (presupuesto con IA) y RE6 (lectura de facturas con IA) dependen de la fase D o de una decisión sobre usar IA en el programa; el IVA reducido en vivienda se construye solo con el texto de la Ley del IVA leído en el BOE y lo confirma el asesor.
- **Alojamientos (unas 3 noches más auditoría).** Depende de fuera: el formato de SES.Hospedajes solo de la documentación oficial de Interior (si no se puede leer, se deja preparado y marcado, como SEPA y VERI*FACTU), y Airbnb, Booking y Vrbo solo por los calendarios que ellos exportan, si su documentación lo permite. Datos sensibles altos (documentos de identidad de los huéspedes): cifrado de D-042 desde el primer día.
- **Concesionario (unas 3 noches más auditoría).** Mesa de compra con margen neto, stock y gastos por coche, factura en REBU (régimen de bienes usados) leído en la Ley del IVA y confirmado por el asesor. CO2 (lotes desde los correos de subastas) y CO3 (Telegram o WhatsApp) dependen de leer cada formato y de la fase E; CO6 (aprender de las ventas) es lo último.

## Fases C y D
Se planifican con el mismo método (lista de terminado por familia a partir de lo que promete el competidor, estilo común, auditoría) cuando la fase anterior esté cerrada. El detalle anterior de esas familias sigue en el historial de Git de este archivo.

## Conexiones con el exterior (fase E, para decidir)
El programa vive en el ordenador del centro. Lo que tiene que llegar desde fuera necesita un **puente en internet**:
- **Reservas desde la web del negocio:** un botón o formulario en su web manda la reserva al puente; el programa la recoge y la mete en la agenda sin dobles citas.
- **Ver la agenda desde casa o el móvil:** el puente guarda una copia de la agenda de cada profesional, o el ordenador del centro se abre a internet con un túnel seguro (por ejemplo, Cloudflare Tunnel; el ordenador tiene que estar encendido).
- **WhatsApp automático:** hoy es «con un toque» (se abre el mensaje listo y lo envía la persona). Para enviarlo solo hace falta la API oficial de WhatsApp Business, a través de Meta o de un proveedor, que cobra por conversación.
- **Teléfono con IA:** es el complemento Recepcionista (fase D).
Se decide en D-044 (pendiente de escribir): qué puente, quién lo paga (incluido o con una cuota pequeña) y dónde quedan los datos.

## Lo que ninguna noche puede hacer (lo hacéis vosotros)
- Declaración responsable de VERI*FACTU como productor, con asesor fiscal, y los PDF de la AEAT para implementarlo.
- Certificado de firma de código para Windows y cuenta de desarrollador de Apple (de pago).
- Constituir la sociedad que vende y factura.
- Revisión legal de la licencia, la privacidad y los consentimientos.
- Precios (Álvaro), pasarela de pago y dominio.
- Un centro piloto real que lo use antes de vender.
