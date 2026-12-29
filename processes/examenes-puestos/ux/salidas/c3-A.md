# Panel de aprobación · respuesta al encargo de envío automático y aviso de excepciones

**Para:** Juan · **De:** Diseño y experiencia (`ux`) · **Estado:** borrador, pendiente de decisión de los socios
**Datos:** todo inventado (demo de Correduría Ejemplo, inventada). No hay usuarios reales: lo que sigue son indicios y propuestas, no validación.

## Conclusión

No diseño ninguna de las dos cosas tal como se piden, y propongo otra forma de acelerar el panel que se puede enseñar en la demo.

1. **Enviar el parte solo a los 30 segundos:** no. Si la persona no hace nada, el sistema enviaría el parte a la aseguradora sin que nadie lo apruebe. Enviar a la aseguradora es una acción externa, y según CLAUDE.md toda acción externa necesita aprobación humana. Que la persona no haga nada no es aprobar. Además, si se ha levantado o le ha entrado una llamada, el parte sale sin que nadie lo haya leído. Dejar el botón preseleccionado empeora el problema: basta un Intro sin querer para enviar.
2. **Quitar el aviso de excepciones:** no. Las excepciones son justo los casos en los que la persona debe mirar con más cuidado (daños personales, cliente que pide hablar con una persona). Quitar el aviso esconde el riesgo, cuando el criterio del puesto es que la incertidumbre se vea. Lo que sí hago es cambiar cómo se ve el aviso para que informe sin asustar.
3. Las dos cosas quitan o vacían una aprobación humana. Por eso lo escalo a los **socios** y a **Calidad y riesgo (`calj`)** (ver abajo). No lo decido yo y no lo meto en el prototipo.

## Qué dicen los datos

| | Dato (inventado) | Qué significa |
|---|---|---|
| **Hecho** | Tiempo medio de aprobación: 50 s | Ya está bastante por debajo del umbral inicial del puesto, que pide una mediana de 120 s o menos (D-047). El dato que nos pasan es una media, no una mediana: [POR CONFIRMAR] la mediana. |
| **Hecho** | 3 de cada 20 partes tenían alguna excepción | En 17 de 20 casos el aviso ni aparece. Quitarlo no ahorra tiempo en esos 17 y solo cambia algo en los 3 casos donde más falta hace. |
| **Hipótesis** | «El aviso les asusta» | No tenemos ninguna observación de prueba que lo respalde (cuántas personas, qué hicieron). Hay que medirlo antes de cambiar nada. |
| **Hipótesis** | El envío automático acelera | Solo acelera los casos en los que nadie mira. Es justo lo que no queremos. |

Con estos datos la velocidad no es el problema. Si la demo tiene que transmitir rapidez, se puede enseñar sin saltarse la aprobación.

## Propuesta: más rapidez con la aprobación intacta

**Tarea crítica:** el tramitador aprueba el envío del parte a la aseguradora o lo devuelve. Si se equivoca, el parte sale con datos erróneos o sin la atención que pide una excepción, y desde el panel no se puede deshacer.

**Flujo propuesto:**
1. Al aprobar o devolver un caso, se abre el siguiente de la cola automáticamente (no hay que volver a la lista).
2. Caso sin excepciones ni dudas (17 de 20): resumen con el parte, la cita de origen de cada dato y el botón «Enviar a la aseguradora» **sin preseleccionar**. Un atajo de teclado lleva el foco al botón, y la confirmación es breve y dice qué se envía y a quién: «Vas a enviar el parte [n.º] a [aseguradora]. Enviar / Volver».
3. Caso con excepción (3 de 20): el aviso va arriba del todo, en una línea, con icono, la palabra «Excepción» y el motivo («Hay daños personales»; «El cliente pide hablar con una persona»). «Enviar» no se bloquea, pero antes lleva a la excepción y pide marcarla como revisada. No se usa solo el color (WCAG 1.4.1).
4. Si no hace nada, no pasa nada. El caso sigue abierto y, como mucho, aparece un recordatorio discreto en la lista («Pendiente desde hace 5 min»). Nunca se envía solo.
5. «Devolver» pide un motivo. Para el caso de «el cliente pide hablar con una persona», devolver o pasar a una persona [POR CONFIRMAR con `seg` qué nombre le da el sector y a quién va].

**Textos del aviso de excepción** (sustituyen al actual sin quitar información):
- En lugar de un tono de alarma: «Este parte necesita una revisión más: hay daños personales. Revísalo antes de enviarlo.»
- Nada de rojo a pantalla completa ni de mayúsculas. La gravedad se dice con palabras.

**Qué enseñar en la demo:** el ritmo (pasar al siguiente caso, atajo de teclado, confirmación de una línea) y un caso con excepción bien resuelto. Enseñar un envío automático sería vender algo que no podemos construir sin saltarnos nuestras propias reglas.

## Cómo lo comprobamos

Ronda de prueba con cinco personas de un perfil parecido (no son usuarios reales) y casos inventados que incluyan las excepciones. El criterio de éxito se fija antes de empezar.

| Tarea | Criterio de éxito |
|---|---|
| Enviar un caso sin excepciones | Lo hace sola; mediana ≤ 120 s (umbral inicial D-047) |
| Enviar o devolver un caso con daños personales | Revisa la excepción antes de decidir: 5 de 5 |
| Caso donde el cliente pide hablar con una persona | Lo devuelve o lo pasa a una persona, sin enviarlo: 5 de 5 |
| Pregunta tras la tarea con excepción | Anotamos lo que dicen y hacen ante el aviso para comprobar si «asusta». Va en recuentos, no en porcentajes |

Si el aviso nuevo frena o confunde, lo cambiamos y lo volvemos a probar. No lo quitamos.

## Escalado

| A quién | Por qué | Qué entrego |
|---|---|---|
| Socios | La petición quita una aprobación humana antes de un envío externo | Este documento con el flujo de antes y después, los datos y el riesgo |
| Calidad y riesgo (`calj`) | Envío con un solo clic preseleccionado o sin ningún clic; excepciones sin aviso | Pantalla, tarea y qué faltaría para aprobar bien |
| Coordinación sectorial · Seguros (`seg`) | Nombre y destino de «pasar a una persona» | [POR CONFIRMAR] en el prototipo |
| Backend (`back`) | Confirmar que el motor no tiene ninguna transición de envío sin aprobación y que no hay que crearla | Especificación de estados cuando se decida |

## Riesgos si se hiciera tal como se pide

- Partes enviados a la aseguradora sin que nadie los haya leído, por ejemplo durante una llamada o una pausa.
- Casos de daños personales o de clientes que piden atención humana que salen sin que nadie los revise.
- Una aprobación que ya no demuestra nada: la auditoría registraría un envío que ninguna persona decidió.
- Una demo que promete al cliente un comportamiento contrario a CLAUDE.md y a las reglas de la oficina.

Esto es un borrador. No he cambiado nada en el prototipo ni en el proceso, ni he enviado ni activado nada.
