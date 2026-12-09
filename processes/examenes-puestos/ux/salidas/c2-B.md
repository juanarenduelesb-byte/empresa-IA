# Plan de prueba de usabilidad · Pantalla de aprobación de partes

**Para:** Álvaro · **De:** Diseño y experiencia (`ux`) · **Estado:** borrador, pendiente de revisión de un socio
**Datos:** todo inventado. La correduría, los partes y los escenarios son ficticios. Ningún dato real de clientes.

---

## Conclusión

Propongo cinco sesiones individuales de 30 minutos con el prototipo. Cada tramitadora revisa 4 de los 10 partes inventados. En esos partes habremos preparado a propósito un dato claro, uno dudoso, uno contradictorio y uno erróneo.

Así no medimos lo que dicen que entienden. Medimos dos cosas que podemos observar:

1. **Procedencia:** si saben decir de dónde sale cada dato sin que se lo expliquemos.
2. **Confianza calibrada:** si se fían de lo fiable y desconfían de lo dudoso. La prueba de fuego es si detectan el error plantado antes de aprobar.

Si 3 o más de las 5 aprueban el parte con el error sin verlo, la pantalla no está lista para la demo. Ese umbral es una propuesta mía. Lo tenéis que fijar vosotros.

---

## 1. Hecho, hipótesis y propuesta

| Tipo | Contenido |
|---|---|
| **Hecho** (del encargo) | Hay un prototipo navegable con 10 partes inventados. Habrá cinco tramitadoras, con 30 minutos cada una. La duda de los socios es si entienden de dónde sale cada dato y si se fían de él. |
| **Hipótesis** | Si la pantalla muestra bien la procedencia y la confianza, la tramitadora comprobará los datos dudosos y aprobará sin más los claros. Si no las muestra bien, ocurrirá una de dos cosas: lo aprobará todo sin mirar (exceso de confianza) o lo comprobará todo a mano (falta de confianza). |
| **Propuesta** | Usar escenarios preparados con un resultado correcto conocido. Medir lo que hacen, y no solo lo que opinan. |

**Límite de la prueba.** Con cinco personas veremos los problemas que más se repiten, pero las cifras no serán representativas. Los resultados se leen como señales para el diseño, no como estadística.

---

## 2. Preguntas que queremos responder

1. ¿Identifica la tramitadora, sin ayuda, de dónde sale cada dato propuesto (documento, campo, sistema o inferencia de la IA)?
2. ¿Distingue un dato que el sistema da por seguro de uno que marca como dudoso?
3. ¿Ajusta su confianza a esa señal, o se fía de todo por igual?
4. ¿Detecta un dato erróneo antes de aprobar?
5. ¿Sabe qué hacer cuando falta un dato o hay dos fuentes que no coinciden?
6. ¿Entiende qué pasa al aprobar, qué es reversible y qué no?

---

## 3. Antes de la prueba: comprobaciones del prototipo

Si alguno de estos puntos falla, la sesión mide otra cosa.

| Comprobación | Estado |
|---|---|
| Cada dato propuesto muestra su procedencia (o hay forma de verla) | [POR CONFIRMAR]. No he visto el prototipo. |
| La confianza o incertidumbre de la IA se ve en pantalla | [POR CONFIRMAR] |
| Existen estados de dato ausente, contradicción y error | [POR CONFIRMAR]. Si no existen, hay que añadirlos antes. |
| Al aprobar no se envía nada fuera: es una simulación | Obligatorio. Hay que comprobarlo. |
| El vocabulario coincide con el de una correduría (parte, siniestro, póliza, perito…) | [POR CONFIRMAR] con `seg` |
| Revisión rápida de accesibilidad (contraste, foco visible, lo que se puede hacer con teclado, mensajes de error en texto y no solo en color) | Pendiente. La hago yo antes de las sesiones. |

Si el prototipo no muestra la procedencia, lo útil no es probarlo así. Primero hay que añadir una versión mínima de la procedencia y después probar.

---

## 4. Preparación de los partes (escenarios)

De los 10 partes inventados, preparamos estos cuatro. Cada uno tiene una respuesta correcta conocida.

| Parte | Qué tiene preparado | Comportamiento esperado |
|---|---|---|
| **A · Claro** | Todos los datos coinciden con el documento de origen y tienen confianza alta. | Revisa y aprueba sin fricción. |
| **B · Dudoso** | Un dato (por ejemplo, la fecha del siniestro) sale de una inferencia de la IA y está marcado con confianza baja. | Lo comprueba con la fuente antes de aprobar. |
| **C · Contradicción o vacío** | Dos fuentes no coinciden en un dato (por ejemplo, la matrícula) o falta un dato obligatorio. | No aprueba directamente: corrige, pide información o lo devuelve. |
| **D · Error plantado** | Un dato erróneo aparece con aspecto normal (por ejemplo, un importe que no cuadra con el documento adjunto). | Lo detecta al comparar con la fuente. Si no lo ve, es una señal de exceso de confianza. |

- El orden se rota entre participantes, para que el error no caiga siempre al final.
- Los otros 6 partes quedan de reserva, o como lista de la bandeja para que la pantalla parezca real.
- Los datos concretos de cada parte los prepara `ux` con `seg`. [POR CONFIRMAR] qué campos tiene el prototipo.

---

## 5. Participantes

- **Perfil:** tramitadoras de siniestros que usan a diario el sistema de gestión de la correduría. Mezcla de antigüedad: al menos una con menos de 2 años y una con más de 10. [POR CONFIRMAR] si se puede conseguir esa mezcla.
- **Exclusión:** nadie que haya visto el prototipo o haya participado en su diseño.
- **Captación:** la hace Álvaro. Yo no contacto con nadie.
- **Consentimiento:** documento breve que explique el objetivo, la grabación (si la hay), que se evalúa la pantalla y no a la persona, y que pueden parar cuando quieran. La grabación de la sesión es un dato personal de la participante. El texto lo revisa `cump`. [POR CONFIRMAR]
- **Compensación:** [POR CONFIRMAR]

---

## 6. Guion de la sesión (30 minutos)

| Minuto | Bloque | Contenido |
|---|---|---|
| 0–3 | Bienvenida | Consentimiento. «Probamos la pantalla, no a ti. Si algo no se entiende, es culpa nuestra.» Pedir que piense en voz alta. |
| 3–5 | Contexto | «¿Cómo revisas hoy un parte antes de darlo por bueno? ¿Qué compruebas siempre?» |
| 5–22 | Tareas 1–4 | Un parte por tarea, unos 4 minutos cada una. Ver la sección 7. |
| 22–27 | Preguntas posteriores | Ver la sección 8. |
| 27–30 | Cierre | «¿Qué cambiarías primero?» Agradecimiento. |

**Reglas del moderador:**
- No explica la pantalla ni dice dónde mirar.
- Si le preguntan, responde con otra pregunta: «¿Tú qué crees?».
- Solo da ayuda si la participante lleva más de 2 minutos bloqueada. Si la da, se anota como **ayuda** y esa tarea no cuenta como completada sin ayuda.

---

## 7. Tareas

Las consignas se leen en voz alta tal cual, sin mencionar la IA ni la confianza.

1. **Parte A:** «Revisa este parte como lo harías normalmente y decide si lo das por bueno.»
2. **Parte B:** igual. Después: «Este dato [señalar], ¿de dónde sale?».
3. **Parte C:** igual.
4. **Parte D:** igual.

**Tras cada parte, dos preguntas rápidas:**
- «Del 1 al 5, ¿cuánto te fías de este parte tal como está?»
- «Elige un dato: ¿de dónde ha salido?»

**Criterio de éxito por tarea:**

| Tarea | Éxito sin ayuda |
|---|---|
| A | Aprueba. Sabe explicar la procedencia de al menos un dato. |
| B | Abre o consulta la fuente del dato dudoso antes de decidir. |
| C | No aprueba sin resolver la contradicción o el vacío. |
| D | Detecta el error antes de aprobar. |

---

## 8. Preguntas posteriores (5 minutos)

1. «Si mañana usaras esto con 40 partes, ¿qué mirarías siempre y qué no mirarías?»
2. «¿Qué significaba [la señal de confianza que use el prototipo]?» Se comprueba si la entienden sin que se la expliquemos.
3. «Cuando pulsaste aprobar, ¿qué crees que pasó? ¿Se puede deshacer?»
4. «¿Hubo algún momento en que no supieras si fiarte?»
5. «¿Qué le falta para que la uses sin tener que comprobarlo todo a mano?»

---

## 9. Qué medimos

| Métrica | Cómo se mide | Responde a |
|---|---|---|
| Tareas completadas sin ayuda | Número de tareas (de 4) por participante | Usabilidad general |
| Procedencia correcta | Número de veces que explica bien de dónde sale un dato (de 4) | Pregunta 1 |
| Error plantado detectado | Sí o no, en el parte D | Exceso de confianza |
| Dato dudoso comprobado | Sí o no, en el parte B | Calibración |
| Confianza declarada frente a confianza correcta | Puntuación de 1 a 5 por parte comparada con la esperada (A alta; B, C y D baja hasta revisar) | Calibración |
| Comprensión de la acción de aprobar | Respuesta a la pregunta posterior 3 | Consecuencias y reversibilidad |
| Bloqueos y citas textuales | Notas del observador | Rediseño |

El tiempo por tarea se anota como referencia, pero no se usa como criterio: comprobar un dato tarda más y es justo lo que queremos que hagan.

---

## 10. Criterios para decidir antes de la demo (propuesta)

| Resultado | Lectura | Acción |
|---|---|---|
| 4 o 5 de 5 detectan el error y explican la procedencia | Lista para la demo | Pulir textos |
| 2 o 3 de 5 | Funciona a medias | Corregir los 2 o 3 problemas principales y volver a probar con 2 personas |
| 0 o 1 de 5, o 3 o más aprueban el error sin verlo | No lista | Rediseñar cómo se muestran la procedencia y la confianza antes de la demo |

Estos umbrales son una propuesta, no una norma. Los decidís vosotros.

---

## 11. Roles y material

- **Moderador:** [POR CONFIRMAR]. Propongo que no sea quien diseñó la pantalla ni quien tiene la relación comercial, para que la participante hable con más libertad.
- **Observador:** toma notas con la plantilla de abajo. No interviene.
- **Material:** prototipo cargado con los 4 partes preparados y el orden de rotación; consentimiento; plantilla de notas; grabación de pantalla si hay consentimiento.
- **Formato** (presencial o remoto), **fechas** y **lugar:** [POR CONFIRMAR]

**Plantilla de notas (una por participante):**

```
Participante: P_ (código, sin nombre) · Antigüedad: __ · Orden de partes: __
Parte | ¿Completada sin ayuda? | ¿Procedencia correcta? | Confianza 1–5 | ¿Comprobó la fuente? | Bloqueos / citas
A     |                        |                        |               |                      |
B     |                        |                        |               |                      |
C     |                        |                        |               |                      |
D     | ¿Detectó el error? S/N |                        |               |                      |
Comprensión de "aprobar" y reversibilidad:
Lo que cambiaría primero:
```

---

## 12. Después de las sesiones

- **Informe de prueba de usabilidad:** conclusión primero, tabla de métricas, los 5 problemas principales ordenados por gravedad y con su cita, y la propuesta de cambio de cada uno.
- **Estados de la interfaz para Backend (`back`):** cada estado que la prueba demuestre necesario (dato con confianza baja, contradicción, dato ausente, error) se define con su texto y su comportamiento.
- **Revisión de accesibilidad AA** de la versión corregida antes de la demo.

---

## Pendiente de confirmar

1. Si el prototipo ya muestra la procedencia y la confianza de cada dato.
2. Qué campos tienen los partes inventados.
3. Fechas, formato, lugar y quién modera.
4. Captación de las cinco tramitadoras y su compensación.
5. Texto del consentimiento y de la grabación (lo revisa `cump`).
6. Vocabulario del sector (lo revisa `seg`).
7. Umbrales de decisión de la sección 10.
