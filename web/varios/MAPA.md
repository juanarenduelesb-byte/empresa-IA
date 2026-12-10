# Mapa de la web de Varios (W1)

**Estado:** propuesta de la tanda web del 09/12/2026. Los textos los aprueban los socios. La identidad está en [MARCA.md](MARCA.md); W2 a W4 construyen esto en `web/varios/`.

**De dónde sale cada texto:** [docs/00](../../docs/00-negocio.md) (frase, problema, oferta en cuatro fases, competencia, lo que no somos, formación del art. 4), el [manifiesto](../../knowledge/identidad/manifiesto.md) y la [forma de trabajar](../../knowledge/identidad/forma-de-trabajar.md) (promesas y lo que no prometemos), `CLAUDE.md` (proceso antes que agente, código para reglas e IA para lenguaje, aprobación humana), los seis sectores de [priorizacion.md](../../knowledge/sectores/priorizacion.md) con el proceso típico de cada uno que ya usaba el [prototipo del 27/11](../prototipo-visual/index.html), y el catálogo de [servicios/](../../servicios/README.md). Nada más.

**Lo que se queda fuera a propósito**, porque no tiene fuente o no cuadra: «de 4 a 9 meses» de una gran consultora y «de 6 a 10 semanas hasta el piloto» (pregunta 13 de [docs/21](../../docs/21-trabajo-nocturno.md)); «no entrenamos con vuestros datos» (salía en el prototipo y no está escrito en ninguna decisión ni en el anexo de IA); «primera conversación de 30 minutos»; «garantizado» (se dice «separado y comprobado con pruebas», como propone la pregunta 13); cualquier precio (por decidir en docs/00; los importes de `servicios/` son del competidor, no nuestros).

## Páginas

| Archivo | Página | En el menú | Para qué |
|---|---|---|---|
| `index.html` | Inicio | Logotipo | Qué hacemos, cómo, con qué control, y pedir un diagnóstico |
| `metodo.html` | Cómo trabajamos | Sí | Las cuatro fases con entregable y decisión, y preguntas frecuentes |
| `servicios.html` | Servicios | Sí | Consultoría por fases, formación, trabajos a medida y programas |
| `sectores.html` | Sectores | Sí | Un proceso típico por sector, con quién hace cada paso |
| `seguridad.html` | Seguridad y control | Sí (como «Seguridad») | Qué no decide nunca la IA, datos, registro y normas |
| `nosotros.html` | Nosotros | Sí | Dos socios, qué valoramos y lo que no prometemos |
| `contacto.html` | Contacto | Botón «Pedir un diagnóstico» | Formulario que no envía nada y primera capa de privacidad |
| `programas.html` | Programas por sector | No; enlazada desde Servicios y el pie | Los programas de gestión de pago único, en preparación |
| `aviso-legal.html`, `privacidad.html`, `cookies.html` | Legal | Pie | Borradores marcados, pendientes de la forma jurídica |
| `404.html` | Página no encontrada | No | Volver al inicio |

**Menú:** Cómo trabajamos, Servicios, Sectores, Seguridad, Nosotros y el botón «Pedir un diagnóstico». Cinco enlaces y un botón, como piden las referencias (MARCA §1).

**Pie, en todas:** logotipo y la frase de la empresa; columnas «Empresa» (Cómo trabajamos, Servicios, Programas, Sectores, Nosotros), «Confianza» (Seguridad y control, Aviso legal, Privacidad, Cookies, Accesibilidad cuando exista) y «Contacto» (Pedir un diagnóstico); selector Sistema, Claro y Oscuro; «Nombre provisional. Los ejemplos llevan datos inventados.»; «© 2026». Sin redes sociales hasta que existan.

**Aviso en todas las páginas** (mientras no haya marca ni forma jurídica): una línea discreta en el pie, no una franja encima del contenido.

## Inicio (`index.html`)

1. **Héroe.** A la izquierda, el texto; a la derecha, el expediente (MARCA §2), que ocupa al menos la mitad del ancho. En móvil, el expediente va después de los botones.
   - Titular: **La IA hace el trabajo y una persona decide** (W5: antes eran dos frases con punto, el patrón de titular que más delata una web hecha por IA; el texto dice lo mismo)
   - Entradilla: Ayudamos a empresas medianas de sectores regulados a que la IA haga trabajo real en un proceso concreto, con control en cada paso y un resultado medido antes de escalar.
   - Botones: **Pedir un diagnóstico** (principal) y **Ver cómo trabajamos** (enlace).
   - Expediente, con la etiqueta «Ejemplo con datos inventados» en su cabecera: «Apertura de un siniestro», «Aviso recibido por correo». Filas: Póliza y cliente, identificados y póliza vigente (Regla); Plazo, dentro del plazo de comunicación (Regla); Datos del aviso, fecha, lugar y descripción extraídos (IA); Lo que falta, petición de documentación redactada (IA); Parte, borrador para el portal de la aseguradora (Persona, con el botón «Aprobar»). Al aprobar: sello «Aprobado por una persona».
   - Leyenda de las tres marcas bajo el expediente: Regla fija, IA, Persona.
2. **El problema** (tres columnas, sin iconos).
   - Título: **Lo que hoy se come las horas**
   - Trabajo repetitivo con documentos: Leer correos, revisar papeles, copiar datos entre sistemas y clasificar casos.
   - Sin equipo de IA: Las grandes consultoras tardan meses y facturan por horas. Un equipo propio pide perfiles que escasean.
   - Miedo a equivocarse: Datos de clientes, normas del sector y el Reglamento Europeo de IA.
3. **Cómo se reparte el trabajo** (la regla de la casa, cuatro líneas grandes con las marcas).
   - Título: **Proceso antes que agente**
   - Primero entendemos el proceso. Luego decidimos, paso a paso, qué hace cada uno.
   - Regla fija: plazos, vigencias e importes. Los calcula el código, siempre igual.
   - IA: leer, extraer y redactar. Donde hay lenguaje y ambigüedad.
   - Persona: lo externo, lo financiero, lo legal y lo contractual. Nada sale sin su aprobación.
4. **Cuatro fases** (el segundo momento: barras a escala en semanas).
   - Título: **Un proceso cada vez, con fecha**
   - Entradilla: Precio cerrado por fase. Al final de cada una, decidís vosotros si seguimos.
   - Diagnosticar, 3 semanas: casos de uso puntuados, clasificación de riesgo y hoja de ruta a 12 meses. Decidís qué pasa a diseño.
   - Diseñar, 2 semanas: proceso nuevo, arquitectura, controles y métrica de éxito firmada. Aprobáis el diseño y la métrica.
   - Construir, de 4 a 8 semanas: piloto en producción limitada. Decidís escalar, ajustar o parar.
   - Operar, continuo: monitorización, actualizaciones y soporte. Revisión trimestral.
   - Enlace: **Ver el método completo**
5. **El pago del piloto** (bloque sobrio, dos mitades dibujadas).
   - Título: **La segunda mitad, solo si se cumple la métrica**
   - Texto: El piloto se paga mitad y mitad. Antes de construir firmamos juntos la métrica y medimos cómo está hoy. Si al final del piloto no se cumple, la segunda mitad no se paga.
6. **Sectores** (selector de seis pestañas que cambia el expediente pequeño de la sección; cada uno con «Ejemplo con datos inventados»).
   - Título: **Empezamos por el proceso que más os cuesta**
   - Entradilla: Seis sectores y un proceso típico de cada uno. Empezamos por uno solo.
   - Pestañas y procesos: ver la página Sectores. Enlace: **Ver todos los sectores**
7. **Control** (cuatro frases cortas sobre la retícula visible).
   - Título: **Lo que la IA nunca decide**
   - Nada sale fuera sin una persona: ni un correo, ni un envío a un portal, ni una respuesta a un cliente.
   - Nada se paga sin una persona: importes, abonos y pagos.
   - Nada se firma sin una persona: contratos, compromisos y decisiones legales.
   - Nadie aprueba su propio trabajo: ni una persona ni la IA.
   - Enlace: **Ver seguridad y control**
8. **Cierre.**
   - Título: **¿Qué proceso os quita más tiempo?**
   - Texto: Contádnoslo y os proponemos por dónde empezar.
   - Botón: **Pedir un diagnóstico**

## Cómo trabajamos (`metodo.html`)

- Título: **Cómo trabajamos**
- Entradilla: Cuatro fases cortas, un proceso cada vez y una decisión vuestra al final de cada fase.
- Índice de anclas: Las fases, Lo que necesitamos de vosotros, Cómo medimos, Preguntas frecuentes.
- **Las fases**, una por bloque con cuatro datos alineados (Duración, Qué entregamos, Qué decidís, Qué necesitamos): los de Inicio §4, más «Formación en IA para la plantilla, como pide el artículo 4 del Reglamento Europeo de IA» como entrada aparte.
- **Lo que necesitamos de vosotros:** una persona que hace hoy el proceso y otra que decide; acceso a ejemplos del proceso; en diagnóstico y diseño trabajamos con datos inventados o agregados, y los reales llegan con el contrato firmado (texto del prototipo, de D-011 y de la forma de trabajar).
- **Cómo medimos:** Antes de construir, medimos cómo funciona hoy el proceso (la línea base) y firmamos cuánto debe mejorar. Sin línea base no damos cifras. La autonomía se gana: cada proceso empieza con una persona aprobándolo todo.
- **Preguntas frecuentes** (respuestas en párrafo, como IDEO):
  - ¿Cuánto cuesta? Precio cerrado por fase. Lo fijamos con vosotros cuando sabemos el proceso; no publicamos tarifas.
  - ¿Usáis nuestros datos reales? No hasta el piloto y con el contrato firmado.
  - ¿Qué pasa si el piloto no funciona? Si no se cumple la métrica firmada, la segunda mitad no se paga y decidís si ajustar o parar.
  - ¿La IA va a tomar decisiones por nosotros? No. Lo externo, financiero, legal o contractual lo aprueba siempre una persona de vuestro equipo.
  - ¿Cumplís el RGPD y el Reglamento de IA? Preparamos los controles y las evidencias; la revisión la hace un profesional. No ponemos sellos que no tenemos.
  - ¿Podemos seguir sin vosotros? Lo dejamos documentado. Qué es vuestro y qué nuestro lo fija el contrato.
- Cierre: **Pedir un diagnóstico**

## Servicios (`servicios.html`)

- Título: **Servicios**
- Entradilla: Una forma de trabajar y cuatro maneras de contratarla.
- **Consultoría por fases:** Diagnosticar, diseñar, construir y operar un proceso con IA. Enlace a Cómo trabajamos.
- **Formación en IA para la plantilla:** Para que quien usa la IA sepa qué hace y qué no, como pide el artículo 4 del Reglamento Europeo de IA.
- **Trabajos a medida:** Automatizaciones entre vuestras herramientas, asistentes, paneles y documentos, cuando no hace falta un proyecto entero. Si la tanda G6 de esta noche deja hecha `servicios/a-medida/`, la lista sale de ahí con sus mismos nombres; si no, el bloque se queda con esta frase.
- **Programas por sector:** Programas de gestión de pago único, instalados en vuestro ordenador, para clínicas, centros y otros negocios. En preparación. Enlace a Programas.
- Sin precios en ninguno.

## Sectores (`sectores.html`)

- Título: **Sectores**
- Entradilla: Seis sectores con mucho papel y normas exigentes. Uno de cada vez.
- Seis bloques, cada uno con el sector, su proceso típico y las cinco filas con su marca (Regla, IA, Persona). Todos con «Ejemplo con datos inventados»:
  1. **Seguros y mediación.** Apertura de un siniestro: póliza y cliente identificados (Regla), plazo de comunicación (Regla), datos del aviso extraídos (IA), petición de lo que falta redactada (IA), parte para el portal de la aseguradora (Persona).
  2. **Asesorías, gestorías y despachos.** Recepción de facturas y justificantes: emisor, fecha, base e impuestos extraídos (IA), NIF válido y periodo correcto (Regla), fecha límite del modelo calculada (Regla), petición del justificante redactada (IA), asiento propuesto para revisión (Persona).
  3. **Industria.** No conformidad de un proveedor: pedido, lote y defecto extraídos del informe (IA), proveedor homologado e histórico adjunto (Regla), fecha de respuesta según el acuerdo de calidad (Regla), reclamación redactada (IA), envío decidido por la persona de calidad (Persona).
  4. **Logística y transporte.** Incidencia de entrega: albarán, fecha y motivo extraídos (IA), conciliada con el envío y la tarifa (Regla), dentro del plazo de reclamación (Regla), respuesta al cliente redactada (IA), abono decidido por una persona (Persona).
  5. **Servicios financieros.** Alta de un cliente: datos de la documentación extraídos (IA), documentos exigidos comprobados uno a uno (Regla), petición al cliente redactada (IA), el riesgo nunca lo valora la IA (Persona), alta aprobada por una persona (Persona).
  6. **Sanidad privada, solo procesos administrativos.** Autorización de una aseguradora: datos administrativos extraídos (IA), documentos que pide la aseguradora comprobados (Regla), petición al paciente redactada (IA), datos de salud con revisión legal previa (Regla), envío hecho por una persona (Persona).
- Nota al final: El proceso con el que nos preparamos es el de seguros. Los demás son ejemplos de cómo se reparte el trabajo.
- Cierre: **Hablar de vuestro proceso** (a Contacto).

## Seguridad y control (`seguridad.html`)

- Título: **Seguridad y control**
- Entradilla: Aquí decimos lo que hacemos. No ponemos sellos que no tenemos.
- **Lo que la IA nunca decide:** cobertura, culpa, fraude, importes ni rechazos (manifiesto, promesa 3), y las cuatro frases de Inicio §7.
- **Vuestros datos, separados:** Cada cliente ve solo lo suyo. Lo separa la propia base de datos y lo comprueban pruebas en cada cambio.
- **Todo queda registrado:** Quién pidió, quién aprobó, qué versión y por qué, en un registro que no se puede borrar.
- **Datos inventados hasta el piloto:** Diagnóstico y diseño trabajan con datos inventados o agregados.
- **Normas:** Os decimos por escrito qué sistema es según el Reglamento Europeo de IA y qué obligaciones aplican. RGPD en todos los proyectos; DORA, NIS2 y las de vuestro sector cuando apliquen. Preparamos los controles y las evidencias; la revisión la hace un profesional.
- **Documentos** (idea de McKinsey, MARCA §1): «Anexo de uso de IA, disponible cuando lo revise el abogado». Sin enlace hasta entonces.

## Nosotros (`nosotros.html`)

- Título: **Nosotros**
- Entradilla: Somos dos socios. Quien vende es quien ejecuta.
- **Quiénes somos:** uno construye el producto y otro lleva la relación con los clientes. Nombres, fotos y biografías, cuando los socios lo decidan: sin fotos de archivo. Mientras tanto, los dos papeles en dos líneas y una nota discreta «Nombres y biografías, cuando los socios lo decidan» (antes era un hueco con borde discontinuo, que parecía una web a medio hacer).
- **Lo que valoramos:** las cinco líneas del manifiesto (un proceso que funciona, un resultado medido, reglas en código, una persona que aprueba, decir lo que no sabemos).
- **Lo que no prometemos:** cero errores; cumplimiento certificado; un «CEO digital»; ahorros, plazos o cifras que no hayamos medido.
- **Lo que no somos:** una plataforma que haya que adaptar; una empresa de todos los sectores a la vez.
- Cierre: **Pedir un diagnóstico**

## Contacto (`contacto.html`)

- Título: **Pedir un diagnóstico**
- Entradilla: Contadnos qué proceso os quita más tiempo y os proponemos por dónde empezar.
- Campos: Nombre, Correo de trabajo, Empresa, Sector (lista con los seis y «Otro»), ¿Qué proceso queréis mejorar?
- Bajo el campo de texto: No incluyáis datos de vuestros clientes.
- Botón: **Enviar**. Al pulsarlo, la página dice: «Esta versión de la web no envía nada todavía.» No sale ningún dato del navegador.
- Primera capa de privacidad junto al botón (RGPD art. 13, [docs/26](../../docs/26-web-clientes.md) §4): responsable, finalidad, base y derechos, con «[Pendiente de la forma jurídica]» donde falte el dato.

## Programas por sector (`programas.html`)

- Título: **Programas por sector**
- Entradilla: Programas de gestión de pago único, instalados en el ordenador del negocio, con un perfil por sector.
- Estado, en una línea visible: En preparación. Probados con datos inventados; todavía no se venden.
- Cuatro familias con sus programas por nombre, sin precios: Clínicas y centros (peluquería, estética, dental, fisioterapia, nutrición, psicología, gimnasios y estudios, veterinaria); Oficios (taller, reformas, alojamientos, concesionario); Empresas y autónomos (presupuestos, facturas, gestión); Complementos con IA (lectura de documentos, recepcionista).
- Cierre: **Avisadme cuando esté** (a Contacto, con el sector ya elegido).

## Legal (`aviso-legal.html`, `privacidad.html`, `cookies.html`)

- Cada una con la franja «Borrador pendiente de revisión legal y de la forma jurídica» arriba, en el color de excepción.
- Aviso legal: los datos que pide el art. 10 de la LSSI-CE, con «[Pendiente]» en cada uno ([docs/26](../../docs/26-web-clientes.md) §4).
- Privacidad: la del formulario, con los mismos huecos.
- Cookies: La web no usa cookies de analítica ni de terceros. Solo guarda en vuestro navegador si elegís el modo claro u oscuro. (Propuesta de docs/26: la confirma quien revise lo legal.)

## Lo que decide cada tanda siguiente

- **W2:** el CSS del sistema (variables de MARCA §4, escala de §3, retícula de §5), cabecera, pie, `index.html` completo y `metodo.html`.
- **W3:** el resto de páginas de este mapa y las animaciones de MARCA §6.
- **W4:** 390, 820 y 1.440 px, teclado, foco, contraste y rendimiento.
- **W5:** repaso contra la lista de `unslop` y lo que pide Juan, capturas y publicación.
