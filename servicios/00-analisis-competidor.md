# Análisis de un competidor: catálogo de programas por sector (Saasophy)

Revisado el 03/12/2026 con el navegador, botón a botón, en saasophy.online, sus fichas de programa y sus guías de ayuda públicas. Todo lo de este documento es **lo que ellos dicen** en su web (hecho: «lo publican así»), no lo que hemos comprobado que su programa hace. Lo que es deducción nuestra va marcado como **hipótesis**.

No copiamos sus textos, su marca, su diseño ni su código: copiamos el **modelo de negocio**, que no tiene dueño. Ver «Qué podemos y qué no podemos copiar» al final.

## 1. Qué venden (cuatro líneas)

1. **Programas de gestión por sector** de pago único, instalados en el ordenador: 17 programas en 4 familias.
2. **Curso** «crea y vende automatizaciones con IA»: 135 € con IVA, cuatro semanas en directo, con descuentos permanentes de «solo hoy» y Black Friday.
3. **Talleres para equipos**: formación en IA a medida (presencial u online, ejemplo de 8 personas), sin precio publicado. Tres pasos: revisan cómo trabaja el equipo, adaptan el taller al sector y el equipo practica con un proceso real suyo de principio a fin y se lleva el flujo.
4. **Herramientas gratis** para captar: calculadora de precio y margen, de objetivo de ventas, validador de ideas, orientador.

El escaparate es un «equipo» de 11 (una fundadora y 10 agentes de IA con nombre propio). Es lo mismo que nuestra oficina de agentes.

## 2. El catálogo de programas

Precios publicados, más IVA, pago único (03/12/2026):

| Familia | Programa | Precio | Lo que destacan |
|---|---|---|---|
| Clínicas y centros | Dental | 1.690 € | Agenda por doctor y gabinete, odontograma y plan de tratamiento que pasa a presupuesto, consentimientos firmados en tablet, facturación exenta |
| | Estética | 1.190 € | Agenda por profesional y cabina, fotos antes y después, bonos, venta de producto con stock, comisiones |
| | Peluquería | 790 € | Caja rápida, ficha técnica con fórmulas de color, comisiones, felicitaciones y reseñas |
| | Fisio | 1.290 € | Agenda por fisio y box, escala de dolor con evolución, planes de ejercicios por WhatsApp o PDF, consentimiento de punción seca |
| | Psicología | 990 € | Notas confidenciales que solo ve quien las escribe, videollamada, tareas al paciente, consentimientos de menores y online |
| | Nutrición | 890 € | Mediciones con gráfica e IMC, planes de dieta y menús, consultas online, bonos de revisión |
| | Veterinaria | 1.490 € | Cliente con sus animales (especie, raza, chip, peso), cartilla de vacunas con aviso, quirófano, venta de pienso |
| | Fit | 1.190 € | Clases con plazas, lista de espera y reserva online; cuotas mensuales con remesa SEPA y recibos devueltos |
| Oficios | Reformas | 990 € | Presupuesto con IA por capítulos y partidas, certificaciones a origen, partes con fotos y firma, coste real por obra |
| | Concesionario | 1.490 € | Mesa de compra en subastas (puja máxima y margen), stock, factura REBU |
| | Alojamientos | 790 € | Parte de viajeros a Interior (SES.Hospedajes), DNI leído con foto, reservas de Airbnb, Booking y Vrbo |
| | Taller | 1.490 € | Órdenes de reparación con tablero de estados, recepción con firma, peritaciones, avisos de ITV |
| Empresas y autónomos | Gestión | 650 € | Facturas con IVA e IRPF, presupuestos, gastos, modelos 303, 130 y 111 calculados |
| | Facturas | 450 € | Lectura con IA de facturas de proveedor y subida a Holded |
| | Presupuestos | 350 € | Presupuesto con IA a partir de la descripción del trabajo, PDF con logo, seguimiento |
| Complementos con IA | Recepcionista | 690 € | Contesta el teléfono 24 h con voz, da y cambia citas, toma recados |
| | Lectura IA | 190 € | Rellena los gastos de Gestión desde el PDF o la foto, con la clave de Claude del cliente (unos 2 céntimos por factura, según ellos) |

Argumento de venta central: un programa en la nube de 99 €/mes cuesta 3.564 € en tres años; el suyo, 1.190 € una vez (su ejemplo con Estética).

## 3. Cómo está montado por dentro (lo que se ve desde fuera)

- **Un solo programa para todos los centros.** Las ocho guías de Clínicas y centros descargan el mismo instalador («Centros» para Windows y Mac). Al poner la clave de licencia, el programa «se configura según el tipo de centro» y carga servicios habituales con precios orientativos. **Conclusión:** es un núcleo común más un perfil por sector. Ocho productos, un solo código.
- **Local y en red.** Se instala en un ordenador principal; las tablets y móviles entran por la misma wifi escaneando un QR, cada persona con su PIN. Funciona sin internet. **Hipótesis:** un servidor local con interfaz web.
- **Primer arranque en unos dos minutos:** clave de licencia, datos del centro, equipo (PIN, comisión, si tiene agenda), horario y salas (gabinetes, cabinas o boxes) y mensajes.
- **Uso diario común:** agenda con buscar hueco, arrastrar citas, avisos de alergias y de paciente nuevo; recordatorio por correo la víspera y WhatsApp «con un toque»; caja con ticket o factura y cierre del día; bonos; fichas con fotos y consentimientos firmados en la tablet.
- **Avisos automáticos con interruptor:** cumpleaños, clientes que llevan unos 3 meses sin venir, reseña en Google al día siguiente, lista de espera cuando se libera un hueco y facturas sin cobrar.
- **VERI*FACTU:** el cliente sube su certificado electrónico (.p12 o .pfx), prueba la conexión y activa el envío; cada factura y ticket se envía y lleva QR.
- **Copias:** cada noche, a una carpeta de Google Drive, OneDrive o Dropbox; guardan 30 días.
- **Actualizaciones:** el programa pregunta al abrirse si hay una versión nueva.
- **Licencia:** un ordenador principal (las tablets no cuentan). La prueba de 14 días se bloquea al terminar y conserva los datos. Para cambiar de ordenador, se desactiva la licencia desde la página de compra. Sin devolución tras activar.
- **Venta y entrega:** cobro con Polar (pasarela para productos digitales) o por transferencia; el email trae la clave y los enlaces; los instaladores están en las *releases* de un repositorio público de GitHub y las guías en GitHub Pages.
- **Soporte:** correo y WhatsApp, y un botón «Enviar informe a soporte» que abre el correo con un informe técnico sin datos de clientes.
- **Instalación sin firmar:** las guías explican cómo saltarse el aviso de Windows («Ejecutar de todas formas») y el de Mac (`xattr -cr`). **Hipótesis:** el programa no está firmado ni notarizado.

## 3 bis. Lo que se ve en su repositorio público de descargas (03/12/2026)

- **Qué contiene:** solo la web de descargas, las guías y los instaladores ya compilados. El código del programa no está ahí. 111 commits y carpetas `actualizaciones`, `docs` y `licencias` (GitHub no deja leer las carpetas con nuestra herramienta).
- **Instaladores:** uno por familia o programa (Facturas, Presupuestos, Taller, Gestión, Alojamientos…) y **uno solo, «Centros», para los sectores de clínicas y centros**. Confirma el núcleo común.
- **Muy reciente:** la primera versión publicada es del 25/11/2026, y Alojamientos pasó de la 1.0.0 a la 1.0.4 en dos días (28 y 29/11). Los programas tienen como mucho dos semanas: no hay clientes con recorrido.
- **Tecnología (hipótesis):** instaladores de unos 5 MB en Windows y 12 MB en Mac, con paquetes de actualización `.app.tar.gz`. Encaja con **Tauri** (interfaz web dentro de una ventana nativa ligera), no con Electron (80-150 MB). No está confirmado.
- **Infraestructura gratis:** GitHub Releases para instaladores y actualizaciones, GitHub Pages para guías, Polar para cobrar. Coste fijo casi cero.

**Lo que nos sirve:** (1) un instalador por familia y no por sector; (2) publicar instaladores y actualizaciones en GitHub Releases, que es gratis; (3) que es un competidor de dos semanas: la ventaja de llegar antes es pequeña y se gana con fiabilidad. Lo de Tauri lo valoramos en la noche 6 (D-043): pesa poco, pero obliga a aprender Rust; con Python el instalador pesa más (decenas de MB), lo que no es un problema para una clínica.

## 4. Puntos débiles que podemos aprovechar

1. **Instalador sin firmar.** Pedir a una clínica que ignore un aviso de seguridad da mala imagen y lo bloquea un informático prudente. Nosotros: firmado en Windows y notarizado en Mac desde el primer día.
2. **Sin declaración responsable visible de VERI*FACTU.** Su licencia dice que el programa «ayuda a cumplir» y que la responsabilidad es del usuario; no vemos su declaración responsable de productor. La ley la exige al productor de cada versión desde el 29/07/2025, con multas de hasta 150.000 € por ejercicio. Nosotros: declaración responsable publicada por versión (revisada por un asesor fiscal).
3. **Datos de salud sin explicar.** Dental, fisio, psicología y nutrición tratan datos de salud (categoría especial del RGPD) y no dicen nada de cifrado en reposo, contrato de encargado de la copia en la nube ni registro de accesos. Nosotros: cifrado, registro de quién ve cada ficha y explicación clara para el responsable de protección de datos de la clínica.
4. **Actualizaciones «de esa versión»** sin plazo. Nosotros: decirlo claro (por ejemplo, cambios legales incluidos durante X años).
5. **Sin devoluciones.** Nosotros: prueba de 14 días con ayuda para instalar y migrar datos.
6. **Muchos productos nuevos** a la vez, hechos por una persona con agentes y publicados desde el 25/11/2026: sin recorrido real. Ganamos si somos más fiables, no si somos más.

## 5. Qué podemos y qué no podemos copiar

- **Sí:** el modelo (pago único, local, perfiles por sector, prueba de 14 días), la estructura del catálogo, el tipo de funciones (son las de cualquier programa de clínicas: Dentáctil, Odontonet, Klinikare, Flowww…) y la idea de un núcleo común.
- **No:** sus textos, su nombre, su logotipo, su diseño de página ni su programa. Copiar textos o diseño es infracción de propiedad intelectual y puede ser competencia desleal por confusión o imitación (Ley 3/1991, art. 6 y 11). Escribimos todo con nuestras palabras.
- **La prueba gratis:** Juan puede descargarla y usarla como cualquier cliente, en su ordenador, para ver cómo se maneja (sin introducir datos reales). Claude no descarga ni ejecuta programas de terceros, y su licencia prohíbe «desmontar» el programa: no lo descompilamos ni copiamos su código.

## Fuentes
- https://saasophy.online/ y https://saasophy.online/programas (leídas con el navegador el 03/12/2026)
- https://saasophy.online/programas/clinicas-dentales
- https://saasophy.online/formacion-para-equipos
- Guías: https://saramm1999-creator.github.io/saasophy-descargas/ayuda/dental.html, estetica.html y peluqueria.html
- Licencia: https://saramm1999-creator.github.io/saasophy-descargas/legal/licencia.html
- Repositorio y versiones publicadas: https://github.com/saramm1999-creator/saasophy-descargas y /releases
- Fechas de VERI*FACTU (1/1/2027 sociedades, 1/7/2027 resto) y declaración responsable del productor desde el 29/07/2025: AEAT (folleto VERI*FACTU), Infoautónomos y Holded; leído en el BOE el 22/12/2026 ([texto](../knowledge/fuentes/textos-boe.md)). Las fechas de quien factura las aplaza el RDL 43/2026 al 06/10/2028 si se convalida; la del productor no cambia.
