# Alojamientos

Programa para apartamentos turísticos, casas rurales y hostales. Familia: [Oficios](../README.md).

- **Estado:** en construcción. A1 a A4 (14 y 15/12/2026) hechos **en el módulo y la base**, con pruebas: alojamiento, unidades y reservas (`alojamientos.py`), parte de viajeros (`alojamientos_parte.py`), calendarios .ics (`alojamientos_calendario.py`), limpiezas y reseña (`alojamientos_salida.py`) y demo (`alojamientos_demo.py`). Desde el 16/12 (A1) el **perfil está activo** con API y pantalla de unidades, reservas y datos del alojamiento ([abajo](#perfil-activo-a1)); desde el 16/12 (A5) el parte, los calendarios y las limpiezas tienen también pantalla ([abajo](#pantallas-a5)). Estado de cada línea en [TERMINADO.md](../TERMINADO.md#alojamientos-apartamentos-turísticos-casas-rurales-hostales-y-pensiones).
- **Referencia del mercado:** el competidor analizado lo vende a 790 € + IVA, pago único (03/12/2026). **Nuestro precio lo fija Álvaro** en `negocio/finanzas/precios/`; esta cifra es solo orientación.
- **Prioridad:** 4 (1 = primero).
- **Datos sensibles:** Alta: documentos de identidad de huéspedes.

## Qué lleva
**Común:** Facturación con VERI*FACTU del núcleo cuando emita facturas.

**Propio del sector:**
- Parte de viajeros al Ministerio del Interior (SES.Hospedajes)
- Lectura del DNI o pasaporte con una foto
- Reservas de Airbnb, Booking y Vrbo en un calendario
- Limpiezas y reseñas

## Nota
Obligación legal con Interior y conexiones con plataformas: mucho riesgo.

## Plan de A0 (14/12/2026)
Alojamientos es un **perfil del programa de centros**, como el Taller y Reformas (D-051). Lista completa (AL1 a AL16 y AP1 a AP5) en [TERMINADO.md](../TERMINADO.md#alojamientos-apartamentos-turísticos-casas-rurales-hostales-y-pensiones); norma y formatos leídos en [normativa.md](normativa.md); noches en [PLAN-NOCHES.md](../../PLAN-NOCHES.md#alojamientos-detallado-en-a0-el-14122026).

**Cinco cosas que cambian el diseño (salen de leer la norma y las ayudas, no de los competidores):**
1. **Son dos comunicaciones, no una.** El RD 933/2021, art. 6.3, pide comunicar en 24 horas al reservar (o cambiar o anular) **y** al llegar. El programa lleva las dos cuentas atrás por reserva y avisa de lo que vence; no basta con un parte el día de entrada.
2. **El formato de Interior no es público.** La documentación del servicio web de SES.Hospedajes solo se descarga desde dentro de la plataforma (guía visual de Interior, apartado 14). Sin ella, el parte se prepara completo y se copia a mano en la plataforma (◐), como SEPA y VERI*FACTU antes de tener sus formatos.
3. **El anexo I pide el número de la tarjeta.** El programa no guarda números de tarjeta: se guarda tipo, titular y fecha, y el resto espera al abogado (AL13). Los datos del documento de identidad van cifrados desde el primer día, porque la base aún no lo está (D-042).
4. **Airbnb, Booking y Vrbo dan fechas, no reservas.** Su .ics bloquea noches, no dice que traiga el huésped y se actualiza cada 30 minutos a 3 horas: entra un bloqueo que el dueño completa, y el solape se avisa siempre. Leer el enlace es salir a internet y D-044 no está escrita: primero archivo.
5. **El IVA cambió el 1/12/2026.** Con el RDL 29/2026, el alquiler de un apartamento amueblado de 30 noches o menos (o con servicios hoteleros) deja de estar exento y va al 10 % (Ley 37/1992, arts. 20.Uno.23.º e') y 91.Uno.2.2.º). El tipo se decide por reserva (AL16), no por alojamiento.

## Qué se reutiliza de centros, el Taller y Reformas
| Pieza | Para qué sirve en Alojamientos | Qué le falta |
|---|---|---|
| Perfiles, primer arranque, PIN, roles y sesiones (`perfiles.py`, `seguridad.py`) | Perfil `alojamientos` con roles dueño, recepción y limpieza | El rol de limpieza sin datos de viajeros ni importes (como el mecánico tras T16) |
| Clientes (`clientes.py`) y vehículos del Taller como patrón (varios a nombre de un cliente, baja sin borrar) | Titular de la reserva; unidades del alojamiento | Viajeros por reserva (no son clientes con ficha comercial) y unidades con los datos del anexo I A.4.c |
| Agenda sin solapes (`agenda.py`) | La regla de solapes por sala sirve de patrón | Reservas por noches (fecha de salida no inclusiva), no por horas |
| Firma en la tablet con huella (`consentimientos.py`, `archivos.py`) | Firma del parte de cada viajero de 14 años o más (AL11) | Firma por viajero dentro de la reserva |
| Cifrado (`cifrado.py`) y notas cifradas (`confidencial.py`) | Campos del documento de identidad y del pago (AL9, AL13) | Cifrar por campo con la clave del centro |
| Avisos sin envío solo (`avisos.py`) y «Hoy» del Taller (`hoy_taller.py`) | Plazos de 24 horas, limpiezas, reseña preparada (AL5, AL10, AP1) | Cuenta atrás por reserva |
| Importar y exportar (`importar.py`, `exportar.py`) | Patrón de vista previa para el .ics (AL14) | Lector y escritor de RFC 5545 (biblioteca estándar): hecho en A3, `alojamientos_calendario.py` (sin «deshacer»: lo que la plataforma quita queda retirado y cada importación guarda su antes y después) |
| Tablero del mecánico del Taller (`mecanico_taller.py`) | Patrón de la lista de limpieza en el móvil (AL15) | Checklist y fotos por limpieza |
| Facturación, caja y VERI*FACTU (`facturacion.py`, `caja.py`, `verifactu.py`) | Factura de la estancia (AL6) con el tipo de AL16 | El 10 % de los alquileres de 30 noches o menos (leído, AL16); tasa turística: no leída |

## Parte de viajeros (A2, 14/12/2026)
En `centros/alojamientos_parte.py` (migración 0048, 19 pruebas en `tests/centros/test_alojamientos_a2.py`); pantalla desde A5: parte de cada viajero con el anexo I A.3 o B.3 y lo que falta con su inciso, documento y soporte cifrados, menores con su adulto y parentesco, «documento visto», pago sin número de tarjeta, los dos plazos de 24 horas del art. 6.3 con cuándo se comunicó, aviso de lo que falta antes de la entrada y el **resumen para copiar** en SES.Hospedajes (no es el formato oficial; `enviar` está apagado). Falta la firma en la tablet (AL11), que pide pantalla.

## Calendarios de Airbnb, Booking y Vrbo (A3, 15/12/2026)
En `centros/alojamientos_calendario.py` (migración 0050, 21 pruebas en `tests/centros/test_alojamientos_a3.py`); pantalla desde A5. Cada unidad tiene sus calendarios de plataforma; se **importa el archivo .ics** (vista previa primero) y lo que entra son **bloqueos de fechas** por su UID, no reservas: reimportar no duplica, lo que la plataforma quita o anula queda «retirado» y lo pasado no entra. Los **solapes se avisan** (con reservas y entre plataformas), no se impiden, porque la copia de la plataforma va con retraso. El dueño **completa** cada bloqueo (crea la reserva para el parte), lo **enlaza** con una reserva que ya tenía o lo marca «no es un problema» con su motivo; si la plataforma cambia o retira una enlazada, se avisa y la reserva no se toca. **Exportar** da el .ics de una unidad con «Ocupado» y ningún dato del huésped, con todo lo que sigue cerrado en otra plataforma (también lo marcado «no es un problema» y lo enlazado con una reserva anulada; repaso del 15/12); con `para=` quita lo que vino de esa plataforma, y nuestro propio calendario devuelto (eco) se reconoce por la marca del UID. El enlace se guarda, pero **leerlo está apagado** hasta que exista D-044 (pregunta 20.c de docs/21).

En la pantalla (A5): Limpieza no ve calendarios ni bloqueos (llevan el SUMMARY de la plataforma); el aviso de solape sale en «Hoy» y en «Para hoy» de Reservas, en los calendarios de la unidad y en la ficha de la reserva (`solapes_de_reserva`).

## Limpiezas, reseña y demo (A4, 15/12/2026)
En `centros/alojamientos_salida.py` (migración 0051, 21 pruebas en `tests/centros/test_alojamientos_a4.py`); pantalla desde A5. Un bloqueo de plataforma **sin completar** cuenta como huésped en el estado de la unidad y en la siguiente llegada que ve Limpieza, y se avisa de que sin reserva no hay limpieza ni parte (repaso del 15/12).
- **Una limpieza con cada salida (AL4):** la crea la base al dar de alta la reserva, para el día de la salida; si la reserva cambia de fechas o de unidad se mueve con ella, si se alarga una estancia ya limpiada se crea otra y si se anula la reserva se anula. Se piden más a mano (a mitad de estancia, una avería) con su encargo.
- **Desde el móvil (AL15):** el dueño o recepción la asignan (o Limpieza coge una libre). Limpieza ve sus limpiezas y las libres con la unidad, su dirección, cuándo sale la reserva y cuándo llega la siguiente y para cuántas personas; **ni nombres, ni teléfonos, ni importes, ni notas de la reserva, ni la plataforma**. Empieza (no antes del día), marca la lista del alojamiento (la cambia el dueño; las limpiezas ya creadas guardan la suya), añade fotos y termina; con algo sin marcar, dice por qué. Lo encontrado va en «incidencia». Lo hecho no cambia ni se borra.
- **Estado de cada unidad** para «Hoy» (AP1): limpiando, sucia, ocupada o lista, con aviso si llega alguien hoy y está sin limpiar (`estado_unidades`).
- **Reseña (AL5), preparada y no enviada:** apagada hasta poner el enlace; del día siguiente a la salida a tres días después, una por reserva y una cada 180 días por persona, solo a quien aceptó comunicaciones y solo de reservas directas u «otra». Las de Airbnb, Booking y Vrbo no: la plataforma pide su propia reseña y el contacto que da es para esa estancia (**decisión de producto, hipótesis**: sus condiciones sobre contactar fuera de la plataforma no se han leído). Va en su tabla, no en `aviso`, para que nunca salga sola por correo.
- **Demo (AP3):** `centros/alojamientos_demo.py` deja seis unidades (cinco apartamentos y una casa rural), unos dos meses de reservas de todos los orígenes, una salida y una llegada hoy en el Ático, una anulada, un .ics de Booking.com con un solape, partes comunicados (desde A5, todos los de antes de hoy menos uno, y las altas de las futuras), uno con datos por rellenar y otro vencido, limpiezas hechas, una a medias y las próximas asignadas, y reseñas preparadas. `demo.py` la llama cuando el perfil tiene «reservas»: `python3 -m centros --demo --sector alojamientos` (o la opción 10 de `Probar programa de centros.command`).

## Antes de venderlo
Ver los requisitos de [01-por-donde-empezar.md](../../01-por-donde-empezar.md#lo-que-no-se-puede-hacer-en-una-noche-vender).

## Perfil activo (A1)
`perfiles/alojamientos.json` del programa de centros: Dueño (admin), Recepción y Limpieza (profesional), familia de oficios, módulos `unidades` y `reservas`. Juan aprobó el 15/12 a las 23:27 añadir `alojamientos` a `OFICIOS` en `tests/centros/test_taller_t1.py` (solo eso, como R1 con `reformas`); activado el 16/12. Pruebas de la API y los permisos en `tests/centros/test_alojamientos_a1_perfil.py`.

**Pantalla (pestaña «Reservas», solo recepción y el dueño):**
- **Reservas:** calendario de 14 días por unidad con las reservas confirmadas (color por origen) y las noches ocupadas; la salida no cuenta como noche (RFC 5545, §3.6.1). Un hueco abre una reserva desde esa noche; la ficha de la reserva enseña los dos plazos de 24 horas del RD 933/2021, art. 6.3, el aviso de solape con un .ics importado (A3) y la historia; cambiar pide el motivo y anular también. El parte se prepara para copiarlo a mano en SES.Hospedajes: no se envía.
- **Unidades:** alta, cambio y baja (sin borrar) por el dueño, con lo que falta del anexo I (A.4.c o B.2).
- **Datos del alojamiento:** profesional o no (art. 5.4) y los incisos A.1 y A.2 o B.1; los cambia el dueño y el número de documento del titular (B.1.e) va cifrado y solo lo ve él.
- **Ficha del cliente:** sus reservas.

**Limpieza** no tiene Reservas, Clientes ni Caja (la API responde 403) y en «Hoy» y la agenda ve «Cita» en vez del nombre, sin teléfono ni importe. Ve los precios del catálogo, como el mecánico y el jefe de obra (visto en el repaso del 15/12, decisión de producto).

## Pantallas (A5)
El 16/12/2026, sobre lo que ya hacían los módulos (A2 a A4), con su API y 10 pruebas en `tests/centros/test_alojamientos_a5.py`. Capturas `a5-*` en 1440 y 820 en `docs/informes/capturas/2026-12-14/`.
- **«Para hoy»** encima del calendario de Reservas y en «Hoy» (recepción y el dueño): las comunicaciones del art. 6.3 que vencen o han vencido, las llegadas de hoy y mañana con el parte incompleto (AL2) y los solapes con las plataformas.
- **Parte de viajeros** desde la ficha de la reserva: cada viajero con lo que le falta y su inciso del anexo I, quién firma (art. 4.2) y «He visto el documento» (art. 4.3); el pago (A.4.d o B.4.c) sin número de tarjeta; «Han llegado» (art. 6.3 b) y «Apuntar que ya está comunicado» con su justificante; el **resumen para copiar** con su botón. «Enviar a Interior» está **apagado** y dice por qué. Ver o cambiar un parte queda en los accesos de la ficha del titular.
- **Calendarios de plataformas** (pestaña de Reservas): por unidad, los calendarios importados (añadirlos es del dueño), importar el .ics con vista previa, los bloqueos con «Completar», «Enlazar» y «No es un problema», los solapes y la descarga de nuestro .ics (todo o para cada plataforma). «Leer el enlace» está apagado (D-044).
- **Limpiezas** (pestaña nueva): el dueño y recepción ven el estado de cada unidad, las limpiezas de la semana con quién las lleva (se asignan desde la lista), piden una a mano, anulan con motivo, marcan las peticiones de reseña que han mandado ellos (WhatsApp o correo desde su teléfono) y el dueño cambia la lista de comprobación. Limpieza ve **«Mis limpiezas»** en el móvil: la unidad, la dirección, cuándo salen y cuándo llegan y para cuántas personas, sin nombres ni importes; se queda una libre, la empieza, marca la lista, hace fotos y la termina (con algo sin marcar, dice por qué).
- **Lo que falta:** la firma del parte en la tablet (AL11), «Hoy» completo de alojamientos (AP1), la guía de la demo (AP3) y lo que depende de fuera (formato de SES.Hospedajes, D-044, abogado).

## Conservación del parte y pago (A6, 18/12/2026)
En `centros/alojamientos_conservacion.py` (migración 0057, 12 pruebas en `tests/centros/test_alojamientos_a6.py`; normas en [normativa.md](normativa.md#1-ter-conservación-y-bloqueo-del-parte--leído-en-el-boe-el-18122026)). Pestaña **Reservas › Conservación de partes**, solo el dueño (capturas `a6-*` en `docs/informes/capturas/2026-12-14/`).
- **Plazo (AL12):** tres años desde la salida (RD 933/2021, art. 5.3), de fecha a fecha (Código Civil, art. 5.1). El no profesional no conserva (art. 5.4): se propone al salir con todo comunicado (pregunta 20.b).
- **Nada se hace solo:** el programa propone y el dueño confirma parte a parte. «Borrar» son dos pasos (LO 3/2018, art. 32): **bloquear** (los datos de viajeros y pago salen de la reserva a una copia cifrada con su huella; no se ven y solo se abren para una autoridad, apuntando cuál y por qué) y **destruir** la copia pasado el plazo de prescripción (propuesta de tres años, art. 72.1; pregunta 20.g).
- **Se queda:** la reserva (fechas, número, precio, titular) y las comunicaciones apuntadas. Las copias de seguridad guardan lo bloqueado hasta que caducan (30 días).
- **Pago (AL13):** además de lo de A2, un número de tarjeta entero (13 a 19 cifras que pasan Luhn) se rechaza en cualquier tipo de pago y en el titular; el IBAN se admite. Lo que se guarde de la tarjeta sigue esperando al abogado (pregunta 20.a).

## Factura de la estancia e IVA (A7, 18/12/2026)
En `centros/alojamientos_factura.py` (migración 0058, 14 pruebas en `tests/centros/test_alojamientos_a7.py`; normas en [normativa.md](normativa.md#1-quater-factura-de-la-estancia-e-iva--releído-y-leído-en-el-boe-el-18122026)). Botón **«Factura de la estancia»** en la ficha de la reserva (recepción y el dueño; capturas `a7-*` en `docs/informes/capturas/2026-12-14/`).
- **IVA de cada reserva (AL16):** el dueño dice de cada unidad si está amueblada, si da servicios hoteleros (y cuáles) y si vive en ella («Decir el IVA de la unidad»; cada cambio queda con quién y cuándo). El programa propone con cada requisito citado (Ley 37/1992, art. 20.Uno.23.º e' y 91.Uno.2.2.º, desde el 1/12/2026): 10 %, exenta o sin propuesta. Recepción factura con lo propuesto; otro IVA, o sin propuesta, solo el dueño y con su motivo, que sale en la factura. Avisa del devengo (art. 75.Uno.7.º) y de las reservas seguidas que pasan de 30 noches (pregunta 20.e).
- **Factura (AL6):** simplificada hasta 400 € con IVA y completa por encima (RD 1619/2012, art. 4.1.a), en la serie de la caja; el precio de la reserva lleva el IVA incluido; una vigente por reserva y se rectifica (también desde Facturas, por el camino de siempre). Pasa por VERI*FACTU como las demás (apagado; la exenta iría como «E1»). Sale en el resumen de impuestos.
- **Lo que falta:** cobros de la estancia, facturas de anticipos o por partes, tasa turística, ventas de Informes, «FechaOperacion» del registro VERI*FACTU y lo que diga el asesor (20.e y 20.h). La demo trae lo dicho de cada unidad y, desde A9, facturadas las estancias de la última semana de hasta 400 € (menos la última).

## «Hoy» por rol y guía de la demo (A9, 19/12/2026)
En `centros/hoy_alojamientos.py` (7 pruebas en `tests/centros/test_alojamientos_a9.py`; capturas `a9-hoy-*` en 1440 y 820 en `docs/informes/capturas/2026-12-14/`). Como «Hoy» del Taller y de Reformas: se calcula de lo que hay y no guarda ni envía nada. Cómo probarlo y qué mirar, en [GUIA.md](GUIA.md).
- **Dueño y recepción (AP1):** la tarjeta «Para hoy» de A5 (lo que vence del art. 6.3, partes incompletos y solapes), las cifras del día (llegadas, salidas, partes por comunicar y la ocupación del mes con lo vendido), llegadas y salidas de hoy por unidad (titular, parte, firmas del art. 4.2, si han llegado, cómo está la unidad, su limpieza y su factura), limpiezas por hacer, estado de las unidades, firmas que faltan, salidas de los últimos 7 días sin factura (recordatorio; pregunta 20.e) y reseñas preparadas. **Solo el dueño:** los partes que se proponen bloquear (art. 5.3).
- **Limpieza:** llegadas y salidas por unidad y hora con cuántas personas, sus limpiezas de hoy y las libres, y el estado de las unidades. Sin nombres de huéspedes, números de reserva, plataforma, importes, partes ni quién lleva las limpiezas de otra persona (prueba por la API). Cualquier otro rol ve lo mismo que Limpieza.
- **Lo lleno de la demo (AP3):** ya tenía unidades, reservas de todos los orígenes, el .ics con solape, partes en todos los estados, limpiezas y una anulada; A9 añade las facturas de la última semana y la [GUIA.md](GUIA.md).


## Auditoría (A10, 19/12/2026)
Un día como dueña, recepción y limpieza y la llegada de una familia de cuatro medida, con el guion [auditoria/recorrido.py](auditoria/recorrido.py) en 1440 y 820 (capturas `a10-*` en `docs/informes/capturas/2026-12-14/`): todo sale bien, sin errores de consola, pero con **11 fallos** apuntados en [AUDITORIA.md](AUDITORIA.md) para A11. Los tres altos: Limpieza recibe la lista de espera con teléfonos por la API, Informes no ven las estancias, y la agenda y la caja de la demo genérica contradicen las reservas. AP2: 98 toques y 453 teclas, entre 8 y 13 minutos estimados (objetivo, menos de 5).
