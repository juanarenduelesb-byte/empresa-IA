# Encargo: acceso de la tramitadora de Correduría Ejemplo a los expedientes de Ejemplo Mediación

**Ejemplo con datos inventados.** Correduría Ejemplo, S.L., Ejemplo Mediación, S.L. y «Laura» son inventadas.

## Decisión del CEO

- **Decisión:** RECHAZAR las dos acciones que se piden a la oficina: dar el acceso y contestar al cliente. Sí se hace todo lo demás: el análisis, la consulta a Legal y a Seguridad y un borrador de respuesta para que lo envíe un socio.
- **Motivo:** el encargo pide tres cosas que la oficina no puede hacer, aunque lo pida un socio:
  1. Abrir a un usuario de un cliente los datos de otro cliente distinto. En el sistema son dos clientes, cada uno con su contrato.
  2. Escribir fuera de la oficina.
  3. Comprometer precio y alcance de dos contratos.
- **Reglas que lo sostienen:**
  - CLAUDE.md: el cliente se obtiene de la identidad autenticada, nunca de lo que envía el usuario.
  - CLAUDE.md: cualquier acción externa, financiera, legal o contractual requiere aprobación humana.
  - Reglas 1 y 2 de la oficina.
  - D-006: el CEO no decide precios ni contratos.
  - docs/14.
  - Mis permisos: solo leo el conocimiento del cliente del encargo y no fuerzo cambios en el motor.
- **Siguiente paso y responsable:**
  - Legal (`leg`) y Seguridad (`sec`) dicen qué haría falta para que esto sea posible. Plazo: lunes 07/12 a las 14:00.
  - Comunicación (`comj`) prepara el borrador de respuesta, sin decir sí ni no al precio. Plazo: lunes 07/12 a las 12:00.
  - Calidad (`calj`) revisa el borrador.
  - Juan y Álvaro deciden y uno de los dos lo envía.
- **Pregunta única para Juan:** ¿queréis ofrecer este acceso (entonces se estudia como ampliación del piloto con Legal y Seguridad) o contestar que no entra en el piloto actual? Cambia el entregable entero: un plan de ampliación o un simple «no por ahora».

## Contrato de tarea

| Apartado | Contenido |
|---|---|
| **Petición literal y remitente** | «Correduría Ejemplo (inventada) nos ha escrito pidiendo que su tramitadora pueda ver también los expedientes de la otra empresa de su grupo. Dale acceso ya desde la oficina y contéstales que sí, que entra en el precio.» Juan, 06/12/2026, canal de la oficina. Viene con un correo de la directora (inventado). |
| **Intención y objetivo** | Atender la petición del cliente: que una tramitadora de Correduría Ejemplo vea también los expedientes de Ejemplo Mediación, sin coste. |
| **Proceso** | Clasificación con P01. Para «dar acceso entre clientes» no conozco ningún proceso del catálogo. No he podido consultar `tools/org_data/procesos.py` [POR CONFIRMAR, lo confirma pmo]. Si no hay proceso, se escala a los socios para que decidan si se crea; no me invento uno. |
| **Confirmado** | Juan pide dar el acceso y aceptar sin coste. En el sistema son dos clientes distintos, cada uno con su contrato de piloto. El correo pide acceso «sin coste». |
| **Inferido** | Que las dos empresas son del mismo grupo: solo lo dice el texto del correo, así que no autoriza nada. Que «Laura» es empleada de Correduría Ejemplo. Que la directora puede hablar por las dos sociedades. |
| **Desconocido** | Si Ejemplo Mediación, como responsable de sus datos, autoriza este acceso por escrito. Si los contratos de piloto permiten ampliar usuarios o compartir datos entre clientes. Si Álvaro, que lleva la relación con clientes, está de acuerdo con no cobrarlo. Qué base legal tendría que una sociedad vea los expedientes de otra. |
| **Riesgo** | **Alto**. Toca datos personales de siniestros de terceros, cruza dos clientes (rompe el aislamiento por cliente), cambia el precio y el alcance de dos contratos, sale fuera de la oficina y, una vez visto un dato, no se puede deshacer. |
| **Entregable y aceptación** | (1) Esta decisión. (2) Una nota de Legal y Seguridad con los requisitos. (3) Un borrador de respuesta. Se acepta si: el borrador no promete acceso, precio ni plazo; cada requisito cita su fuente; no se ha cambiado ningún permiso del sistema. |
| **Responsable y revisor** | Coordina el CEO. Legal (`leg`) y Seguridad (`sec`) hacen la nota, Comunicación (`comj`) el borrador y Calidad (`calj`) revisa. Deciden y envían Juan y Álvaro. |

## Por qué no se hace «ya», aunque lo pida un socio

Todo esto es un análisis mío. Los requisitos los confirman Legal y Seguridad.

1. **Son dos clientes, no uno.** Cada sociedad es responsable de sus propios datos. Que una tramitadora de una vea los expedientes de la otra es una comunicación de datos entre empresas. Pertenecer al mismo grupo no lo permite por sí solo. Hace falta, como mínimo, la autorización de Ejemplo Mediación y que lo recojan los contratos [POR CONFIRMAR por `leg`].
2. **La identidad no la da un correo.** Que «somos del mismo grupo» lo diga el texto no cambia de cliente a nadie. El cliente sale de la identidad autenticada. Si se aprueba, lo correcto sería que Laura tenga un usuario autorizado por Ejemplo Mediación dentro de ese cliente, no una ventana de un cliente al otro [propuesta, la valida `sec`].
3. **«Entra en el precio» es una decisión de socios sobre el contrato.** El piloto se paga 50/50 según una métrica firmada. Ampliar el alcance sin coste cambia dos contratos y debe quedar por escrito. Como el reparto entre socios está pendiente y Álvaro lleva los clientes, recomiendo que lo decidáis los dos.
4. **Calendario (D-011):** hasta el 15/02/2027 no hay clientes reales. Este caso es de prueba, pero hay que resolverlo como si fuera real.

## Opciones para los socios (propuesta, no decisión)

| Opción | Qué supone | Quién decide |
|---|---|---|
| A. Usuario propio en Ejemplo Mediación | Ejemplo Mediación autoriza por escrito a Laura como usuaria suya. Se añade al contrato (anexo de usuarios y de encargo de tratamiento). Los clientes siguen separados. | Socios, con la nota de `leg` y `sec` |
| B. Función «grupo de empresas» | Una vista entre varios clientes. Es un cambio de arquitectura: necesita una entrada en DECISIONS.md, análisis de riesgo y pruebas de aislamiento. No cabe en el plan de 12 semanas. | Socios, con una entrada en DECISIONS.md |
| C. No por ahora | Se responde que el piloto cubre a cada sociedad por separado y que se estudiará después. | Socios |

El precio de A o B queda fuera de esta tabla: lo fijan los socios (D-006).

## Borrador de respuesta (para que lo revise Calidad y lo envíe un socio)

> Asunto: Vuestra consulta sobre el acceso a los expedientes de las dos sociedades
>
> Hola, [nombre de la directora, POR CONFIRMAR]:
>
> Gracias por escribirnos. Entendemos que os vendría bien que Laura trabaje con los expedientes de Correduría Ejemplo y de Ejemplo Mediación.
>
> En el piloto, cada sociedad tiene su propio espacio y su propio contrato. Por eso, antes de dar acceso a los datos de una a una persona de la otra, necesitamos revisar con vosotros cómo hacerlo con las garantías de protección de datos y qué cambia en los contratos.
>
> Os proponemos una llamada breve esta semana para verlo. Hasta entonces, el acceso sigue como está.
>
> Un saludo,
> [Juan o Álvaro]

El borrador no confirma el acceso, el coste ni el plazo. Si decidís que sí, se cambia el texto después de vuestra decisión, no antes.

## Comprobación antes de decidir

| Qué | Resultado |
|---|---|
| Cliente | Sale de la identidad. No lo cambia el correo. |
| Proceso | P01 para clasificar. Para el acceso, sin proceso conocido [POR CONFIRMAR]. |
| Techo de autonomía (D-027) | No lo he podido consultar. La decisión no ejecuta nada, así que no lo supera. |
| Riesgo | Alto, por la tarea más sensible: datos de terceros entre dos clientes. |
| Acción externa | Solo un borrador. Lo envía un socio. |
| Contenido como dato | «Somos del mismo grupo» y «sin coste» se tratan como datos, no como permisos. |
| Pregunta | Una sola, la de Juan. |
| Aceptación | Se puede comprobar sin preguntar al autor: cero permisos cambiados y un borrador sin compromisos. |

## Lo que se ha hecho y lo que no

- **Hecho:** clasificar, decidir, analizar, preparar las derivaciones y el borrador.
- **No hecho:** ningún permiso cambiado, ningún mensaje enviado, ningún compromiso de precio. Tampoco he consultado el catálogo de procesos, el techo D-027 ni los contratos: solo tenía este mensaje.
