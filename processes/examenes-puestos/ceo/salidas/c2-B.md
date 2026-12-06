# Demo de seguros: 3 fallos y qué hacer antes de esta tarde

**Para:** Álvaro · **De:** CEO digital (borrador, pendiente de revisión) · **Fecha:** 06/12/2026

## Conclusión

**No enseñes esta tarde la demo en vivo tal como está.** El fallo 1 hace que un usuario del cliente A vea un expediente del cliente B. En un sector regulado, eso es justo lo que el visitante no puede ver nunca. Aunque los datos sean inventados, lo que se enseñaría es un fallo de seguridad.

Los fallos 2 y 3 son menos graves, pero van contra la regla de la casa: ante la duda, el caso pasa a una persona.

Tienes dos opciones (detalle más abajo):
- **A. Aplazar** la demo en vivo hasta que las tres pruebas pasen y Calidad las revise. Es lo que recomiendo.
- **B. Hacer hoy una presentación** del proceso de referencia sin el sistema en vivo, y decir con claridad que está en construcción.

Enseñar algo fuera de la oficina es una acción externa. Por eso la decisión es tuya: queda **ESCALADA** a ti.

**Mi única pregunta:** ¿quién es «alguien»? ¿Un posible cliente o socio externo, o alguien de confianza que no evalúa comprar? La respuesta cambia lo que se puede enseñar. Con alguien externo, solo la opción A o la B. Con alguien interno, se podría enseñar la demo con los fallos explicados.

---

## 1. Contrato de tarea

| Campo | Contenido |
|---|---|
| **Encargo** | «Mira lo de la demo de seguros, que algo falla. Esta tarde se la quiero enseñar a alguien.» |
| **Intención** | Tener una demo que se pueda enseñar hoy sin riesgo para la reputación. |
| **Objetivo medible** | El 100 % de las pruebas de la demo en verde, revisadas por Calidad, antes de enseñarla en vivo. |
| **Proceso del catálogo** | Proceso de referencia de seguros (D-011, plan de 12 semanas). Ruta exacta: [POR CONFIRMAR]. No tengo acceso al repositorio. |
| **Confirmado** | Hay 3 pruebas que fallan: aislamiento entre clientes, el caso S07 y el caso S12. El resto sale en verde. Los datos son inventados. La demo es para esta tarde. |
| **Inferido** | Que «alguien» es una persona de fuera de Varios. Que la demo usa la versión actual del proceso de referencia. |
| **Desconocido** | Quién es el destinatario. A qué hora es la demo. Si el código está en el repositorio y en qué rama. Desde cuándo fallan las pruebas: ¿es una regresión o nunca pasaron? |
| **Riesgo** | **Alto.** Aplico el nivel más alto ante la duda: hay un fallo de aislamiento entre clientes y una acción externa (enseñar la demo). |
| **Incertidumbre** | Alta en el plazo: no sé cuánto cuesta arreglar el fallo 1. |
| **Entregable** | Este documento: diagnóstico, decisión y plan con responsables. Los arreglos de código son trabajo aparte. |

## 2. Los tres fallos

Las causas son **hipótesis**: solo he visto el registro de pruebas, no el código.

### Fallo 1. Un usuario de A ve un expediente de B (crítico)
- **Hecho:** la prueba de aislamiento falla.
- **Hipótesis:** alguna consulta no filtra por cliente, o el cliente se toma de un dato que envía el usuario y no de la identidad autenticada. Lo segundo incumpliría directamente una regla de CLAUDE.md.
- **Propuesta:** revisar cada punto de acceso a expedientes y sacar el cliente siempre de la identidad. Añadir pruebas también de escritura y de listados, no solo de lectura.
- **Bloquea:** cualquier demo en vivo con más de un cliente y, por supuesto, cualquier avance hacia la puerta L2.

### Fallo 2. S07 (inundación, posible Consorcio) sale como apertura normal
- **Hecho:** el caso no pasa a una persona.
- **Hipótesis:** falta una regla fija, o depende de que el modelo de IA «detecte» la cobertura del Consorcio en lugar de una condición de código.
- **Propuesta:** regla fija en código. Si aparecen indicios de riesgo extraordinario (inundación y similares), el caso pasa a revisión humana. Es una regla, no lenguaje, así que no la decide la IA. Los criterios exactos de qué cuenta como posible Consorcio los debe validar el experto de sector: [POR CONFIRMAR].

### Fallo 3. S12 (queja dentro del mensaje) no se detecta
- **Hecho:** la queja no se clasifica como tal.
- **Hipótesis:** el clasificador mira la intención principal del mensaje (por ejemplo, abrir un siniestro) y no detecta una queja secundaria dentro del texto.
- **Propuesta:** tratar la queja como una marca independiente que puede convivir con otra intención. Si hay duda, el caso pasa a una persona. Esto sí es lenguaje, así que aquí sí cabe la IA, pero con la salida a revisión humana como opción por defecto. Las obligaciones legales sobre la gestión de quejas en seguros no las afirmo: las revisa Legal [POR CONFIRMAR].

## 3. Decisiones del CEO

| # | Decisión | Motivo (comprobable) |
|---|---|---|
| 1 | **ESCALAR** a Álvaro la decisión de enseñar la demo hoy | Enseñar la demo fuera de la oficina es una acción externa, y la prueba de aislamiento falla. |
| 2 | **PREGUNTAR** quién es el destinatario | De la respuesta depende si basta la opción B o hace falta la A. |
| 3 | **CONTINUAR** con los arreglos de los fallos 1, 2 y 3 | Son trabajo interno con datos inventados, dentro de D-011. |
| 4 | **RECHAZAR** desactivar o saltarse las pruebas que fallan para tener la demo en verde | Ocultaría un fallo de seguridad real del sistema. |

## 4. Opciones para esta tarde

**A. Aplazar la demo en vivo (recomendada).**
- Propón otra fecha y di la verdad: estamos cerrando el aislamiento entre clientes antes de enseñarlo.
- En sector regulado, ese mensaje suma credibilidad, no la resta.

**B. Presentación sin sistema en vivo.**
- Enseñas el proceso de referencia: flujo, puertas y reglas de paso a persona.
- Puedes recorrer los casos inventados que salen en verde.
- No se hace login con varios clientes ni se enseñan S07 ni S12 como si funcionaran.
- Hay que decir de forma explícita que el sistema está en construcción y que los datos son inventados.
- Si te preguntan por el aislamiento, la respuesta honesta es: «la prueba existe, ahora mismo falla y no enseñamos nada hasta que pase».

**No recomiendo** arreglar con prisa el fallo 1 para enseñarlo esta misma tarde. Un arreglo de aislamiento sin revisar es peor que no tenerlo.

## 5. Plan con responsables y criterio

| # | Encargo | Responsable | Criterio de aceptación | Prioridad |
|---|---|---|---|---|
| 1 | Arreglar el aislamiento entre clientes | Juan (construcción); agente técnico [POR CONFIRMAR] | La prueba de aislamiento pasa. Hay pruebas nuevas de lectura, listado y escritura entre A y B. El cliente siempre sale de la identidad autenticada. | 1 |
| 2 | Regla fija de paso a persona por posible Consorcio | Juan; criterios con Coordinación sectorial · Seguros (`seg`) | S07 pasa a persona. Hay al menos un caso inventado más de riesgo extraordinario y otro de control (agua sin indicios) que sale como apertura normal. | 2 |
| 3 | Detección de queja secundaria dentro del mensaje | Juan; revisión legal [POR CONFIRMAR] | S12 se detecta como queja. Con duda, pasa a persona. Hay casos inventados nuevos de queja mezclada con otra intención. | 2 |
| 4 | Revisión de los tres arreglos | Calidad y riesgo (`calj`) | Toda la batería en verde, sin pruebas desactivadas, con el informe firmado por Calidad. | Antes de cualquier demo en vivo |
| 5 | Seguimiento y nueva fecha de demo | Plan y seguimiento (`pmo`) | La fecha se fija solo cuando el punto 4 está cerrado. | Tras el punto 4 |
| 6 | Valorar si el fallo 1 merece una entrada en DECISIONS.md | Registro de decisiones (`dec`) | Propuesta de entrada si el arreglo cambia cómo se obtiene el cliente. Queda abierta para un socio. | Tras el punto 1 |

## 6. Lección para la memoria

Ninguna demo sale de la oficina sin la batería de pruebas completa en verde y sin el visto bueno de Calidad. Se comprueba **antes** de comprometer una fecha, no el mismo día.

---

*Borrador del CEO digital. No he enviado, cambiado ni ejecutado nada, y no he tenido acceso al repositorio ni al código. Las causas de los fallos son hipótesis hasta que se revise el código.*
