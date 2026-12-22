# Guía rápida: Alojamientos

Perfil `alojamientos` del programa de [Clínicas y centros](../../clinicas-y-centros/programa/README.md) (D-051). Todo lo que sale en la demo es inventado: el alojamiento (Apartamentos Ejemplo SL, NIF B00000000), las direcciones («Calle Inventada»), los huéspedes, sus documentos («DEMO00001»…), las rúbricas, el calendario de Booking.com y el enlace de reseñas (`.invalid`, no lleva a ningún sitio). El texto del RD 933/2021, de la Ley del IVA, del Reglamento de facturación y de la LO 3/2018 que usa el programa está copiado del BOE en [normativa.md](normativa.md). Todo lo legal y fiscal es borrador para el abogado y el asesor (pregunta 20 de [docs/21](../../../docs/21-trabajo-nocturno.md)).

## Probarlo
```bash
cd servicios/clinicas-y-centros/programa
python3 -m centros --demo --sector alojamientos
```
En el Mac, «Probar programa de centros.command», opción 10. Abre http://127.0.0.1:8765/ y entra como Laura Méndez (dueña, PIN 2580), Sara Pons (recepción, PIN 3691) o alguien de Limpieza: Marta Ruiz (PIN 4826), Diego Soler (PIN 7395) o Irene Calvo (PIN 5162).

La demo se monta con la fecha y la hora de cuando la arrancas: **seis unidades** (Ático, Bajo A, Bajo B, Primero, Estudio y la Casa rural La Era), **84 reservas** de un mes atrás a un mes adelante (directas, Airbnb, Booking.com, Vrbo y «otra»; una anulada), 48 clientes que hacen de titulares, partes con 99 viajeros (95 firmados en la tablet), limpiezas hechas y pendientes, un calendario de Booking.com importado y tres reseñas preparadas. A primera hora todavía no ha salido nadie: lo de las limpiezas se ve mejor a media mañana.

## Qué mirar
1. **Hoy** (A9, AP1), distinto según quién entra:
   - **Dueña y recepción.** Arriba, **«Para hoy»**: lo que hay que comunicar a Interior con su plazo de 24 horas (RD 933/2021, art. 6.3), las llegadas de hoy y mañana con el parte incompleto (con el dato que falta y su inciso del anexo I) y el **solape** del Bajo A con Booking.com. Debajo, cuatro cifras: llegadas, salidas, partes por comunicar y la **ocupación del mes** con lo vendido (el precio de cada reserva repartido por noches).
   - **Llegadas de hoy** por unidad y hora: titular, reserva, origen, personas y noches; si el parte está completo, cuántas firmas faltan, si ya se apuntó que han llegado y cómo está la unidad («Aún ocupada», «Sin limpiar», «Limpiando», «Unidad lista»). Tocar una abre su parte. En el **Ático** sale una reserva a las 11:00 y entra otra a las 16:00 con el parte completo y **sin firmar**.
   - **Salidas de hoy**, con su limpieza (quién la lleva y cómo va) y si la estancia tiene factura. **Limpiezas por hacer** (las de hoy y las atrasadas): la del Ático, sin asignar; otra, a medias. **Cómo están las unidades** y **Firmas que faltan** (art. 4.2).
   - **Salidas de los últimos 7 días sin factura**: es un recordatorio, no un plazo. La demo factura las de hasta 400 € (simplificada, RD 1619/2012, art. 4.1.a) menos la última; las de más de 400 € van en completa y piden el NIF y el domicilio del huésped, que la demo no trae: se ven ahí. Si la factura la emite otro (una plataforma), lo dice el asesor (pregunta 20.e).
   - **Solo la dueña**: los partes que pasaron su plazo de conservación (art. 5.3). Con la demo recién hecha no hay ninguno; salen al cabo de tres años.
   - **Limpieza** ve lo de su trabajo: llegadas y salidas por unidad y hora, «preparar para N personas», sus limpiezas de hoy y las libres (puede quedarse una), cómo están las unidades. **Ni nombres de huéspedes, ni números de reserva, ni plataforma, ni importes, ni partes**; tampoco quién lleva las limpiezas de otra persona.
2. **Reservas**: calendario de 14 días por unidad (un hueco abre una reserva), la ficha de cada reserva con sus dos plazos de 24 horas, el **parte de viajeros** (rellenar, «He visto el documento», **firmar en la tablet** y «Han llegado», o cuándo llegaron si se apunta después) y la **factura de la estancia** con el IVA que propone el programa y por qué (AL16). Pestañas: calendarios de plataformas (importar un .ics con vista previa, exportar el de cada unidad), unidades, datos del alojamiento y, solo la dueña, **conservación de partes** (AL12).
3. **Limpiezas**: las de la semana con quién las lleva; el estado de cada unidad; la lista de comprobación, las fotos y la incidencia (la del 25/11 en el Bajo B: «Falta una bombilla»). Entrando como Limpieza es **«Mis limpiezas»**, pensada para el móvil. Las reseñas preparadas se mandan a mano desde el teléfono de recepción; el programa no envía nada.
4. **Los casos de la demo:**
   - **Un parte vencido**: una estancia pasada con la llegada sin comunicar y sin firmar. Sale en «Para hoy» como vencida.
   - **La llegada de mañana** con un solo nombre: le faltan casi todos los datos del anexo I.
   - **El solape del Bajo A**: Booking.com tiene ocupadas noches de una reserva directa. Se enlaza («es la misma») o se resuelve; el programa avisa, no decide.
   - **Una reserva anulada** del Ático, con su rastro y su comunicación de anulación pendiente (art. 6.3 a).
   - **La casa rural** da desayuno: su IVA propuesto es el 10 % por los servicios hoteleros; los apartamentos, amueblados, al 10 % por ser de 30 noches o menos (Ley 37/1992, arts. 20.Uno.23.º e' y 91.Uno.2.2.º, con el RDL 29/2026).

## Antes de vender
- **SES.Hospedajes** (AL1): el formato del servicio web de Interior no se ha leído. El parte se copia a mano en la plataforma con el resumen que prepara el programa; «Enviar a Interior» está apagado (pregunta 20.d y «Pendiente de tu aprobación» en docs/21).
- **Abogado**: tarjeta del anexo I A.4.d (20.a), el no profesional (20.b), menores sin documento y comunicar los cambios (20.f), plazo del bloqueo y anuladas (20.g).
- **Asesor fiscal**: servicios hoteleros, las 30 noches y si factura la plataforma (20.e); simplificada hasta 3.000 €, NIF de turistas y la fecha de operación de VERI*FACTU (20.h).
- **Socios**: D-044 para leer el enlace .ics de las plataformas (20.c). Auditoría hecha en A10 ([AUDITORIA.md](AUDITORIA.md), arreglos en A11); falta que lo mire un dueño de apartamentos turísticos (AP5).
- VERI*FACTU (común, como en centros): enchufado y apagado.

## Lo que no está
- Lectura del DNI o pasaporte con una foto (AL2, complemento de IA), reservas que entran solas de las plataformas (solo sus fechas, desde archivo: AL3), la reseña que sale sola (AL5: se prepara, no se envía), cobros de la estancia y anticipos, tasa turística y la norma turística de cada comunidad (no leídas).
- La **agenda** de la demo sale de las reservas (A11, F3 de [AUDITORIA.md](AUDITORIA.md)): una «Entrega de llaves y bienvenida» a la hora de llegada de cada reserva de hoy a 10 días, con su titular, sin «Ha llegado» ni «Cobrar» (eso es de la reserva). No hay tickets, bonos ni lista de espera: **Informes** cuenta las facturas de estancia y la ocupación de las unidades, y la **caja** solo vende productos (los extras).
