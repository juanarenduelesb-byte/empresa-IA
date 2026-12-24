# Lista de servicios a medida

Ficha de cada servicio de la [familia a medida](README.md). Cada una dice qué es, para quién, qué se entrega, cuánto tarda, cómo se mide, qué riesgo tiene y de dónde sale la idea.

**Cómo leerla.** «Cuánto tarda» es una **hipótesis** de Claude sin medir: se corrige con el primer encargo de cada tipo. El precio está «[POR CONFIRMAR]» en todos porque el repositorio no tiene precios propios. El riesgo es para el cliente y para Esclusa: **bajo** (no toca sistemas ni datos del cliente), **medio** (toca sus sistemas o datos, sin hablar con terceros) y **alto** (habla con terceros en nombre del cliente o trata datos sensibles).

Propuesta (D-053), pendiente de los socios. Nada de esto se ha construido para un cliente.

---

## 1. Automatizaciones entre vuestras herramientas

- **Qué es.** Que los datos pasen solos de una herramienta a otra: una cita del formulario de la web al calendario, un contacto del portal a la hoja de seguimiento, un recordatorio la víspera de la cita. Reglas fijas, sin IA salvo para leer un texto libre.
- **Para quién.** Pymes que copian a mano datos entre correo, calendario, hoja de cálculo y su programa de gestión. En el estudio de Álvaro: clínicas (recordatorios y revisiones), inmobiliarias (contactos de portales), talleres (avisos del estado del coche) y tiendas en línea (carritos abandonados).
- **Qué se entrega.** La automatización funcionando en las herramientas que el cliente ya paga, con un registro de cada ejecución; un documento de una página (qué hace, qué no, cómo se apaga y qué se hace a mano si falla); y las pruebas de fallo, duplicado y recuperación.
- **Cuánto tarda.** 1 a 3 semanas (hipótesis).
- **Cómo se mide.** Línea base antes de empezar (cuántas veces al mes se hace a mano y cuánto tarda cada una, declarado por el cliente o medido) y, después, ejecuciones correctas frente a fallidas y duplicados (KPI del [especialista en automatización](../../knowledge/procesos/automatizacion.md): casos que pasan sin tocar y fallos por integración).
- **Riesgo: medio, alto si envía mensajes a terceros.** Credenciales del cliente (una por cliente, nunca compartidas; P30). Un mensaje que sale a un paciente o a un cliente es una acción externa: empieza con una persona que aprueba (A1 o A2 de [docs/29](../../docs/29-autonomia.md)). Si la herramienta de automatización es n8n, su licencia restringe ofrecerla alojada a terceros ([OSS-N8N](../../knowledge/fuentes/registro.md#oss-n8n)); cualquier herramienta nueva necesita su decisión. La conexión con WhatsApp tiene sus propias condiciones, que no hemos leído: se comprueban con fuente antes del primer encargo.
- **De dónde sale.** Estudio de prospectos de Álvaro; docs/22 y docs/23 §4 (n8n o Activepieces «todavía no»; «tendrá sentido cuando un cliente necesite automatizaciones que su equipo pueda tocar sin programar»).

## 2. Lectura de documentos

- **Qué es.** La IA lee facturas, albaranes, partes o formularios (PDF, foto o correo) y deja los datos en una hoja o en el programa del cliente. Las comprobaciones (NIF válido, suma de bases e impuestos, fechas) las hace el código. Una persona revisa lo dudoso.
- **Para quién.** Quien recibe documentos en volumen: asesorías y gestorías, administración de una pyme, empresas que reciben facturas de proveedores.
- **Qué se entrega.** El circuito de lectura con su bandeja de revisión, el banco de documentos de prueba (inventados hasta la puerta L2, D-011) con su resultado esperado y el informe de acierto.
- **Cuánto tarda.** 2 a 4 semanas (hipótesis).
- **Cómo se mide.** Acierto por campo frente al resultado esperado, como en el proceso de referencia (REF-SIN en docs/29), y porcentaje de documentos que pasan sin tocar. El umbral se firma antes de empezar.
- **Riesgo: medio.** Un dato mal leído que llega a la contabilidad. Por eso los cálculos y comprobaciones son código y lo dudoso va a revisión. Datos personales de terceros (proveedores, clientes): encargo de tratamiento.
- **De dónde sale.** El competidor vende «Facturas» (lectura con IA y subida a Holded) y «Lectura IA» ([00-analisis-competidor.md](../00-analisis-competidor.md), §2); el ejemplo de asesorías de la web nueva (`web/varios/MAPA.md`, «Sectores»). Si un cliente quiere el programa entero, es el de la familia [Empresas y autónomos](../empresas-y-autonomos/README.md).

## 3. Asistente interno con vuestra documentación

- **Qué es.** Un asistente que responde a la plantilla con lo que dicen los documentos de la empresa (procedimientos, manuales, condiciones, contratos tipo) y **cita de dónde lo saca**. Si no lo encuentra, lo dice.
- **Para quién.** Equipos que pierden tiempo buscando en carpetas o preguntando al compañero que lo sabe: atención al cliente, administración, personal nuevo.
- **Qué se entrega.** El asistente con los documentos cargados y ordenados, un banco de preguntas con su respuesta esperada y su fuente, y una guía de uso de una página.
- **Cuánto tarda.** 2 a 4 semanas (hipótesis); depende de lo ordenados que estén los documentos.
- **Cómo se mide.** Respuestas con cita que existe y es la correcta, y preguntas sin resultado (la métrica de P04 en docs/29). Se mide sobre el banco de preguntas antes de darlo a la plantilla.
- **Riesgo: medio.** Que invente una respuesta o cite mal: por eso cita siempre y se prueba antes. Que alguien vea un documento que no debe: los permisos de la carpeta se respetan y se prueban. Si los documentos tienen datos personales, encargo de tratamiento.
- **De dónde sale.** El cerebro y el motor de conocimiento de Esclusa ([docs/04](../../docs/04-motor-de-conocimiento.md), [docs/11](../../docs/11-cerebro-en-claude.md)): es lo que hemos hecho para nosotros.

## 4. Asistente de atención a vuestros clientes

- **Qué es.** Un asistente en la web o en la mensajería que contesta preguntas repetidas (horarios, precios publicados, estado de un pedido, reservas) y pasa a una persona lo que no sabe o lo que el cliente pide.
- **Para quién.** Negocios con muchas preguntas iguales: restaurantes (reservas y preguntas frecuentes), tiendas en línea (pedidos y devoluciones), clínicas (citas). Del estudio de Álvaro.
- **Qué se entrega.** El asistente con lo que puede y no puede contestar por escrito, el banco de preguntas de prueba (también las que intentan sacarle lo que no debe), el aviso de que se habla con una IA y el paso a una persona, y un informe semanal de lo que no supo contestar durante el primer mes.
- **Cuánto tarda.** 3 a 6 semanas (hipótesis), incluido un periodo en el que una persona revisa las respuestas.
- **Cómo se mide.** Preguntas resueltas sin persona frente a las pasadas a una persona, respuestas incorrectas en una muestra revisada (objetivo cero en precios, plazos y condiciones) y ataques de prueba que pasan (P20, objetivo 0).
- **Riesgo: alto.** Habla en nombre del cliente con sus clientes. Transparencia: quien conversa con una IA tiene que saberlo (art. 50 del Reglamento de IA, aplicable desde el 2 de agosto de 2026 según el [Marco legal](../../docs/fuentes/Marco_Integral_Legal_Ciberseguridad_IA_Espana_UE_2026-11-16.md); lo confirma el abogado). Si el cliente está obligado por la Ley 10/2025 de atención a la clientela, tiene que poder pedir una persona también en un bot (pregunta 5 de docs/21; a quién obliga lo dice el abogado). Nunca contesta sobre salud, coberturas, importes que no estén publicados ni reclamaciones: los pasa a una persona. Con voz (como la «Recepcionista» del competidor) el riesgo sube por la grabación.
- **De dónde sale.** Estudio de Álvaro; el complemento [Recepcionista](../complementos-ia/recepcionista/README.md); la [forma de trabajar](../../knowledge/identidad/forma-de-trabajar.md) §4 (decimos qué hace la IA, art. 50).

**Agentes.** Un agente que además de contestar **actúa** dentro de un proceso del cliente (abre un expediente, prepara un parte, propone una respuesta para aprobar) no es un trabajo a medida: es un piloto de la consultoría por fases, con métrica firmada y pago 50/50 ([docs/00](../../docs/00-negocio.md)).

## 5. Paneles y cuadros de mando

- **Qué es.** Una página que junta las cifras que la dirección mira cada semana (ventas, citas, cobros pendientes, plazos) desde las fuentes del cliente, con cada cifra explicada: qué cuenta, de dónde sale y cuándo se actualizó.
- **Para quién.** Dirección de una pyme que hoy junta las cifras a mano en hojas de cálculo.
- **Qué se entrega.** El panel (en la herramienta que ya tenga el cliente o como página propia), la ficha de cada indicador ([plantilla de KPI](../../knowledge/plantillas/ficha-kpi.md)) y las pruebas de los cálculos.
- **Cuánto tarda.** 1 a 3 semanas (hipótesis).
- **Cómo se mide.** Cifras del panel que cuadran con la fuente en una comprobación a mano (objetivo: todas) y horas al mes que deja de costar el informe manual (línea base declarada por el cliente).
- **Riesgo: medio.** Una cifra mal calculada lleva a una mala decisión: los cálculos son código con prueba, nunca la IA. El panel no puede enseñar a quien no debe datos de otra persona: acceso con usuario.
- **De dónde sale.** La [oficina](../../oficina/README.md) y su auditoría ([docs/25](../../docs/25-portal-interno.md): la pantalla de inicio responde en 10 segundos a qué espera mi OK); el panel previsto en docs/22 (S10); la plantilla de ficha de KPI.

## 6. Calculadoras y herramientas pequeñas

- **Qué es.** Una página que hace un cálculo que el cliente repite: precio y margen, cuota de un tratamiento financiado, plazo de un trámite, presupuesto orientativo. Funciona sola, sin servidor ni datos guardados.
- **Para quién.** Quien hace el mismo cálculo a mano o en una hoja que solo entiende una persona. También como herramienta gratis en la web del cliente para atraer contactos.
- **Qué se entrega.** La calculadora, sus pruebas con casos resueltos a mano y una nota con las fórmulas y su origen.
- **Cuánto tarda.** 2 a 5 días (hipótesis).
- **Cómo se mide.** Casos de prueba que coinciden con el cálculo hecho a mano (todos) y, si está en la web, uso al mes.
- **Riesgo: bajo.** Una fórmula mal puesta: por eso cada una tiene su prueba y su fuente. Si el cálculo es fiscal o legal (un impuesto, un plazo legal), lo revisa el asesor o el abogado del cliente.
- **De dónde sale.** El competidor ofrece calculadoras gratis para captar (precio y margen, objetivo de ventas; [00-analisis-competidor.md](../00-analisis-competidor.md), §1).

## 7. Webs pequeñas

- **Qué es.** Una web de pocas páginas, estática y rápida, que el cliente puede alojar donde quiera: quiénes son, qué hacen, cómo contactar y sus textos legales.
- **Para quién.** Negocios sin web o con una que no pueden mantener.
- **Qué se entrega.** La web con modo claro y oscuro, comprobada con teclado, contraste y en móvil; los textos escritos con el cliente; y un documento de cómo cambiar un texto o una foto.
- **Cuánto tarda.** 2 a 4 semanas (hipótesis), casi todo esperando textos y fotos del cliente.
- **Cómo se mide.** Comprobaciones de accesibilidad sin avisos, carga en menos de un segundo con red lenta (lo que se midió en `web/varios/`, W4) y contactos que llegan por la web al mes.
- **Riesgo: medio.** Los textos legales (aviso legal, privacidad, cookies) los revisa un abogado: los dejamos en borrador marcado, como en nuestra web. Nada inventado: ni clientes, ni testimonios, ni sellos. Formularios que no recogen más datos de los necesarios.
- **De dónde sale.** `web/varios/` (W1 a W5 de la noche del 9 al 10/12) y `site/`.

## 8. Documentos y presentaciones

- **Qué es.** Un documento o una presentación bien escrito y bien maquetado: una propuesta, un manual de un procedimiento, una presentación para un consejo o una feria, una plantilla que la empresa reutiliza.
- **Para quién.** Quien necesita una pieza cuidada y no tiene a nadie que la haga.
- **Qué se entrega.** El documento o la presentación en el formato que pida el cliente y, si se va a repetir, la plantilla.
- **Cuánto tarda.** 2 a 10 días (hipótesis).
- **Cómo se mide.** Rondas de cambios hasta la aceptación y, si es plantilla, cuántas veces se reutiliza.
- **Riesgo: bajo.** Cifras o afirmaciones sin fuente: cada cifra dice de dónde sale ([voz](../../knowledge/identidad/voz.md), regla 4). No hacemos contratos ni textos legales definitivos: solo borradores para su abogado.
- **De dónde sale.** Las [plantillas](../../knowledge/plantillas/README.md) y la lista de entregables por fase de [docs/23](../../docs/23-plan-maestro.md) §3.

## 9. Formación en IA para la plantilla

- **Qué es.** Formación para que quien usa la IA en la empresa sepa qué hace y qué no, qué datos no se meten y cuándo hay que revisar. Por perfiles, con ejercicios sobre un trabajo real del equipo.
- **Para quién.** Cualquier empresa cuyo personal usa IA. El art. 4 del Reglamento de IA pide alfabetización en IA del personal, aplicable desde el 2 de febrero de 2025 según el [Marco legal](../../docs/fuentes/Marco_Integral_Legal_Ciberseguridad_IA_Espana_UE_2026-11-16.md) (se cita en su redacción vigente; lo confirma el abogado).
- **Qué se entrega.** Mapa de quién usa IA y para qué, contenidos por perfil, la sesión o sesiones, el material y el **registro de quién se ha formado y cuándo** (la evidencia), siguiendo el [programa de alfabetización](../../claude/habilidades/alfabetizacion-ia.md).
- **Cuánto tarda.** 1 a 2 semanas de preparación y la sesión (hipótesis).
- **Cómo se mide.** Asistencia registrada, una prueba corta antes y después, y a los dos meses qué usos nuevos ha adoptado el equipo y si ha habido incidentes con datos.
- **Riesgo: bajo.** Prometer cumplimiento: no lo certificamos; preparamos el programa y la evidencia. Que se quede en una charla: por eso los ejercicios van sobre un trabajo real.
- **De dónde sale.** [docs/00](../../docs/00-negocio.md) (entrada adicional), docs/23 §3 (manual de uso y formación del art. 4 en Construir) y los «talleres para equipos» del competidor (revisan cómo trabaja el equipo, adaptan el taller y el equipo practica con un proceso suyo; [00-analisis-competidor.md](../00-analisis-competidor.md), §1). En la web nueva ya aparece como una de las cuatro maneras de contratar.

## 10. Puesta en marcha de la IA de empresa

- **Qué es.** Dejar lista la herramienta de IA que la empresa va a dar a su plantilla (Claude, ChatGPT o Copilot en su versión de empresa): política de uso, espacios por equipo con sus instrucciones y documentos, permisos, y qué no se mete nunca.
- **Para quién.** Empresas que van a contratar o acaban de contratar una de esas herramientas y no quieren que cada uno la use a su manera.
- **Qué se entrega.** La política de uso de IA adaptada (borrador para su abogado), la configuración de los espacios de trabajo, las instrucciones de cada uno y una guía corta por perfil. Se combina bien con la formación (9).
- **Cuánto tarda.** 1 a 2 semanas (hipótesis).
- **Cómo se mide.** Personas que la usan cada semana al mes de empezar y usos fuera de la política detectados (objetivo cero con datos personales de clientes).
- **Riesgo: medio.** Datos de clientes que el personal mete en la herramienta: la política y la configuración lo limitan, la formación lo explica. Las condiciones del proveedor (dónde guarda los datos y si entrena con ellos) se leen con fuente para cada caso, no de memoria.
- **De dónde sale.** La [política interna de uso de IA](../../governance/legal/borradores/06-politica-uso-ia.md) (P19) y la carpeta [claude/](../../claude/) con las instrucciones y habilidades de nuestro propio espacio de trabajo.
