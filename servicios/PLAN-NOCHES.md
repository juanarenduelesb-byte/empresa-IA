# Plan de noches: los 17 programas del catálogo

Plan para construir todos los programas de `servicios/` en tandas nocturnas. Juan lo lanza cada día con una frase: **«lanza la noche»**. Basado en D-040 y D-041 (propuestas). Creado el 03/12/2026.

## Cómo se lanza una noche

Cuando Juan dice «lanza la noche», Claude:
1. Mira en la tabla «Estado» cuál es la primera noche sin lanzar. Si la anterior dejó tareas a medias, las pone delante.
2. Copia sus tareas en la «Lista de esta noche» de `docs/21-trabajo-nocturno.md`, con las reglas comunes de abajo.
3. Programa las tandas a partir de la siguiente hora libre: 22:17, 23:47, 01:17, 02:47, 04:17, 05:37 y 06:47, y el informe a las 07:31 con aviso al móvil. Si es tarde, solo las horas que quedan, y las tareas que no quepan pasan a la noche siguiente.
4. Marca la noche como lanzada en «Estado» y lo sube.

**Las tandas se aprueban solas** (modo automático): nadie tiene que aceptar nada de noche. Lo que necesita a una persona (pagar, firmar, un abogado o un asesor, leer una web que pide permiso) no se hace: se apunta en «Pendiente de tu aprobación» y la tanda sigue con lo demás.

## Reglas comunes a todas las noches
- Solo datos inventados. Nada se envía de verdad (correo, WhatsApp, SMS, AEAT, Interior, bancos).
- Código en `servicios/<familia>/programa/` y pruebas en `tests/<familia>/`. Cada tarea termina con pruebas y `bash tools/comprobar.sh` en verde.
- Stack de D-041 (Python, FastAPI, Pydantic, `sqlite3`). Cualquier librería nueva va antes como propuesta a `DECISIONS.md` con su motivo.
- No se copian textos, nombres ni diseño del competidor. Formatos oficiales (VERI*FACTU, SEPA, SES.Hospedajes, modelos de Hacienda) solo leídos de la fuente oficial; si no se puede leer, no se inventan.
- Cada programa termina con su guía de uso propia (`servicios/<familia>/<programa>/GUIA.md`) y su ficha actualizada (estado y qué falta para venderlo).
- La última tanda de trabajo de cada noche, si le sobra tiempo, hace un **repaso crítico** de lo de la noche.

## Estado

| Noche | Contenido | Estado |
|---|---|---|
| 1 | Programa base de centros, peluquería, estética, dental y facturación | Hecha (5 de 5; VERI*FACTU pendiente de los PDF de la AEAT) |
| 2 | Seguridad, copias, VERI*FACTU y repaso (con la caja y la gestión en pantalla delante) | Lanzada el 03/12 para la noche del 3 al 4 |
| 3 | Fisio y Nutrición | Sin lanzar |
| 4 | Psicología y Veterinaria | Sin lanzar |
| 5 | Fit | Sin lanzar |
| 6 | Licencia, prueba de 14 días, actualizaciones e instalador | Sin lanzar |
| 7 | Gestión y Presupuestos | Sin lanzar |
| 8 | Facturas y Lectura IA | Sin lanzar |
| 9 | Reformas y Taller | Sin lanzar |
| 10 | Alojamientos y Concesionario | Sin lanzar |
| 11 | Recepcionista y web de venta | Sin lanzar |
| 12 | Repaso final y lista «listo para vender» | Sin lanzar |

## Noche 1 · Programa base de centros (lanzada el 03/12)
C1 base de datos y reglas · C2 interfaz en el navegador y tablet · C3 peluquería y estética · C4 dental · C5 facturación · informe. Detalle en `docs/21` y en el informe del 03/12.

## Noche 2 · Seguridad, copias y VERI*FACTU
- **B1 · Repaso de la noche 1.** Termina lo que quedó a medias; prueba de extremo a extremo de un día de peluquería (citas, cobros, cierre). Hecho cuando: la prueba pasa.
- **B2 · Seguridad.** Roles (dirección, recepción, profesional), PIN con bloqueo tras intentos fallidos, registro de quién abre cada ficha, cierre de sesión por inactividad, y solo la red local si se pide. Hecho cuando: pruebas de permisos en verde.
- **B3 · Cifrado y copias.** Base de datos y copias cifradas con clave del centro; copia cada noche a una carpeta elegida (la de Drive, OneDrive o Dropbox ya sincronizada en el ordenador), 30 días guardados y restauración probada. Hecho cuando: una copia se restaura en limpio en las pruebas.
- **B4 · VERI*FACTU.** Registro de alta y anulación con huella SHA-256 encadenada, contenido del QR y fichero XML según la especificación oficial de la AEAT. Sin envío real (entorno de pruebas solo si no pide certificado). Hecho cuando: pruebas contra los ejemplos oficiales en verde. Si no se puede leer la especificación: pendiente para Juan.
- **B5 · Importar y exportar.** Importar clientes y servicios desde CSV o Excel de otro programa; exportar todo (derecho de portabilidad). Hecho cuando: pruebas en verde.

## Noche 3 · Fisio y Nutrición
- **F1 · Historia clínica común** para los sectores sanitarios: antecedentes, alergias, medicación, motivo de consulta, evolución por sesión. Hecho cuando: pruebas en verde.
- **F2 · Fisio.** Valoración inicial, escala de dolor de 0 a 10 con gráfica, zonas del cuerpo, plan de ejercicios con biblioteca propia (texto e imágenes libres) en PDF, consentimiento de punción seca, perfil con «box». Hecho cuando: pruebas y GUIA.md.
- **F3 · Nutrición.** Mediciones (peso, grasa, músculo, perímetros) con gráfica e IMC, planes de dieta y menús en PDF, bonos de revisión, enlace de videollamada configurable. Hecho cuando: pruebas y GUIA.md.
- **F4 · PDF.** Generador de documentos común (consentimientos, planes, presupuestos, facturas). Si hace falta una librería, D-042 como propuesta antes. Hecho cuando: los cuatro documentos salen en las pruebas.

## Noche 4 · Psicología y Veterinaria
- **P1 · Psicología.** Notas de sesión cifradas aparte que solo puede leer quien las escribe (ni la dirección), tareas para el paciente en PDF, consentimientos de menores (dos progenitores) y de terapia online, enlace de videollamada. Hecho cuando: prueba de que otro usuario no puede leer la nota.
- **P2 · Veterinaria: datos.** El cliente tiene animales (especie, raza, chip, peso, nacimiento), historia por animal, cartilla de vacunas y desparasitaciones con próxima fecha. Hecho cuando: pruebas en verde.
- **P3 · Veterinaria: uso.** Agenda por veterinario y quirófano, autorización de cirugía y anestesia, venta de pienso con stock, avisos de vacunas preparados (no enviados), facturación con IVA. Hecho cuando: pruebas y GUIA.md.

## Noche 5 · Fit
- **G1 · Clases.** Horario semanal con plazas, reservas, lista de espera que sube sola, asistencia. Hecho cuando: pruebas de plazas y lista de espera.
- **G2 · Socios y cuotas.** Tarifas, altas y bajas, cuotas mensuales que generan factura. Hecho cuando: pruebas en verde.
- **G3 · Remesas SEPA.** Fichero de adeudos directos (pain.008) según la norma del Consejo Europeo de Pagos, mandatos de los socios, recibos devueltos y su seguimiento. Hecho cuando: el XML valida contra el esquema oficial en las pruebas. Si no se puede leer el esquema: pendiente.
- **G4 · Reserva online.** Página local para que el socio reserve con su código (en la red del gimnasio; la publicación en internet queda para más adelante). Hecho cuando: pruebas y GUIA.md.

## Noche 6 · Licencia, prueba e instalador
- **L1 · Licencias.** Clave firmada con el sector, número de ordenadores y fecha; prueba de 14 días que bloquea al terminar y conserva los datos; desactivar para cambiar de ordenador. Sin servidor de licencias todavía (clave verificable sin internet). Hecho cuando: pruebas de caducidad y de clave falsa.
- **L2 · Actualizaciones.** Comprobar si hay versión nueva, copia antes de actualizar y migraciones de base de datos sin perder datos. Hecho cuando: prueba de migración de una versión a otra.
- **L3 · Instalador.** Propuesta D-043 de cómo empaquetar (por ejemplo PyInstaller o Briefcase) y flujo de GitHub Actions que genera el instalador de Windows y de Mac **sin firmar** como prueba interna. Hecho cuando: el flujo produce los dos archivos.
- **L4 · Asistente de primer arranque** revisado para los 8 sectores, con datos de demostración por sector. Hecho cuando: los 8 arrancan en modo demo en las pruebas.

## Noche 7 · Gestión y Presupuestos
- **E1 · Gestión: facturación general.** Reutiliza la del núcleo: varios tipos de IVA, retención de IRPF, clientes empresa, facturas periódicas, avisos de cobro preparados. Hecho cuando: pruebas en verde.
- **E2 · Gestión: gastos e impuestos.** Gastos por categoría, cálculo de los modelos 303, 130 y 111 con pruebas de casos inventados, y libros de IVA para la gestoría. Todo marcado «cálculo orientativo: revisar con asesor». Hecho cuando: pruebas con resultados calculados a mano.
- **E3 · Presupuestos.** Tarifas propias, presupuesto con IA a partir de una descripción (con el adaptador de modelos; modelo simulado en pruebas), PDF con logo, seguimiento de los pendientes, pasa a factura en Gestión. Hecho cuando: pruebas y GUIA.md de los dos.

## Noche 8 · Facturas y Lectura IA
- **I1 · Lectura de facturas.** De PDF o foto a proveedor, NIF, fecha, base, IVA, IRPF y total con el adaptador de modelos (simulado en pruebas), comprobación de que cuadra y validación del NIF. Hecho cuando: pruebas con facturas inventadas.
- **I2 · Programa Facturas.** Carpeta vigilada, bandeja de revisión y exportación a CSV genérico. Conector con un programa contable solo si su API pública se puede leer; si no, pendiente. Hecho cuando: pruebas y GUIA.md.
- **I3 · Complemento Lectura IA** para Gestión, con la clave del propio cliente guardada cifrada y coste estimado por factura. Hecho cuando: pruebas y GUIA.md.

## Noche 9 · Reformas y Taller
- **O1 · Reformas: presupuesto.** Capítulos, partidas, mediciones y precios propios; borrador con IA; IVA del 10 % en vivienda cuando proceda (con la condición escrita). Hecho cuando: pruebas en verde.
- **O2 · Reformas: obra.** Certificaciones a origen que generan factura, partes de trabajo con fotos y firma, pedidos a proveedores y coste real frente a presupuesto. Hecho cuando: pruebas y GUIA.md.
- **O3 · Taller.** Órdenes de reparación con tablero de estados, recepción con firma y fotos, siniestros (factura a aseguradora y franquicia al cliente), avisos de ITV y coche listo preparados. Hecho cuando: pruebas y GUIA.md.

## Noche 10 · Alojamientos y Concesionario
- **O4 · Alojamientos: reservas.** Calendario por alojamiento, importación de calendarios iCal de las plataformas, limpiezas con cada salida, reseña preparada. Hecho cuando: pruebas con un iCal inventado.
- **O5 · Alojamientos: parte de viajeros.** Datos obligatorios y fichero o envío según la especificación oficial de SES.Hospedajes, **sin enviar**; lectura del documento de identidad solo si se decide (datos sensibles). Si no se puede leer la especificación: pendiente. Hecho cuando: pruebas en verde.
- **O6 · Concesionario.** Mesa de compra (puja máxima con transporte, puesta a punto, gestoría, garantía e impuestos), stock y gastos por coche, factura en régimen especial de bienes usados (REBU). Lotes de subastas solo por importación manual de CSV. Hecho cuando: pruebas y GUIA.md.

## Noche 11 · Recepcionista y web de venta
- **R1 · Recepcionista (texto).** Agente que da, cambia y anula citas en la agenda de cualquier programa de centros, toma recados y dice que es una IA (art. 50 del Reglamento de IA). Voz y telefonía: propuesta D-04x con proveedores a elegir por los socios; no se contrata nada. Hecho cuando: pruebas con conversaciones inventadas, incluidas las trampas.
- **R2 · Web de venta propia.** Página del catálogo con las cuatro familias, ficha por programa, comparación de pago único frente a cuota, preguntas frecuentes y botón de prueba (sin pasarela de pago real). Textos propios con la marca Varios. Hecho cuando: publicada como artifact privado para revisar.
- **R3 · Guías.** Revisión de las 17 GUIA.md con el mismo formato. Hecho cuando: las 17 existen.

## Noche 12 · Repaso final
- **Z1 · Pruebas de extremo a extremo** de los 17 programas en modo demo.
- **Z2 · Seguridad y datos de salud:** repaso crítico de cifrado, permisos y registros en los sectores sanitarios.
- **Z3 · Lista «listo para vender»** por programa en `servicios/LISTO-PARA-VENDER.md`: qué está hecho, qué falta del lado técnico y qué falta del lado humano (declaración responsable, firma del instalador, sociedad, abogado, asesor, precios de Álvaro, pasarela de pago).

## Lo que ninguna noche puede hacer (lo hacéis vosotros)
- Declaración responsable de VERI*FACTU como productor, con asesor fiscal.
- Certificado de firma de código para Windows y cuenta de desarrollador de Apple (de pago).
- Constituir la sociedad que vende y factura.
- Revisión legal de la licencia, la privacidad y los consentimientos.
- Precios (Álvaro), pasarela de pago y dominio.
- Un centro piloto real que lo use antes de vender.
