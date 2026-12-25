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
| B · Oficios | 8 | Taller I: base del taller (vehículos, recepción, presupuesto y orden) | Hecha a medias (lanzada el 11/12; 4 de 5: T1 a T4 hechas, **T5 sin empezar**: TA1 y TA8 en ✘; TA6 y TA11 en ✔, TA2, TA7 y TA10 en ◐; el kit V1 también; [informe](../docs/informes/2026-12-12.md)). T5 se hizo en la noche 9 |
| B | 9 | Taller II: tablero, mecánico, recambios, averías ocultas y garantía | Hecha a medias (lanzada el 13/12 con T5; 5 de 5, T5 a T9, y V2 a V4 y H1 a H3; TA1, TA7, TA8 y TA15 en ✔; **TA9, TA13, TA14 y TA16 ◐** hasta leer en el BOE los arts. 9, 15 y 16 del RD 1457/1986; TA1 a TA16: 6 ✔, 6 ◐, 4 ✘; [informe](../docs/informes/2026-12-13.md)) |
| B | 10 | Taller III: siniestros, factura desglosada, avisos, informes y demo | Hecha (lanzada el 14/12; 5 de 5, T10 a T14, y L1 de Hostelería; TA9, TA12, TA13, TA14, TA16, TA4, TP1 y TP3 en ✔; **TA3 ◐** hasta que conteste el asesor y **TA5 ◐** como centros; [informe](../docs/informes/2026-12-14.md)) |
| B | 11 | Auditoría del Taller hasta el ✔ | Hecha a medias (lanzada el 14/12; 2 de 2, T15 y T16; 16 fallos, los altos arreglados salvo F4 a medias; TA1 a TA16: 12 ✔, 4 ◐ (TA2, TA3, TA5, TA10), 0 ✘; TP2 y TP4 ◐, TP5 ✘ para los socios; [informe](../docs/informes/2026-12-14.md)) |
| B | 12 | Reformas I: perfil, obras, banco de precios, presupuesto, certificaciones, partes y coste real (R1 a R5; [plan](#reformas-detallado-en-r0-el-14122026)) | Hecha (lanzada el 14/12; 6 de 6, R0 a R5, y un repaso; RE8, RE9, RE10 y RE12 ✔, RE11 y RE14 ◐ hasta el asesor; RE1 a RE7: 4 ✔, 0 ◐, 3 ✘ (IA y VERI*FACTU, de otras fases); [informe](../docs/informes/2026-12-15.md)) |
| B | 13 y 14 | Reformas II (IVA, subcontratas, BC3 si se lee, «Hoy» y demo) y auditoría de Reformas | Hechas (lanzadas juntas el 15/12; 6 de 6, R6 a R11; RE13 y RE7 ◐, RE15 ✘ sin la especificación FIEBDC-3; 14 fallos de auditoría, 9 arreglados del todo y 3 en parte; RE1 a RE15: 9 ✔, 3 ◐, 3 ✘; RP1 y RP4 ✔, RP2 y RP3 ◐, RP5 ✘; [informe](../docs/informes/2026-12-16.md)) |
| B | 12 en adelante | Alojamientos (lanzado el 14/12 con A0 a A4) y Concesionario, en ese orden (D-051, aprobada; [lista](oficios/TERMINADO.md)) | Alojamientos detallado en A0 (noches 12, 15 y 16). **Noche 12 de Alojamientos hecha a medias** (4 de 5: A0, A2, A3 y A4 en el módulo; **A1 a medias**, el perfil espera a Juan, sin pantalla ni demo; SES.Hospedajes sin leer; AL1 a AL6: 0 ✔, 5 ◐, 1 ✘; [informe](../docs/informes/2026-12-15.md)); **terminada el 16/12** con A1 (perfil aprobado por Juan) y A5 (pantallas): AL1 a AL16: 6 ✔, 6 ◐, 4 ✘ ([informe](../docs/informes/2026-12-16.md)). Concesionario a grandes rasgos |
| Hostelería | I a V (sin número) | Carta con alérgenos, APPCC, escandallo y compras, personal y sala, «Hoy» y auditoría ([plan](#fase-hostelería-planificada-el-13122026-h3-sin-lanzar); [lista](hosteleria/TERMINADO.md)) | D-054 aprobada; va la última de Oficios, después de Concesionario (Juan, 14/12); **I y II hechas el 24/12, más HO7**, a petición de Juan; Juan levantó la parada el 25/12 («todos servicios»): III a V, en la lista de docs/21; de la III, hechos los pedidos, la recepción, el recuento y las mermas (H1, 25/12); de la IV, los turnos y la jornada (H2) y las reservas y la sala (H3, 25/12); las ventas del TPV (H4) y la V, el remate (H5), el mismo día: quedan HP2 y HP3 a medias y HP5, que es de una persona |
| C · Empresas y autónomos | — | Gestión, Facturas y Presupuestos ([lista](empresas-y-autonomos/TERMINADO.md)) | Presupuestos hecho el 22/12 (sin activar); **Gestión lanzada el 23/12** (GT0 a GT4 en docs/21); Facturas, después |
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

### Noche 9 · Taller II: el trabajo dentro del taller (unas 5 tandas) · lanzada el 13/12 con T5 · hecha el 13/12 (5 de 5; TA9, TA13, TA14 y TA16 en ◐ a la espera del BOE)
- **TA1** tablero de estados completo (esperando aceptación, en el taller, esperando piezas, listo, entregado) con fotos.
- **TA15** tablero del mecánico: empezar y parar trabajos, horas previstas y reales.
- **TA14** recambios: proveedor, pedido desde la orden, «esperando piezas», entrada con factura y precio.
- **TA9** averías ocultas con la cuenta atrás de 48 horas y la conformidad apuntada.
- **TA13** garantía de cada reparación y aviso cuando el coche vuelve dentro de ella.
- **TA16** días de estancia propuestos, nunca cobrados solos.

### Noche 10 · Taller III: cobrar y avisar (unas 5 tandas) · lanzada el 14/12 · hecha el 14/12 (TA3 y TA5 en ◐)
- **TA12** factura desglosada (piezas, horas, otros cargos), piezas sustituidas entregadas o no, piezas usadas con conformidad.
- **TA3** siniestros: datos de la aseguradora y del perito, valoración a mano, factura a la aseguradora y franquicia al cliente, según lo que diga el asesor (si no ha contestado, ◐).
- **TA4** avisos: ITV y revisión por vehículo, coche listo al cambiar de estado, facturas sin cobrar (reutiliza `avisos.py`).
- **TA5** VERI*FACTU: se enchufa igual que en centros; sigue ◐ por lo mismo (CIERRE.md).
- **TP1** pantalla «Hoy» del taller, **TP3** demo rica y guía `oficios/taller/GUIA.md`.

### Noche 11 · Auditoría del Taller · lanzada el 14/12, detrás de la 10 · hecha a medias el 14/12 (TP2, TP4 ◐; TP5 para los socios)
- **TP2** recepción en menos de 5 minutos, medida; **TP4** recorrido de un día como recepción, jefe de taller y mecánico, con capturas.
- Cada ✘ o ◐ que quede se arregla o pasa a otra noche, como en la fase A. **TP5** (revisión por una persona, mejor un dueño de taller) queda para los socios.

### Después del Taller (a grandes rasgos; Reformas y Alojamientos lanzados el 14/12: se detallan esa noche en R0 y A0)
- **Reformas (unas 3 noches más auditoría).** Presupuesto por capítulos y partidas con precios propios, certificaciones a origen que generan factura, partes con fotos y firma, coste real frente a presupuesto. Reutiliza del Taller el presupuesto con aceptación, las fotos con firma y los pedidos a proveedor. RE1 (presupuesto con IA) y RE6 (lectura de facturas con IA) dependen de la fase D o de una decisión sobre usar IA en el programa; el IVA reducido en vivienda se construye solo con el texto de la Ley del IVA leído en el BOE y lo confirma el asesor.
- **Reformas, detallado:** ver [Reformas, detallado en R0](#reformas-detallado-en-r0-el-14122026).
- **Alojamientos, detallado:** ver [Alojamientos, detallado en A0](#alojamientos-detallado-en-a0-el-14122026).
- **Alojamientos (unas 3 noches más auditoría; lo de antes de A0).** Depende de fuera: el formato de SES.Hospedajes solo de la documentación oficial de Interior (si no se puede leer, se deja preparado y marcado, como SEPA y VERI*FACTU), y Airbnb, Booking y Vrbo solo por los calendarios que ellos exportan, si su documentación lo permite. Datos sensibles altos (documentos de identidad de los huéspedes): cifrado de D-042 desde el primer día.
- **Concesionario (unas 3 noches más auditoría; lanzado el 22/12, K0 a K7 de `docs/21`).** Mesa de compra con margen neto, stock y gastos por coche, factura en REBU (régimen de bienes usados) leído en la Ley del IVA y confirmado por el asesor. CO2 (lotes desde los correos de subastas) y CO3 (Telegram o WhatsApp) dependen de leer cada formato y de la fase E; CO6 (aprender de las ventas) es lo último.

### Reformas, detallado en R0 (el 14/12/2026)
Lista: RE1 a RE15 y RP1 a RP5 en [oficios/TERMINADO.md](oficios/TERMINADO.md#reformas-empresas-de-reformas-y-pequeñas-constructoras); norma leída en el BOE en [oficios/reformas/normativa.md](oficios/reformas/normativa.md); qué se reutiliza, en [oficios/reformas/README.md](oficios/reformas/README.md). Perfil del programa de centros, como el Taller. RE1 y RE6 (con IA) quedan para la fase D: aquí el presupuesto se hace a mano (RE9).

Reglas de estas noches, además de las comunes: cada requisito de la Ley 37/1992 (arts. 84, 90 y 91) y del RD 1619/2012 (arts. 4 y 6) se construye citando su artículo en el código y en la prueba; lo no leído (Reglamento del IVA, consultas de la DGT, FIEBDC-3, normativa de edificación) no se inventa. Empresa, obras, casas y personas inventadas («Reformas Ejemplo»). **La facturación de centros se amplía sin romper centros ni el Taller**: precio sin IVA y tipo por factura son opcionales del perfil, y las pruebas de centros y Taller siguen en verde.

#### Noche 12 · Reformas I · lanzada el 14/12 (R1 a R5 de `docs/21`) · hecha el 15/12 (RE11 y RE14 ◐)
- **R1** perfil `reformas` (dueño, jefe de obra, oficina), clientes y obras (**RE10**) y banco de precios (**RE8**) **con el descompuesto** (mano de obra, material, maquinaria, subcontrata) e importación CSV. Sin el descompuesto, R3 no puede comprobar el 40 % del 91.Uno.2.10.º c).
- **R2** presupuesto por capítulos, partidas y mediciones (**RE9**), aceptación con firma y versión imprimible.
- **R3** certificaciones a origen (**RE2**) con su factura: tipo según **RE11** (los cuatro requisitos del 10 %, incluido el medio de pago desde el 1/12/2026) y contenido de **RE12**. Si no da tiempo a RE11 entero, el tipo lo pone el dueño con aviso de lo que falta y se marca ◐.
- **R4** partes con horas, fotos y firma, y pedidos a proveedores (**RE3**).
- **R5** coste real frente a presupuesto (**RE4**), avisos de cobro preparados (**RE5**), demo `--sector reformas` y estado real.

#### Noche 13 · Reformas II: IVA, subcontratas y profundidad · lanzada el 15/12 (R6 a R9 de `docs/21`)
- Lo que la noche 12 deje en ◐ de RE2, RE11 y RE12.
- **RE13** inversión del sujeto pasivo (subcontratista en construcción o rehabilitación): factura sin cuota, NIF del destinatario y la mención.
- **RE14** subcontratas por obra, con su presupuesto y sus facturas en el coste real.
- **RE15** BC3 (FIEBDC-3) **solo si antes se ha leído el formato en su fuente**; si no, queda ✘ y dicho.
- **RE7** VERI*FACTU: se enchufa como en centros y sigue ◐ por lo mismo.
- **RP1** «Hoy» de reformas y **RP3** demo rica con su `GUIA.md`.

#### Noche 14 · Auditoría de Reformas · lanzada el 15/12 con la 13 (R10 y R11 de `docs/21`)
- **RP2** presupuesto de un baño medido y **RP4** recorrido de un día como dueño, jefe de obra y oficina, con capturas en 1440 y 820 y `AUDITORIA.md`, como el Taller (T15 y T16).
- **RP5** (un dueño de reformas lo mira) queda para los socios. Antes de la auditoría conviene la respuesta del asesor a la pregunta 19 de `docs/21`.

### Alojamientos, detallado en A0 (el 14/12/2026)
Lista: AL1 a AL16 y AP1 a AP5 en [oficios/TERMINADO.md](oficios/TERMINADO.md#alojamientos-apartamentos-turísticos-casas-rurales-hostales-y-pensiones); norma y formatos leídos en [oficios/alojamientos/normativa.md](oficios/alojamientos/normativa.md); qué se reutiliza, en [oficios/alojamientos/README.md](oficios/alojamientos/README.md). Perfil del programa de centros, como el Taller. Con lo leído caben en **dos noches y una auditoría** (no tres): sin formato de SES.Hospedajes no hay envío que construir, y la lectura con foto y las reseñas que salen solas son de otras fases.

Reglas de estas noches, además de las comunes: cada requisito del RD 933/2021 (arts. 4, 5, 6 y anexo I), de la Ley 37/1992 (arts. 20.Uno.23.º e') y 91.Uno.2.2.º) y de la RFC 5545 se construye citando su artículo o apartado en el código y en la prueba; **ningún código ni formato de SES.Hospedajes se inventa** (sin la documentación del servicio web, el parte es un resumen para copiar y queda ◐); el programa no se conecta solo a internet (el enlace .ics, preparado y apagado mientras D-044 no exista); los campos del documento de identidad, **cifrados** desde la primera migración; nunca se guarda un número de tarjeta completo. Alojamiento, unidades y viajeros inventados («Apartamentos Ejemplo»), con documentos que no existen. Ni centros, ni el Taller ni Reformas se rompen.

#### Noche 12 (línea alojamientos) · Alojamientos I · lanzada el 14/12 (A1 a A4 de `docs/21`) · hecha a medias el 15/12 (A1 espera a Juan; todo sin pantalla)
- **A1** perfil `alojamientos` (dueño, recepción, limpieza), alojamiento profesional o no con los incisos 1 y 2 del anexo I y unidades (**AL7**), y reservas a mano sin solapes con salida no inclusiva (**AL8**).
- **A2** ficha de cada viajero con el anexo I (**AL9**), firma de los mayores de 14 (**AL11**), los dos plazos de 24 horas (**AL10**) y el parte como resumen para copiar (**AL1 ◐**). Si no cabe todo, AL10 y AL11 pasan a la noche 15.
- **A3** importar .ics desde archivo con aviso de solape y sin duplicar, y exportar el calendario de cada unidad (**AL14**, **AL3** con lo que de verdad hace).
- **A4** limpiezas por salida en el móvil (**AL15**, **AL4**), reseña pedida preparada (**AL5**), demo `--sector alojamientos` y estado real.

#### Noche 15 · Alojamientos II: plazos, conservación y profundidad · lanzada el 18/12 (A6 a A9 de `docs/21`)
- Lo que la noche 12 deje en ◐ de AL9 a AL11 y AL14.
- **AL12** conservación de tres años con propuesta de borrado, y **AL13** datos del pago sin tarjeta completa, según lo que diga el abogado (pregunta 20 de `docs/21`).
- **AL6** factura de la estancia con VERI*FACTU enchufado como en centros (◐ por lo mismo) y **AL16** el 10 % de los alquileres de 30 noches o menos (RDL 29/2026), propuesto y confirmado por el dueño.
- **AL1** con el formato oficial **solo si alguien con acceso ha descargado la documentación del servicio web** (Pendiente de tu aprobación); si no, sigue ◐.
- **AP1** «Hoy» de alojamientos y **AP3** demo rica con su `GUIA.md`.

#### Noche 16 · Auditoría de Alojamientos · lanzada el 18/12 con la 15 (A10 y A11 de `docs/21`)
- **AP2** llegada de una familia de cuatro medida y **AP4** recorrido de un día como dueño, recepción y limpieza, con capturas en 1440 y 820 y `AUDITORIA.md`, como el Taller (T15 y T16).
- **AP5** (un dueño de apartamentos lo mira) queda para los socios. Antes conviene leer el RD 1312/2024 (Registro Único de Arrendamientos) y la norma turística de la comunidad del primer cliente.

### Concesionario, detallado en K0 (el 22/12/2026)
Lista en [oficios/TERMINADO.md](oficios/TERMINADO.md) (CO1 a CO13, CP1 a CP5) y norma en [oficios/concesionario/normativa.md](oficios/concesionario/normativa.md). Una noche (K1 a K7 de `docs/21`), no tres: es otro perfil y reutiliza facturas, series, clientes, archivos, importador y avisos. Lo que no se hace esta noche no se promete en la lista.

- **K1 · Stock:** compra con su documento y cómo tributó, gastos, documentos, días y el año para vender (CO4, CO7, CO9, CO10).
- **K2 · Mesa de compra:** la cuenta y la puja máxima (CO1). Pasar un lote ganado al stock.
- **K3 · Venta:** señal, factura en REBU o general, libro del REBU, entrega y garantía (CO5, CO8, CO11, CO12, CO13).
- **K4 · Lotes desde CSV**, reglas y previsto contra real (CO2, CO3 y CO6 en lo prometible).
- **K5 a K7:** «Hoy», demo, guía, auditoría y arreglos (CP1 a CP4).

## Fase Hostelería (planificada el 13/12/2026, H3; sin lanzar)

Plan para construir la lista de [hosteleria/TERMINADO.md](hosteleria/TERMINADO.md) (HO1 a HO23, HP1 a HP5) como otro perfil del programa de centros, al lado del TPV y sin sustituirlo ([README](hosteleria/README.md)). **Ninguna noche de hostelería se lanza hasta que Juan lo diga**, y antes tienen que estar decididos los puntos de abajo. Las noches no llevan número todavía: lo reciben cuando se apruebe D-054 y se sepa dónde van (propuesta: después de la noche 11, auditoría del Taller, y antes de Reformas; alternativa: al final de Oficios). Si va tras el Taller, Reformas, Alojamientos y Concesionario se corren cinco noches.

**Por qué este orden.** Primero lo que ningún programa leído hace y la ley obliga a tener por escrito (alérgenos y APPCC); después lo que ya hacen otros (escandallo y compras, como Gstock; turnos, como Factorial). Así, al acabar la noche Hostelería II hay algo que enseñar a un dueño que no tiene nadie más, y ahí hay una **parada obligatoria**: no se lanza la III sin haber enseñado lo hecho a dos o tres dueños o encargados y apuntado qué dicen (pregunta 18.d). Si no lo valoran, se para la fase y se ahorran tres noches.

### Lo que tenéis que decidir antes de la primera noche (no lo hace ninguna tanda)

| # | Qué | Quién | Si no se decide |
|---|---|---|---|
| 1 | Aprobar D-054 y su sitio en el orden (tras el Taller o al final de Oficios). Cambia un orden aprobado (D-051) y resta tiempo al proceso de referencia (D-011) | Los dos | No se lanza ninguna noche |
| 2 | Perfil del programa de centros (propuesta) o programa aparte. Si es aparte, la noche I crece una tanda | Juan | Se construye como perfil |
| 3 | La caja de centros: apagada siempre en este perfil o encendida para el bar sin TPV | Juan y Álvaro | Apagada; el programa no factura ventas del bar |
| 4 | **Varios locales del mismo dueño** («grupos pequeños»): una instalación por local o una con varios. No aparece en TERMINADO ni en la [arquitectura de centros](02-arquitectura-centros.md) que el núcleo lleve varios locales; si es una con varios, hace falta una tanda más de núcleo y una decisión en DECISIONS.md | Juan | Una instalación por local; la demo (HP3) enseña dos locales como dos instalaciones |
| 5 | **Registro de jornada como pieza común** (también para centros y Taller con empleados, ET art. 34.9) o solo en este perfil. Antes de construirlo, el asesor laboral dice cómo tiene que ser (quién corrige, qué se exporta, cómo se usa con el equipo; lo mismo que quedó abierto en T7) | Juan, con el asesor laboral | Solo en el perfil de hostelería, sin exportar a la Inspección hasta que conteste el asesor (HO19 queda en ◐) |
| 6 | Dos o tres dueños o encargados a los que enseñar las [maquetas](hosteleria/maquetas/index.html) **antes** de la noche I, con el kit de [primera conversación](../knowledge/comercial/primera-conversacion/). Sin eso, toda la lista es hipótesis | Álvaro | Se puede lanzar la I y la II, pero no la III (parada de arriba) |
| 7 | Que un técnico de seguridad alimentaria mire los límites del APPCC de ejemplo (HO12 a HO14) y diga si una plantilla así le sirve a un local | Juan | Los límites van con su artículo y como ejemplo; el programa nunca dice que «cumple» |
| 8 | Precio | Álvaro | [POR CONFIRMAR]; no frena la construcción |

### Lo que tiene que estar leído antes (lo puede hacer una tanda de día con permiso)
- ~~**Anexo II del Reglamento (UE) 1169/2011**, copiado literal en [hosteleria/normativa.md](hosteleria/normativa.md) del texto consolidado de EUR-Lex.~~ Hecho en L1 (13/12/2026): consolidado a 01/04/2025, el último que lista EUR-Lex. La noche I usa esa copia; el programa no lleva la lista de memoria.
- ~~**Art. 44 del 1169/2011** y el **anexo II del Reglamento 852/2004**~~: copiados literales en L1 (13/12/2026).
- Comprobar en el BOE si ha salido el real decreto del registro de jornada digital. En L1 (13/12/2026) no había salido: sumarios del 01/01 al 12/12/2026 revisados. Se vuelve a mirar antes de la noche IV; si ha salido, se lee y HO19 se ajusta.
- El IVA de la hostelería no se usa en ningún cálculo: el escandallo trabaja sin IVA o con el tipo que ponga el dueño (en H2 el 10 % era un ejemplo sin norma leída).

### Reglas de estas noches, además de las comunes
- Cada límite numérico (temperaturas, tiempos, horas entre jornadas) va en código con su artículo, como en el Taller, y su prueba lo cita. Lo autonómico y municipal (hojas de reclamaciones, licencias, aforo, horarios) no se construye.
- Nada sale solo: pedidos, confirmaciones de reserva y avisos se preparan y los envía una persona (WhatsApp o correo con un toque).
- La demo es inventada (un restaurante y un bar del mismo dueño ficticio), con platos, personas y proveedores que no existen. Las maquetas de H2 son la referencia visual; si una pantalla real se aparta, se dice por qué.
- Ningún TPV por su nombre en la pantalla de importar: no se ha leído el formato de ninguno. Se importa un CSV o Excel con columnas que el dueño asigna.

### Hostelería I · Base y carta con alérgenos (unas 5 tandas)
- Perfil `hosteleria`: datos del local, roles (dueño, encargado, cocina, sala) con nombres del sector, como el Taller en T1. Caja apagada salvo lo que diga el punto 3.
- **HO6** proveedores y productos con unidad de compra y de receta (solo la ficha y el historial de precios; el pedido va en la III).
- **HO1** ingredientes con sus alérgenos contra el anexo II copiado; un ingrediente nuevo sale «sin revisar», nunca «sin alérgenos».
- **HO2** recetas y subrecetas con cantidades: los alérgenos se heredan y se recalculan; «puede contener» con motivo y nota al quitar uno heredado. La receta queda lista para el coste (HO7 en la III).
- **HO3** carta con versiones, en pantalla y en papel imprimible, con quién y cuándo de cada cambio; **HO4** cartel y frases obligatorias; **HO5** consulta rápida para una mesa en la tablet de sala.
- Pruebas con su artículo (RD 126/2015, arts. 4, 6 y 10; Ley 1/2025, art. 8) y capturas en 1440 y 820.

### Hostelería II · APPCC del día (unas 5 tandas)
- **HO12** plan del local con puntos de control, límite, responsable y frecuencia (plantilla propia copiada en cada uso, como la inspección del Taller).
- **HO13** registro del día en la tablet de cocina, que no se cambia (se corrige con otra lectura y nota), con medida correctora fuera de límite; **HP2** medido: la ronda de la mañana en menos de 2 minutos con objetivos de 48 px.
- **HO14** enfriado y recalentado con cuenta atrás; **HO15** limpieza por zonas con firma; **HO16** comidas testigo solo cuando tocan.
- **HO17** carpeta para la inspección (temperaturas, limpieza, recepción y carta de un periodo) en página imprimible con su huella.
- **Parada:** enseñar la I y la II a dos o tres dueños antes de lanzar la III (punto 6). El informe de la mañana lo recuerda.

### Hostelería III · Escandallo, compras y almacén (unas 5 tandas)
- **HO7** escandallo con merma, último precio del albarán, margen y aviso de margen bajo.
- **HO8** pedido a proveedor sugerido, enviado por una persona. Reutiliza los recambios del Taller (**TA14**, T8): si T8 no está en ✔ cuando se lance, esta tanda lo hace primero como pieza común.
- **HO9** recepción de mercancía con temperatura de llegada, lote y caducidad (enlaza con el APPCC de la II).
- **HO10** importar el cierre del día del TPV (CSV o Excel con columnas asignadas) para el coste real de la semana; **HO11** inventario y mermas con motivo.

### Hostelería IV · Personal y sala (unas 5 tandas)
- **HO18** cuadrante con avisos de 12 horas entre jornadas, 9 horas al día y menores (ET art. 34.3 y 34.4); los límites del convenio los pone el dueño.
- **HO19** registro de jornada con PIN, corrección con rastro y cuatro años; dónde vive y qué se exporta, según los puntos 5 y la lectura del BOE de arriba. **HO20** previsto frente a hecho, sin nóminas.
- **HO21** reservas por teléfono por servicio y zona con alergias avisadas y confirmación con un toque; **HO22** plano de mesas que se juntan; **HO23** grupos y eventos con menú cerrado, señal y aviso de comida testigo si pasan de 40.

### Hostelería V · «Hoy», demo y auditoría (unas 4 tandas)
- **HP1** «Hoy» del encargado con lo de las cuatro noches; **HP3** demo rica (dos locales, unos 40 platos, un mes de APPCC con algún fuera de rango corregido, cuadrantes, jornada y reservas) y guía `hosteleria/GUIA.md`.
- **HP4** recorrido de un día como dueño, encargado, cocina y sala, con capturas; cada ✘ o ◐ que quede se arregla o pasa a otra noche, como en la fase A. **HP5** (revisión por un dueño o encargado) queda para los socios.

## Fases C y D
**Fase C abierta el 22/12/2026 por Presupuestos** (B0 a B5 de `docs/21`): prioridad 1 de su familia y no emite facturas. Gestión y Facturas esperan a VERI*FACTU, al asesor y a la decisión de usar IA en el programa.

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
