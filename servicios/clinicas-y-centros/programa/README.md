# Programa de Clínicas y centros

Código del núcleo común de los ocho programas de la familia ([arquitectura](../../02-arquitectura-centros.md), D-040 y D-041, **propuestas**). Paquete Python `centros`; pruebas en `tests/centros/`. **Solo datos inventados.**

**Estado (05/12/2026):** hecho el núcleo de datos y reglas (tarea C1), el programa que se abre en el navegador: primer arranque, entrada con PIN, agenda, fichas de cliente y caja con ticket (tarea C2), los módulos de Peluquería y Estética (tarea C3), los de Dental (tarea C4) y la facturación (tarea C5) con su pantalla en la caja (B1, 04/12), la gestión del centro desde la pantalla (B2, 04/12), Peluquería terminada (B3, 04/12: avisos completos con correo en modo de prueba, comisiones con liquidación y fórmulas comparables) y Estética terminada (B4, 04/12: agenda por cabina, avisos de contraindicaciones y de consentimientos que faltan, notas de cada sesión, fotos antes y después lado a lado y consentimiento imprimible) y Dental terminado (B5, 04/12: odontograma dibujado, plan desde el odontograma, presupuesto imprimible con firma de aceptación en la tablet, lo hecho y lo pendiente y fotos clínicas), Fisio (C5, 05/12: historia clínica común con escala de dolor y gráfica, ejercicios para casa y consentimiento de punción seca), la noche 3 (05/12: copias con restauración, importar y exportar, lista de espera, QR para la tablet, informes, gastos e impuestos orientativos, envío real de correo con el servidor del centro y estados de espera, error y deshacer) y la auditoría de B6 (04/12: recorrido de un día entero en los tres sectores, permisos por rol con su tabla de pruebas, cierre por inactividad en pantalla, búsqueda de clientes sin tildes y errores de validación en español), con VERI*FACTU solo como interfaz desactivada hasta leer la especificación oficial de la AEAT. No se puede vender: ver [01-por-donde-empezar.md](../../01-por-donde-empezar.md).

## Qué hay

| Archivo | Qué hace |
|---|---|
| `centros/migraciones/0001_inicial.sql` | Tablas: centro, horario, personas, salas, servicios, productos, clientes, citas, bonos y su uso, tickets con líneas y cobros, cierres de caja |
| `centros/db.py` | Abre el archivo SQLite con claves ajenas activas y aplica las migraciones pendientes (versión en `PRAGMA user_version`) |
| `centros/seguridad.py` | PIN de 4 a 8 cifras guardado con scrypt y sal; rechaza PIN triviales (1111, 1234) |
| `centros/perfiles/*.json` y `perfiles.py` | Perfiles de peluquería, estética y dental (nombre de la sala, servicios y productos con `"precio_ejemplo": true`, campos de ficha, módulos, consentimientos) y alta del centro a partir de uno |
| `centros/agenda.py` | Crear, mover y anular citas sin solapes por persona ni por sala y dentro del horario; primer hueco o varios huecos libres para un servicio; confirmar, llegada y «no vino»; estado que se ve en pantalla |
| `centros/bonos.py` | Bonos de N sesiones: una sesión por cita, del mismo cliente y servicio, sin caducar |
| `centros/caja.py` | Cobro de servicios, productos y bonos con ticket correlativo por año; anular un ticket con motivo; cierre del día por forma de pago con descuadre de efectivo |
| `centros/clientes.py` | Alta, cambios y búsqueda de clientes; la ficha solo admite los campos del perfil con su tipo; registro de quién crea, ve o cambia cada ficha |
| `centros/migraciones/0002_acceso_ficha.sql` | Registro de accesos a las fichas, que no se puede cambiar ni borrar (disparadores) |
| `centros/app.py` | Servidor FastAPI: API JSON y la interfaz en la misma app, entrada con PIN, sesiones y límite de intentos |
| `centros/web/` | Interfaz: `index.html`, `app.css` y `app.js`, sin librerías |
| `centros/migraciones/0003_peluqueria_estetica.sql` | Fórmulas de color, movimientos de stock, archivos de la ficha, consentimientos y sus retiradas (sin cambios ni borrado), avisos y sus interruptores; porcentaje de comisión guardado en cada línea de ticket |
| `centros/formulas.py` | Fórmula de color de cada visita (marca, tono, oxidante, proporción, tiempo, zona y resultado) |
| `centros/comisiones.py` | Comisiones por persona sobre servicios y producto entre dos fechas |
| `centros/stock.py` | Entradas, ajustes por recuento con nota y productos bajo mínimo; las ventas apuntan su movimiento desde la caja |
| `centros/archivos.py` | Fotos antes y después y documentos de la ficha, guardados por su huella SHA-256 en una carpeta junto a la base |
| `centros/consentimientos.py` y `consentimientos.json` | Consentimientos firmados en la tablet (documento, imagen de la firma, fecha, hora y huellas SHA-256) y plantillas en **borrador** |
| `centros/avisos.py` | Recordatorio la víspera, cumpleaños, clientes sin venir y petición de reseña, cada uno con su interruptor. **Solo se preparan; no se envía nada** |
| `centros/migraciones/0004_dental.sql` | Exención de IVA por servicio (y copiada en cada línea de ticket), odontograma sin cambios ni borrado, plan de tratamiento con sus líneas fijas una vez presentado (disparadores) |
| `centros/odontograma.py` | Odontograma FDI: 32 piezas permanentes y 20 temporales, estado por pieza entera o por cara (O, M, D, V, L), con historial |
| `centros/planes.py` | Plan de tratamiento por fases: borrador → presupuesto numerado → aceptado (todo o en parte) o rechazado → terminado; hecho y pendiente por línea; desde el odontograma, aceptación firmada y presupuesto imprimible (B5) |
| `centros/demo.py` y `centros/__main__.py` | Centro inventado para enseñar el programa (`crear_demo_completa`, con semanas de actividad; `crear_demo`, mínimo para las pruebas) y arranque con `python -m centros` |
| `centros/migraciones/0006_llegada.sql` | Hora de llegada del cliente en la cita (recepción la marca con un toque) |
| `centros/migraciones/0007_confirmada.sql` | Hora a la que la recepción apunta que el cliente confirma la cita (estado «confirmada»; nada se envía) |
| `centros/migraciones/0008_caja_completa.sql` | Anulación del ticket (quién, cuándo y motivo; un anulado no vuelve atrás y ningún ticket se borra), datos fiscales del cliente, bono anulado, sesión de bono sin cita (con el ticket que la gastó) y movimiento de stock «anulación» |
| `centros/migraciones/0009_gestion.sql` | Horario propio por persona, festivos del centro y ausencias de una persona, plantillas de consentimiento del centro y texto propio de cada aviso |
| `centros/gestion.py` | Gestión desde la pantalla (B2): equipo (alta, cambios, baja, PIN), servicios, productos, salas, horario del centro y de cada persona, festivos y ausencias, plantillas de consentimiento |
| `centros/migraciones/0010_avisos_correo.sql` | Aviso de visitas sin cobrar, enlace de reseña en Google, «también por correo» por tipo, estado «enviado» y bandeja de correo (`correo`, sin cambios ni borrado) con el correo del centro; solo existe el modo de prueba |
| `centros/correo.py` | Correo de los avisos: en **modo de prueba** (por defecto) compone el mensaje entero con la librería estándar `email` y lo guarda en la bandeja; con el **envío real** encendido lo manda con el servidor de correo del centro (`smtplib`, TLS verificado) y apunta si salió o no y por qué (C4) |
| `centros/migraciones/0017_correo_real.sql` | Servidor de salida del centro (servidor, puerto, seguridad, usuario y contraseña), modo `real` que la base solo admite tras una prueba buena, y en la bandeja el resultado (`guardado`, `enviado`, `fallido`) con el motivo |
| `centros/migraciones/0005_facturacion.sql` | Series, facturas y sus líneas (sin cambios ni borrado), configuración fiscal (VERI*FACTU solo desactivado) y registro de facturación preparado |
| `centros/facturacion.py` | Factura simplificada y completa de un ticket, rectificativa por diferencias, desglose de IVA y exención, libro de facturas en CSV |
| `centros/migraciones/0014_importar_exportar.sql` | Importaciones con lo que dio de alta cada una (para deshacerla) y registro de exportaciones (sin cambios ni borrado) |
| `centros/importar.py` | Importar clientes, servicios, productos y bonos pendientes desde CSV o Excel: columnas por su título, vista previa fila a fila, todo o nada y deshacer (C1) |
| `centros/exportar.py` | Exportar todo el centro en un ZIP con hojas CSV, `centro.json`, tablas y archivos, sin los PIN (C1) |
| `centros/migraciones/0015_espera_y_plan_cobro.sql` | Lista de espera y enlace de cada línea del ticket con el tratamiento del plan dental que cobra (C2) |
| `centros/espera.py` | Lista de espera: apuntar, a quién le cabe un hueco que se libera (por orden de llegada), avisar, dar la cita y quitar (C2, N6) |
| `centros/cifrado.py` | Clave del centro (se crea al instalar, se imprime, se pide al restaurar) y cifrado AES-GCM de copias, fotos de las copias y la contraseña del correo (D0, D-042) |
| `centros/certificados.py` | HTTPS en la wifi: autoridad propia del centro y certificado del servidor para uvicorn (D0, D-042) |
| `centros/qr.py` | Códigos QR sin librerías (norma ISO/IEC 18004, modo byte, nivel M, versiones 1 a 10) para entrar desde la tablet (C2, N21) |
| `centros/migraciones/0016_gastos.sql` | Gastos del centro con su factura adjunta; no se cambian ni se borran de la base (se corrigen o se marcan como borrados con motivo) (C3) |
| `centros/gastos.py` | Gastos por categoría con factura adjunta, libro de gastos en CSV y resumen trimestral **orientativo** de IVA e ingresos y gastos (C3, N15) |
| `centros/informes.py` | Informes: facturación por día o mes, profesional y servicio, producto, ocupación, clientes nuevos y que repiten, ticket medio y bonos, con comparación y CSV (C3, N19) |
| `centros/migraciones/0018_historia_y_fisio.sql` | Historia clínica por versiones (sin cambios ni borrado), escala de dolor en `nota_sesion`, biblioteca de ejercicios y planes entregados con su copia exacta (C5) |
| `centros/historia.py` | Historia clínica común (fisio; después psicología y nutrición): valoración por versiones, serie de la escala de dolor y avisos de alergias y medicación en la cita (C5) |
| `centros/ejercicios.py` | Biblioteca de ejercicios del centro, planes para casa y texto para WhatsApp (C5) |
| `centros/perfiles/fisio.json` | Perfil de fisio: box, servicios exentos (propuesta), punción seca y suelo pélvico con su consentimiento (C5) |
| `centros/verifactu.py` | Interfaz de VERI*FACTU desactivada: sin formato hasta leer la especificación oficial de la AEAT |

## Importar y exportar (C1)
- Solo dirección, en Gestión › Importar y exportar. Orden recomendado: servicios y productos, clientes y después bonos (un bono se enlaza con su cliente por teléfono o, si no, por nombre y apellidos, y con su servicio por el nombre, sin tildes ni mayúsculas).
- Nada se guarda hasta «Importar»: antes se ve cada fila con «Entra», «Ya estaba» (cliente con el mismo teléfono, correo o, sin ninguno de los dos, el mismo nombre; servicio o producto con el mismo nombre) o «No entra» con el motivo. Importar es todo o nada.
- Importes como los escribe cada programa (25,50 · 25.50 € · 1.234,50), duraciones en minutos u horas (45 · 1 h 30 min · 1:30), fechas 25/03/1990, 25/03/90 o AAAA-MM-DD. Un bono pasado no es una venta: no hace ticket ni cuenta en la caja.
- **Deshacer** quita lo que entró y nadie ha usado. Lo usado (cliente con cita, cobro, firma o ficha abierta; bono con sesiones gastadas aquí) se queda y se dice cuál. Un producto que entró con stock no se puede borrar (sus movimientos no se borran nunca): se deja a cero con su ajuste, se desactiva y su nombre queda libre.
- **Exportar** da un ZIP con `clientes.csv`, `servicios.csv`, `productos.csv`, `bonos.csv`, `citas.csv` y `ventas.csv` (`;`, coma decimal, fechas en español; los cuatro primeros se vuelven a importar tal cual), `centro.json` y `tablas/` con todas las tablas, y `archivos/` con fotos y documentos. Sin los PIN. Cada exportación queda apuntada y no se borra.

## Informes, gastos e impuestos (C3)
- **Solo dirección** (pestaña «Informes»; la API da 403 al resto). Periodo con «Este mes», «Mes pasado», «Este trimestre», «Este año» o fechas; todo imprimible («Imprimir o guardar como PDF») y cada tabla en CSV (`;`, coma decimal, se abre en Excel).
- **Resumen:** facturado (IVA incluido, tickets no anulados) con la comparación con el periodo anterior de la misma duración, ticket medio (sin los tickets de 0 € de gastar una sesión de bono), ocupación (minutos con cita, sin anuladas ni «no vino», sobre el horario abierto de cada persona), clientes atendidos nuevos y que repiten, gráfica por día (hasta un trimestre) o por mes, por profesional (servicios y producto), servicios (veces, con bono y facturado), producto vendido y bonos (vendidos, sesiones gastadas y pendientes). Las gráficas son HTML y CSS, sin librerías. Referencia: informes de [Fresha](https://www.fresha.com/help-center/knowledge-base/reports/614-reporting-and-analytics-overview) y [Booksy](https://biz.booksy.com/en-za/features/stats-and-reports), sin copiar textos ni diseño.
- **Gastos:** cada factura de proveedor con fecha, categoría (13 fijas, con el IVA habitual como sugerencia), proveedor, concepto, total con IVA y tipo (0, 4, 10 o 21 %; base y cuota se calculan), número, forma de pago y **la factura adjunta** (PDF o foto, por su huella en la carpeta de archivos, como las fotos: entra en las copias y en la exportación). «Corregir» apunta otro y deja el primero borrado; «Borrar» pide motivo; nada desaparece de la base. Aviso de los que no tienen factura. Libro de gastos en CSV para la gestoría.
- **Impuestos (orientativo, «revisar con la gestoría»):** por trimestre, IVA repercutido (de la caja) e IVA soportado (de los gastos) con su resultado y el plazo habitual del modelo 303 según las [instrucciones de la AEAT](https://sede.agenciatributaria.gob.es/Sede/todas-gestiones/impuestos-tasas/iva/modelo-303-iva-autoliquidacion_/instrucciones-2026.html); ingresos y gastos sin IVA del trimestre y acumulados del año. Si todo lo vendido es exento (dental, fisio), dice que el IVA de los gastos no se recupera y lo cuenta como gasto; si se mezcla exento y con IVA, avisa de la prorrata y no la calcula. No calcula el modelo 130 ni el Impuesto sobre Sociedades. API: `GET /api/informes`, `GET /api/informes/{dias|profesionales|servicios|productos|ocupacion}.csv`, `GET/POST /api/gastos`, `GET /api/gastos.csv`, `POST /api/gastos/{id}/corregir|borrar`, `GET /api/gastos/{id}/documento`, `GET /api/impuestos(.csv)?anio=&trimestre=`.

## Lista de espera, tablets y detalles (C2)
- **Lista de espera** (Agenda › «Lista de espera», con cuántos esperan): cliente, servicio, con quién (o cualquiera), desde y hasta qué día y mañana, tarde o cualquier hora, con nota. Un cliente no está dos veces esperando el mismo servicio. «Buscar hueco» en cada apunte enseña las horas libres que encajan con lo que pidió y «Dar la cita» la crea con las reglas de siempre y lo saca de la lista. También se apunta desde «Buscar hueco» cuando ninguna hora le viene bien.
- **Al anular una cita** el programa enseña el hueco libre y a quién de la lista le cabe, **por orden de llegada**: misma persona (o le vale cualquiera), día dentro de lo que pidió, franja, horario y sala libres, comprobado como si se diera la cita. «Avisar por WhatsApp» abre el mensaje listo con el día y la hora y apunta que se avisó (nada se envía solo); «Dar la cita» la reserva. Un hueco que ya ha pasado no propone a nadie. API: `GET/POST /api/espera`, `GET /api/espera/candidatos?inicio=&persona_id=`, `POST /api/espera/{id}/avisado|citar|quitar`; `POST /api/citas/{id}/anular` devuelve el hueco y los candidatos.
- **Tablets y móviles** (Gestión › Tablets y móviles, recepción y dirección): si el programa se abrió en la wifi (`--red`, o «s» en el `.command`), enseña la dirección y un **código QR** para entrar apuntando con la cámara, con los pasos y el aviso de usarlo solo en la wifi privada. Con HTTPS (D0) enseña antes un primer QR para instalar la autoridad del centro en la tablet, con los pasos de iPad y Android y su huella. Si no, explica cómo abrirlo en la wifi. El QR lo genera `qr.py` (sin librerías): la prueba lo compara con uno leído por un lector real (OpenCV) y, si OpenCV está instalado, lo vuelve a leer.
- **Fechas y horas con desplegables** en todas las pantallas (día, mes con nombre y año; hora de 24 h de 5 en 5 minutos): ya no salen en el formato del sistema («12/04/2026 10:00 AM» en un ordenador en inglés). Un 31 de febrero se corrige solo.
- **«Por cobrar» en «Hoy»** cuenta lo de hoy y lo atrasado («18,00 € · 1 de otro día»), coherente con el aviso de al lado.
- **Pantalla del PIN:** cuatro círculos que se rellenan al teclear y una pista («Hola, Sara. Teclea tu PIN.»), sin huecos vacíos.
- **Dental, lo hecho con su cobro:** cada línea del ticket puede llevar el tratamiento del plan que cobra (`plan_linea_id`). En la ficha, «Hecho sin cobrar» con el total y «Cobrar lo hecho» (o «Cobrar» en cada uno) llevan a la caja los tratamientos con el precio y la exención del presupuesto aceptado; lo cobrado sale «✓ Cobrado». No se cobra dos veces, ni de otro paciente, ni lo no aceptado; anular el ticket lo deja otra vez sin cobrar.

## Horario, festivos y ausencias (B2)
- El **horario del centro** son tramos por día de la semana (hasta 4 por día, sin pisarse). Cambiarlo no anula nada: la pantalla avisa de las citas pendientes que quedan fuera.
- El **horario propio** de una persona tiene que caber en el del centro; lo que vale cada día es el cruce de los dos. Sin horario propio, trabaja el del centro.
- Un **festivo** cierra el día para todo el centro; una **ausencia** (vacaciones, formación…) cierra el día a una persona. Se ponen de uno en uno o por rangos de hasta 62 días.
- Dar cita, moverla y buscar hueco lo respetan, con el motivo claro: «Ese día el centro está cerrado (Fiesta local)», «Diego Soler no trabaja ese día (Vacaciones)», «Irene Calvo no trabaja a esa hora». En la agenda, las horas en que alguien no trabaja salen rayadas y su ausencia, en la cabecera.
- **Plantillas de consentimiento:** el centro puede cambiar el texto de una del programa, crear las suyas o apagarlas. Cada cambio tiene versión nueva y lo firmado guarda su texto, así que nada de lo firmado cambia. Siguen siendo borradores para revisar con el abogado.
- **Textos de avisos:** con huecos `{nombre}`, `{centro}` (y en el recordatorio `{servicio}`, `{hora}` y `{dia}`); un hueco que no existe se rechaza con la lista de los que valen. Se sustituye una sola vez (un nombre con llaves no se vuelve a sustituir).

## Probarlo en el Mac sin terminal

1. Clona el repositorio una vez con GitHub Desktop.
2. Haz doble clic en **`Probar programa de centros.command`** (en la raíz del repositorio): actualiza si puede, prepara Python la primera vez, pregunta el sector y abre el navegador.
3. Cada doble clic se actualiza solo desde GitHub (si no puede, sigue con la versión que tienes). Pregunta qué demo abrir: peluquería, estética o dental, y si se abre también para tablets y móviles por la wifi.

## Reglas que conviene saber
- **Un archivo = un centro.** El programa se instala en el ordenador del centro y no hay varios clientes en la misma base, así que no hace falta separar por cliente dentro de ella.
- **Dinero en céntimos enteros**; horas locales del centro en texto `AAAA-MM-DDTHH:MM`.
- Dos citas se solapan si una empieza antes de que acabe la otra; la que empieza justo cuando acaba otra no solapa. Las anuladas no ocupan.
- El primer hueco prueba en pasos de 15 minutos desde la apertura de cada tramo y nunca parte un servicio entre la mañana y la tarde.
- Cada cobro es todo o nada: si falta stock, el bono no vale o los pagos no suman el total, no queda ticket, ni stock descontado, ni sesión gastada. Si se pide factura al cobrar, cobro y factura van en la misma operación (`db.transaccion` se puede anidar con puntos de guardado): si la factura no se puede emitir (por ejemplo, sin NIF del centro), tampoco queda el cobro.
- **Anular un ticket** (recepción o dirección, con motivo de al menos 5 letras): deja de contar en la caja y en las comisiones, el stock vendido vuelve (movimiento «anulación»), las sesiones de bono gastadas vuelven a su bono, la cita vuelve a pendiente de cobro y, si tenía factura, se emite su rectificativa con el mismo motivo. No se anula el ticket de un día con la caja cerrada ni el que vendió un bono con sesiones gastadas. El ticket no se borra (disparadores).
- **Sesión de bono sin cita:** desde la caja se puede gastar una sesión de un bono del cliente del ticket aunque no haya cita (mismo cliente y servicio, sin caducar ni anular).
- Con la caja del día cerrada no se cobra en ese día ni se vuelve a cerrar.
- El ticket es el justificante interno. La factura con series y rectificativas está en `facturacion.py` (C5); VERI*FACTU, desactivado.

## Módulos de Peluquería y Estética (C3)
Cada módulo se enciende por el perfil del sector (`modulos`); si no está, la API responde 403.

| Módulo | Peluquería | Estética | Reglas |
|---|---|---|---|
| Fórmula de color | sí | no | Marca y tono obligatorios; si va con una cita, la cita es del mismo cliente y la fecha es la suya. La última sale primero |
| Comisiones | sí | sí | Cada línea guarda el porcentaje de su persona al cobrar, así que cambiarlo después no reescribe lo cobrado. Los bonos vendidos cuentan como servicio; la sesión gastada vale 0 € y no da comisión otra vez. Sin ticket anulado. Se redondea una vez por persona, tipo y porcentaje. El producto, si no se dice quién lo vende, es de quien cobra. **Admin ve las de todos; cada persona, solo las suyas** |
| Stock | sí | sí | Ventas, entradas y ajustes quedan apuntados con el stock que dejan y no se cambian ni se borran; un ajuste pide nota. Aviso de los productos en el mínimo o por debajo. Entradas y ajustes, solo recepción o admin |
| Fotos antes y después | no | sí | JPEG, PNG o WebP (y PDF como documento), de hasta 8 MB, comprobados por sus primeros bytes. Se guardan con el nombre de su huella en `centro-archivos/` junto a la base; al abrirlas se recalcula la huella y, si el archivo se ha tocado, no se enseña. **Piden que el cliente tenga firmado y sin retirar «Fotos antes y después»** |
| Consentimientos | sí | sí | El documento se compone con centro, cliente, plantilla y la explicación del profesional (obligatoria en los tratamientos); se guarda el texto exacto, su huella SHA-256, la firma PNG dibujada en la tablet, su huella y la fecha y hora. No se cambian ni se borran (disparadores); se retiran con otra fila (solo recepción o admin). Al abrirlo se recalculan las huellas |
| Avisos | sí | sí | Todos apagados al empezar (la demo completa los trae encendidos); los enciende admin. Recordatorio de las citas de mañana (sin pedir permiso comercial, hipótesis a confirmar con el abogado); cumpleaños (29/02 → 28/02 en años no bisiestos), sin venir (60 días por defecto, sin cita pendiente) y reseña (el día después, una vez cada 180 días) solo a quien acepta comunicaciones. Sin teléfono ni correo, no hay aviso. Generar dos veces no duplica. Recepción los manda a mano y los marca como hechos o descartados. **B3:** visitas sin cobrar (ver abajo), reseña con enlace y correo en modo de prueba |

**Las plantillas de consentimiento (`consentimientos.json`) son borradores inventados, sin revisión legal ni sanitaria**, y no describen riesgos clínicos: los escribe el profesional en la explicación. Dental tiene las suyas (extracción, implante, endodoncia y blanqueamiento) en el mismo estado de borrador.

## Envío real de correo (C4, 05/12)
Viene **apagado**. Gestión › Avisos › «Envío de verdad con tu correo» (solo dirección), en tres pasos:
1. **Servidor de salida** del correo del centro: servidor (SMTP), seguridad (SSL/TLS, normalmente 465, o STARTTLS, normalmente 587), puerto, usuario y contraseña (mejor una contraseña de aplicación si el proveedor la ofrece). `PUT /api/correo/servidor`.
2. **Correo de prueba** a la dirección del propio centro (`POST /api/correo/probar`). Si el servidor no lo acepta, sale el motivo en español (usuario o contraseña, certificado no válido, no se puede cifrar, no contesta, dirección rechazada…) y queda en la bandeja como «No salió».
3. **Encender** el envío real (`PUT /api/correo/modo`), con confirmación. La base no deja ponerlo en `real` sin una prueba buena, y cambiar el servidor o el remitente lo vuelve a modo de prueba.

Reglas:
- `smtplib` de la librería estándar con `ssl.create_default_context()`: el certificado del servidor se comprueba siempre. «Sin cifrar» solo se admite con un servidor en el mismo ordenador (`localhost`), para probar: una contraseña nunca viaja a la vista por la red.
- Espera máxima de 10 segundos por paso. Si un correo no sale, el aviso sigue «por mandar» (para WhatsApp o «Reintentar» desde la bandeja) y los automáticos **no lo reintentan solos**; si no se puede ni conectar, la tanda automática se para en el primero.
- La contraseña se guarda en la base **cifrada** con la clave del centro (D0, D-042; `cifrado.py`): ni en la base ni en sus copias está en claro, no sale por la API (solo «hay una guardada») ni en la exportación. Las de antes se cifran al arrancar; tras restaurar una copia de otro ordenador se pasa a la clave de este o, si no se puede leer, se borra y el correo vuelve a prueba.
- Probado solo contra un servidor SMTP simulado en `127.0.0.1` dentro de las pruebas (`tests/centros/test_centros_correo_real.py`); ningún correo ha salido a internet. Decisión: D-043 (propuesta).

## Estados de espera, error y deshacer (C4, P3)
- Mientras una acción espera al programa, su botón queda **ocupado** (desactivado, con un círculo que gira): un doble toque no cobra ni guarda dos veces.
- Si una pantalla tarda, sale una **pantalla de espera**; si no se puede abrir, una **pantalla de error** con el motivo y «Volver a intentar», en lugar de quedarse en blanco. Sin conexión con el programa, el mensaje lo dice en español.
- **Deshacer** en el aviso de abajo tras marcar un aviso como hecho o descartarlo (`POST /api/avisos/{id}/deshacer`; uno que ya salió por correo no vuelve) y tras quitar una línea del ticket en la caja. Quitar un tratamiento de un plan en borrador pide confirmación. Una prueba (`test_centros_estados.py`) falla si una llamada que borra, anula, quita, retira, restaura o deshace no tiene antes una confirmación propia o la ventana con su motivo, o si vuelve un `confirm`, `prompt` o `alert` del navegador.

## Avisos, correo, comisiones y fórmulas (B3, Peluquería terminada)
- **Se preparan solos.** El servidor prepara los avisos del día cada media hora (`programar_avisos`) y también al abrir «Hoy» recepción o dirección; generar otra vez no duplica. «Hoy» dice cuántos quedan por mandar y lleva a Gestión, Avisos.
- **Visitas sin cobrar** (`sin_cobrar`): citas de días anteriores con la llegada marcada y sin ticket vigente, de hasta 90 días. Se prepara el día después y otra vez cada `dias` (7 por defecto) mientras siga sin cobrar; si ese día no se abre el programa, sale el primer día que se abra. Es parte del servicio, no pide aceptar comunicaciones. En «Hoy» salen también con su botón «Cobrar».
- **Reseña con enlace de Google:** el texto lleva `{enlace}`, el de la ficha del centro en Google (`https://…`, validado). Sin enlace no se enciende, y encendida no se puede quitar el enlace mientras el texto lo use.
- **Correo en modo de prueba.** Cada tipo tiene «También por correo»: con el correo del centro puesto, los avisos de ese tipo a clientes con correo se componen como correo (remitente del centro, destinatario, asunto, fecha, texto plano UTF-8, sin saltos de línea en las cabeceras) y se guardan en la bandeja (tabla `correo`, que no se cambia ni se borra); el aviso queda «enviado». A mano, el botón «Correo» de cada aviso hace lo mismo. En modo de prueba nada sale del ordenador; el envío de verdad está en el apartado siguiente (C4). La bandeja y los mensajes completos: `GET /api/correo` y `GET /api/correo/{id}` (recepción o dirección); el correo del centro lo pone dirección (`PUT /api/correo`).
- **WhatsApp con un toque:** el botón abre `wa.me` con el mensaje listo; lo manda la persona y después pulsa «Hecho».
- **Comisiones:** `GET /api/comisiones/{persona_id}?desde=&hasta=` da la liquidación línea a línea (fecha, ticket, cliente, venta, porcentaje y comisión, sin anulados). La comisión de cada línea es orientativa; el total redondea una vez por persona, tipo y porcentaje. Dirección ve a todos; cada persona, solo lo suyo. Periodo de un año como mucho. En pantalla: periodo, totales, tabla por persona y liquidación imprimible.
- **Fórmulas comparables:** en la ficha, el historial va como línea de tiempo (la última arriba); se marcan dos o tres visitas para verlas lado a lado con lo que cambia resaltado, y «Repetir» copia una fórmula al formulario para ajustarla.

## Fisio (C5)
Migración `0018_historia_y_fisio.sql`; pruebas en `tests/centros/test_centros_fisio.py`. Guía de uso en [fisio/GUIA.md](../fisio/GUIA.md).
- **Historia clínica común** (módulo `historia_clinica`): `GET/POST /api/clientes/{id}/historia`. Cada guardado es una versión nueva (si no cambia nada, no crea otra); se ven todas con lo que cambió. Solo profesionales y dirección, con registro de accesos. Alergias y medicación con contenido (no «Ninguna», «No» o «-») salen como aviso en la cita, también para recepción. Psicología y nutrición la activan con el mismo módulo.
- **Escala de dolor** (módulo `escala_dolor`): `dolor` de 0 a 10 en la nota de sesión (`POST /api/clientes/{id}/notas`); fuera de fisio se rechaza. La gráfica usa la nota buena cuando hay corrección.
- **Ejercicios** (módulo `ejercicios`): `GET/POST /api/ejercicios`, `PATCH /api/ejercicios/{id}` (cambiar o retirar), `GET/POST /api/clientes/{id}/ejercicios` y `GET /api/planes-ejercicios/{id}/documento` (hoja A4 y texto de WhatsApp). Un plan guarda la copia de cada ejercicio tal como se dio y no se cambia ni se borra; como mucho 15 ejercicios.

## Psicología I (D1, 06/12)
Migración `0019_notas_confidenciales.sql`; pruebas en `tests/centros/test_centros_psicologia.py`. Perfil `perfiles/psicologia.json` sobre la historia clínica común (sin escala de dolor ni ejercicios).
- **Agenda:** sesiones de 50 minutos de cuatro tipos (primera consulta, seguimiento, pareja y online; la online sin sala), exentas como propuesta para el asesor fiscal y con el consentimiento «Tratamiento psicológico» en borrador.
- **Notas confidenciales** (módulo `notas_confidenciales`, `centros/confidencial.py`): `GET/POST /api/clientes/{id}/confidenciales` y `GET /api/confidenciales/{id}`. Solo las escribe y las lee quien atiende (profesionales, y dirección solo si pasa consulta) y **cada uno solo las suyas**: de las de otros, únicamente cuántas hay. Dirección sin agenda y recepción reciben 403; otro profesional, 403 al pedir una nota que no es suya. En la base van cifradas (AES-GCM) con una clave de cada profesional, guardada envuelta con una clave que sale de la del centro y de su número de persona; el cliente, la persona y el momento van como dato asociado, así que una nota o una clave copiadas a otra fila no se abren. No se cambian ni se borran (se corrigen con otra nota) y **no salen al exportar** (`exportar.SIN_EXPORTAR`). Las copias las llevan cifradas dos veces. Límite apuntado: quien tenga a la vez la base y `centro-clave.txt` podría descifrarlas con un programa propio; cerrarlo (envolver también con algo que solo sepa el profesional, con recuperación) queda para el instalador.

## Dental terminado (B5)
Migración `0012_dental.sql`; pruebas en `tests/centros/test_centros_dental_b5.py`. Guía de uso en [dental/GUIA.md](../dental/GUIA.md).
- **Del odontograma al plan:** el perfil dental dice qué tratamiento propone cada hallazgo (`hallazgo_tratamiento`: caries → Empaste en su cara, para extraer → Extracción simple, fractura → Corona en fase 2). `POST /api/planes/{id}/desde_odontograma` (profesional o dirección) añade al borrador una línea por pieza y servicio y no repite lo que el paciente ya tiene propuesto o pendiente en otro plan.
- **Aceptación firmada:** `POST /api/planes/{id}/aceptar_firmado` con la firma PNG y las líneas que acepta (o todas). En una sola transacción decide el plan y guarda en `presupuesto_aceptacion` el documento exacto (centro, paciente, número, lo que acepta y lo que no, importes, fecha y hora), su huella SHA-256, la firma y su huella y quién la recoge. No se cambia ni se borra (disparadores) y no se firma dos veces; un presupuesto caducado no se acepta.
- **Presupuesto imprimible:** `GET /api/planes/{id}/documento` (no de un borrador) con centro, paciente, líneas por fase, sumas y la aceptación con la comprobación de huellas.
- **Hecho y pendiente:** `GET /api/clientes/{id}/tratamientos` junta lo aceptado sin hacer y lo hecho (fecha, quién, presupuesto) de todos los planes del paciente.
- **Fotos clínicas:** dental tiene el módulo `fotos` con zonas propuestas (sonrisa, arcadas, laterales, radiografía); en dental solo dirección y profesionales las ven y suben (recepción, 403). Sin consentimiento de fotos aparte en el perfil: **propuesta sin revisar** por el abogado.
- **Consentimientos por tratamiento:** extracción, implante, endodoncia y blanqueamiento piden el suyo (la migración lo marca en clínicas ya creadas).
- **Demo dental:** odontogramas de 24 pacientes, planes en los cinco estados, presupuestos firmados, tratamientos hechos y pendientes, consentimientos y fotos clínicas generadas (formas, no personas).

## Estética terminada (B4)
Migración `0011_estetica.sql`, `centros/sesiones.py`; pruebas en `tests/centros/test_centros_estetica.py`. Guía de uso en [estetica/GUIA.md](../estetica/GUIA.md).
- **Servicios que piden consentimiento** (`servicio.consentimiento`): en el perfil, fotodepilación, peeling químico y micropigmentación piden el suyo; dirección lo cambia en Gestión › Servicios (solo uno de los que el centro puede firmar; vacío para ninguno). Si el cliente no lo tiene firmado y sin retirar, la cita lo dice («Falta firmar») en la agenda, en el detalle de la cita con «Firmar ahora», en «Hoy» y en la cabecera de la ficha. **Avisa, no bloquea.** La migración marca la fotodepilación de los centros de estética ya creados.
- **Contraindicaciones y alergias en la cita:** en estética los dos campos llevan `alerta_cita`, así que salen en rojo en cada cita y en la cabecera de la ficha (como las alergias en dental), sin devolver la ficha entera en la agenda.
- **Agenda por cabina:** en los sectores que dan cita por profesional y sala (estética y dental), la vista de día tiene «Equipo | Cabinas» (`GET /api/agenda?por=sala`); las citas de servicios sin cabina van en una columna «Sin cabina». Peluquería responde 400. La elección se recuerda en el navegador.
- **Notas de cada sesión** (módulo `notas_sesion`, tabla `nota_sesion`): zona, ajustes del equipo o producto y texto, ligadas a una cita hecha o de hoy del mismo cliente (no a una futura, anulada o «no vino») o sueltas. **Solo profesionales y dirección** las ven y escriben (403 para recepción: pueden llevar datos de salud); cada lectura y escritura queda en el registro de accesos. No se cambian ni se borran (disparadores): «Corregir» escribe otra que apunta a la anterior, y la ficha enseña las dos. `GET` y `POST /api/clientes/{id}/notas`; también desde el detalle de la cita («Nota de la sesión»).
- **Fotos antes y después lado a lado:** por zona, la primera de «antes» a la izquierda y la última de «después» a la derecha, con los días entre ellas; con más de dos fotos, una tira para elegir cuál va a cada lado. Sin la autorización «Fotos antes y después» firmada, el formulario cambia por «Firmar ahora».
- **Consentimiento imprimible:** documento A4 con el centro, el consentimiento y su versión, cliente, fecha y hora de la firma, quién lo recogió, el **texto exacto firmado**, la firma con el nombre y la comprobación de las huellas; «Imprimir o guardar como PDF» ([PDF de ejemplo](../../../docs/informes/capturas/2026-12-04/estetica-consentimiento-ejemplo.pdf)). El texto firmado lleva ahora la fecha como 04/12/2026 (antes 2026-12-04; lo ya firmado no cambia). Retirar pide el motivo en una ventana propia (antes, `prompt` del navegador) y el documento dice quién lo retiró.
- **Demo de estética:** consentimientos firmados antes de cada tratamiento que los pide (menos el de una clienta que viene hoy por primera vez, para ver el aviso), notas de unas dos de cada tres sesiones hechas, fotos de ejemplo generadas (formas sobre un fondo, sin personas) de tres clientas con su autorización firmada antes, contraindicaciones y alergias en algunas fichas, bonos de fotodepilación y cuatro productos. Las fotos van a la carpeta de archivos de la demo (`crear_demo_completa(..., carpeta_archivos=)`).

## Módulos de Dental (C4)
Módulos `odontograma` y `plan_tratamiento` del perfil dental (403 en otros sectores).

| Qué | Reglas |
|---|---|
| Odontograma | Numeración FDI: permanentes 11–18, 21–28, 31–38 y 41–48; temporales 51–55, 61–65, 71–75 y 81–85 (también lo comprueba la base). Estados de pieza entera (sana, ausente, para extraer, endodoncia, corona, implante, pieza de puente, fractura) y de cara (sana, caries, obturación, sellador, fractura); caras O, M, D, V y L, que se llaman incisal en incisivos y caninos y palatina arriba. Cada anotación es una fila nueva que no se cambia ni se borra: el estado actual es la última y el historial queda. **Anotan profesional y admin; recepción solo lo ve.** Todo queda en el registro de accesos |
| Plan de tratamiento | Líneas con servicio, fase (1 a 20), pieza y cara opcionales y precio (por defecto, el del servicio). Al **presentar** recibe número `P2027-00001`, validez (30 días por defecto) y total, y ya no se cambia (también lo impide la base): si hay que cambiar algo, plan nuevo. El cliente **acepta** todo, una parte o nada (rechazado); un presupuesto caducado no se acepta. Solo se marca **hecho** lo aceptado; puede apuntar el resultado en el odontograma de su pieza y cara en la misma operación (si algo falla, no queda nada). **Pendiente** = aceptado sin hacer; cuando no queda nada, el plan pasa a terminado. Crear y editar el plan y marcar hecho: profesional o admin; presentar y registrar la decisión: también recepción |
| IVA por servicio | Cada servicio lleva `exento_iva`. El perfil dental propone exentos los tratamientos y con IVA el blanqueamiento; **es una propuesta sin revisar: cada centro lo confirma con su asesor fiscal**. El plan suma lo exento y lo que lleva IVA; cada línea de ticket guarda la marca que tenía el servicio al cobrar, para la factura de C5 |
| Avisos en la cita | Los campos de la ficha marcados `alerta_cita` en el perfil (en dental, alergias y anticoagulantes) salen en rojo en la agenda y en el detalle de la cita: el texto de la alergia y «Toma anticoagulantes» si es sí. La medicación habitual no sale. La agenda no devuelve la ficha entera |

**Pendiente de Dental:** presupuesto con financiación en cuotas (solo el cálculo), radiografías como archivos de la ficha (hoy el módulo de fotos es de estética), firma del cliente en la aceptación del presupuesto (hoy la registra quien atiende) y revisión por un dentista de los estados del odontograma.

## Facturación (C5)
Migración `0005_facturacion.sql` y `centros/facturacion.py`. **Borrador para revisar con el asesor fiscal del centro.**
- **Datos del emisor:** sin NIF y dirección del centro no se factura (`PUT /api/facturacion/emisor`, solo admin).
- **Series** con su tipo: `T` simplificada (ticket), `F` completa y `R` rectificativa; admin puede crear más (`POST /api/facturacion/series`, de 1 a 4 letras). Cada serie numera por año, correlativa y sin huecos (`T2027-00001`), y la fecha no va hacia atrás dentro de la serie.
- **Factura de un ticket** (`POST /api/facturas`, recepción o admin): simplificada o completa (con nombre, NIF y dirección del destinatario). Los precios llevan el IVA incluido: base y cuota se calculan sobre lo no exento con el tipo del centro (por defecto 21 %, en `facturacion_config`), redondeando al céntimo; lo exento va aparte con el texto de exención. La marca de exento es la que tenía el servicio al cobrar (C4).
- **Un ticket, una factura vigente.** Para pasar de simplificada a completa o corregir una factura: rectificativa (`POST /api/facturas/{id}/rectificar`, con motivo) por diferencias, con las mismas líneas en negativo, y después otra factura. Una rectificativa no se rectifica.
- **Inmutables:** la base no deja cambiar ni borrar una factura emitida ni sus líneas.
- **Libro de facturas** para la gestoría: `GET /api/facturas/libro.csv?desde=AAAA-MM-DD&hasta=AAAA-MM-DD` (recepción o admin). CSV con `;` y coma decimal, en UTF-8 con BOM para que lo abra bien una hoja de cálculo; los textos que empiezan por `=`, `+`, `-` o `@` se escapan.
- **VERI*FACTU: preparado y desactivado.** `centros/verifactu.py` tiene la interfaz (`registrar`, `huella`, `datos_qr`, `activar`) y la tabla `registro_facturacion`, pero no hay formato: la especificación oficial de la AEAT (huella encadenada y QR) no se pudo leer y no se ha escrito de memoria. La base solo admite `verifactu_activo = 0`, `activar` falla con «No apto para clientes hasta la declaración responsable.» y nada se envía a la AEAT.
- **En pantalla (B1):** al cobrar se elige «Ticket», «Factura» (simplificada) o «Factura con datos» (nombre, NIF y dirección, que se pueden guardar en la ficha del cliente); un ticket ya cobrado se factura desde «Tickets y cierre»; la pestaña «Facturas» lista las de un periodo con sus totales (base, IVA, exento), abre cada una como documento imprimible («Imprimir o guardar como PDF»), rectifica con motivo, descarga el libro en CSV y deja a dirección poner el NIF y la dirección del centro y crear series.

Lo que falta decidir con el asesor fiscal: límite de importe de la factura simplificada en cada sector, el texto exacto de la exención, tipos de IVA distintos del general por servicio o producto, y si hacen falta facturas de sustitución además de la rectificativa.

## Probarlo

Hace falta Python 3.11 o más con las dependencias del repositorio (`pip install -e ".[dev]"` desde la raíz).

**Pruebas** (desde la raíz del repositorio):

```bash
python3 -m pytest -q tests/centros
```

**El programa con un centro inventado** (desde esta carpeta, `servicios/clinicas-y-centros/programa`):

```bash
python3 -m centros --demo                    # peluquería; o --sector estetica / --sector dental
```

Abre http://127.0.0.1:8765/ en el navegador. La demo crea un centro completo e inventado: 48 clientes, tres semanas de citas atendidas y cobradas, el día de hoy en marcha, la semana que viene medio llena, bonos con sesiones gastadas, fórmulas de color, un producto con stock bajo, NIF y dirección del centro (inventados), unas 100 facturas (simplificadas, completas para dos clientes con datos fiscales y una rectificativa), dos tickets anulados, una profesional que solo trabaja por las mañanas, vacaciones de otro dentro de una semana y un festivo más adelante. Personas y PIN (inventados): Laura Méndez, dirección, 2580 · Sara Pons, recepción, 3691 · Marta Ruiz 4826, Diego Soler 7395 e Irene Calvo 5162, profesionales. Al entrar se abre la pantalla **Hoy**. Atajos: `/` buscar cliente, `N` nueva cita, `C` caja, `H` hoy, `A` agenda. La base de la demo va a una carpeta temporal y se puede tirar. (Las pruebas usan la demo mínima de `demo.crear_demo`.)

**Desde una tablet o un móvil en la misma wifi:**

```bash
python3 -m centros --demo --red
```

La consola dice la dirección (`http://IP-del-ordenador:8765/`) y Gestión › Tablets y móviles enseña el código QR para entrar con la cámara. Sin `--red` solo escucha en el propio ordenador (127.0.0.1). Si el ordenador tiene cortafuegos, hay que dejar pasar ese puerto.

**Con una base propia** (sin demo): `python3 -m centros --base centro.sqlite`. La primera vez enseña el primer arranque: sector, nombre del centro y equipo con PIN.

**Qué se puede hacer en la interfaz:**
- Primer arranque: elegir sector, nombre del centro y dar de alta al equipo con su rol y PIN.
- Entrar: cada persona toca su nombre y teclea su PIN (en pantalla o con el teclado).
- Agenda: un día (columnas por profesional o por sala si el perfil lo dice) o la semana de lunes a domingo (cada profesional en su carril y color); filtro por profesional y por estado (sin confirmar, confirmada, en el centro, atendida, no vino, anulada) con recuento; línea roja de la hora actual; tocar un hueco para crear cita; «Buscar hueco» enseña las primeras horas libres repartidas (`/api/huecos`, la primera de cada hora); tocar una cita para confirmarla, marcar llegada o «no vino», cobrarla, verla o moverla con botones (15 minutos antes o después, al día siguiente, una semana después); arrastrarla a otro hueco o seleccionarla y moverla con las flechas del teclado. «Confirmada» es una marca sobre la cita pendiente (`confirmada_en`, migración 0007): nada se envía, la recepción la apunta.
- Clientes: buscar, crear y editar la ficha con los campos del sector; avisos que salen en la agenda; pestaña «Citas y cobros» con la línea de tiempo (próximas citas y lo pasado por meses, con el ticket de cada cita y las ventas sueltas), resumen, bonos y documentos (facturas, consentimientos y presupuestos que se abren desde ahí).
- Caja, en tres pestañas. **Cobrar:** fichas de servicios y productos, cliente del ticket con sus bonos («Gastar una sesión»), cobro con una o varias formas de pago, y entregar ticket, factura o factura con datos. **Tickets y cierre:** los tickets de cualquier día (con su factura o «Anulado»), cada uno con «Hacer factura», «Anular ticket» (dice antes qué va a pasar: dinero a devolver, stock, sesiones, cita y rectificativa) e «Imprimir»; cierre con lo cobrado por forma de pago, la cuenta del efectivo (fondo + cobrado = debería haber; contado; cuadra, sobran o faltan, mientras se escribe) y confirmación antes de cerrar; el cierre se imprime. **Facturas:** ver arriba.
- En la ficha, según el sector: fórmula de color; consentimientos («Firmar en la tablet»: se lee el documento, el cliente firma con el dedo y se guarda; se abre como documento imprimible, se guarda como PDF y se retira con motivo); notas de cada sesión; fotos antes y después lado a lado (en la tablet abre la cámara).
- Gestión (B2). **Dirección** tiene pestañas para todo el centro: **Equipo** (alta con rol, PIN y comisiones; cambiar rol, comisión, agenda y PIN; horario propio de cada persona; dar de baja y volver a dar de alta), **Servicios** (nombre, duración, precio, si necesita sala, si va exento de IVA y qué consentimiento pide; dar de baja), **Productos y stock** (alta con stock inicial y mínimo, entrada y recuento con motivo, aviso «Pedir»), **Horario y festivos** (horario de la semana con mañana y tarde, «copiar el lunes»; festivos del centro y vacaciones o días libres de una persona, de uno o varios días), **Puestos / Cabinas / Gabinetes** (alta, nombre, baja), **Consentimientos** (cambiar el texto de una plantilla, crear una propia, apagarla o volver a la del programa) y **Avisos** (interruptores, días, texto propio con huecos `{nombre}`, `{centro}`… y vista previa; avisos de hoy con botón de WhatsApp que abre el mensaje listo, «Hecho» y «Descartar»), además de **Comisiones**. Recepción ve stock, avisos y sus comisiones; cada profesional, solo sus comisiones.
- Primer arranque en una pantalla: sector y nombre, equipo con PIN, horario (de lunes a sábado ya puesto) y salas con su nombre (las del sector ya puestas). Todo se cambia después en Gestión.

## Copias de seguridad (C0, noche del 04/12)
- **Gestión › Copias de seguridad** (solo dirección): carpeta de las copias, cuántos días se guardan, «Hacer una copia ahora», lista de copias y **restaurar** desde la pantalla. Sugiere con un toque las carpetas de Google Drive, OneDrive o Dropbox que ya se sincronizan en el ordenador (en Windows y en Mac) y crea dentro «Copias del centro».
- **Cómo se copia:** con la API de copia en caliente de SQLite (`sqlite3.Connection.backup`, la que recomienda SQLite), nunca copiando el archivo con el programa abierto. Primero con un nombre temporal; se **comprueba que abre** (integridad, versión y centro) y solo entonces toma su nombre `centro-AAAAMMDD-HHMMSS-motivo.sqlite`. Es un solo archivo, sin `-wal` ni `-shm`, para que el sincronizador no suba nada a medias.
- **Cuándo:** cada noche desde las 21:00 si el programa está abierto; si la última tiene más de un día (el ordenador estuvo apagado), en cuanto arranca; **antes de cada actualización** (si el programa trae migraciones nuevas, copia antes de tocar la base); y a mano.
- **Cuánto:** 30 días por defecto (de 15 a 365); las 5 últimas no se borran nunca.
- **Fotos y documentos** de las fichas se copian a `archivos/` dentro de la carpeta, solo los que falten (van por huella).
- **Restaurar** comprueba la copia, guarda antes el estado de ese momento («Estado justo antes de restaurar», para deshacerlo), vuelca la copia, aplica las migraciones que le falten y cierra todas las sesiones. Dónde y cuánto se guarda no vuelve atrás con los datos.
- **Registro:** cada copia y cada restauración, con quién la hizo, en `registro-copias.txt` dentro de la carpeta.
- **Aviso en «Hoy»** para recepción y dirección si no hay copias o la última tiene más de 2 días.
- **Cifradas (D0, D-042):** cada copia sale a la carpeta ya cifrada con AES-GCM (`cryptography`) y la **clave del centro**, como `centro-…-motivo.cifrada`; la base se copia y se comprueba antes en una carpeta temporal de este ordenador, así que a la nube nunca llega en claro. Las fotos y documentos van como `huella.cifrado`. La clave se crea al instalar (primer arranque) en `centro-clave.txt`, junto a la base (no dentro), se enseña en la consola y en Gestión › Copias › «Ver e imprimir la clave», y **restaurar una copia cifrada la pide**: con una clave equivocada o una copia tocada no se cambia nada. Las copias antiguas `.sqlite` se siguen restaurando, con aviso y la marca «Sin cifrar» en la lista. Si se pierden la clave y el ordenador, las copias no sirven: por eso se imprime.

## Seguridad del programa (C2)
- **PIN por persona** con hash (C1). Tras 5 PIN incorrectos seguidos, esa persona y ese dispositivo quedan 5 minutos sin poder entrar.
- **Sesión** con un token aleatorio que vive en memoria del servidor (al reiniciar hay que volver a entrar) y caduca a los 30 minutos sin uso. Se guarda en `sessionStorage` de la pestaña, no en `localStorage`.
- **Permisos:** cualquiera del equipo ve agenda, clientes y caja; el cierre de caja es de recepción o admin; el registro de accesos a una ficha solo lo ve admin. **La gestión del centro (`/api/gestion…`) es solo de dirección** (403 para el resto).
- **Gestión segura:** nunca se borra nada con historia (personas, servicios, productos y salas se dan de baja); siempre queda al menos una persona de dirección activa y nadie se quita a sí mismo la dirección ni se da de baja; no se da de baja a quien tiene citas pendientes por delante ni una sala ocupada. Tras una baja, un cambio de rol o de PIN, las sesiones abiertas de esa persona se cierran (menos la de quien cambia su propio PIN).
- **Primer arranque una sola vez:** con el centro dado de alta, la API no deja volver a darlo de alta (ni cambiar el equipo por ahí).
- **Cabeceras:** política de contenido que solo deja cargar lo del propio programa (sin scripts en línea; las imágenes, también `data:` para la firma y `blob:` para las fotos, que se piden con la sesión), sin incrustar en otras webs, `nosniff` y sin caché. La interfaz pone todo el texto con `textContent`, nunca como HTML. No se publica la documentación automática de la API.
- **Entradas:** la API rechaza campos que no conoce (por ejemplo, no se puede pedir `forzar_horario` desde fuera) y pone longitudes máximas.
- **HTTPS en la wifi (D0, D-042):** con `--red` el programa sirve HTTPS con una **autoridad propia del centro** (`certificados.py`, la idea de mkcert): la primera vez crea la autoridad (10 años) y un certificado del servidor para `localhost`, `127.0.0.1` y la IP de la wifi (825 días, se rehace si cambia la IP), en `centro-https/`. Cada tablet instala la autoridad una vez desde el primer QR de Gestión › Tablets y móviles (`/autoridad.crt`, solo el certificado público) y entra con el segundo. `--sin-https` lo apaga, solo para probar.

## Lo que falta en el núcleo
- **Revisión legal de las plantillas de consentimiento** y de si el recordatorio de cita necesita permiso; hasta entonces el documento dice «borrador, no usar con clientes reales».
- Borrar fotos o documentos de una ficha (derecho de supresión) y qué pasa con los consentimientos al borrar un cliente: hoy no se borra nada.
- **Cifrar la base en el ordenador** (D-042, parte 2: `apsw-sqlite3mc`, con el instalador). Las copias y la wifi ya van cifradas (D0); la base y las fotos del propio ordenador aún no: un PIN de 4 cifras se adivina rápido si alguien se lleva el archivo.
- Instalar la autoridad del centro en el ordenador de recepción desde el instalador (hoy el navegador de ese ordenador avisa la primera vez con `--red`).
- Devoluciones parciales (hoy se anula el ticket entero) y anular tickets de un día con la caja ya cerrada.
- **VERI*FACTU** con la especificación oficial de la AEAT (ver Facturación).
