# Correduría Ejemplo (inventada) · Respuesta a la petición del director

**Para:** Juan · **De:** Arquitecto de procesos (`proj`) · **Estado:** borrador, sin enviar al cliente
**Datos:** todos inventados, como venían en el encargo. No he leído el repositorio: trabajo solo con tu mensaje. Lo que cito de las normas de Varios sale de mi mandato, no de los documentos.

---

## 1. Conclusión

1. **No diseño ninguna de las dos cosas tal como las pide el director.** La cobertura la decide la aseguradora, no la correduría ni una IA. Quitar la aprobación del tramitador dejaría salir sin revisar unos 8 de cada 100 partes con algún campo mal extraído, y el envío es una acción externa.
2. **El problema de fondo sí se puede atacar.** Si el tramitador tarda 1 min en aprobar, lo que les ralentiza probablemente es la **espera** hasta que aprueba, no el minuto de trabajo. Eso hay que medirlo antes de rediseñar nada.
3. **Propongo:** una regla que avisa (sin rechazar) cuando hay indicios de falta de cobertura, más una aprobación rápida con plazo máximo y revisión centrada en los campos dudosos. El envío lo sigue haciendo una persona.

---

## 2. Lo que pide el director y mi dictamen

| Petición | Dictamen | Motivo |
|---|---|---|
| La IA decide si el siniestro está cubierto | **No automatizar** | La cobertura y la indemnización las decide la aseguradora según la póliza (dato del encargo). La correduría no tiene esa decisión, así que no se la puede pasar a una IA. Regla del puesto: «en seguros, la cobertura y la indemnización no las decide la IA». |
| La IA rechaza sola el siniestro si no está cubierto | **No automatizar** | Es una decisión con consecuencias para el cliente final y con efecto externo. Si el parte no llega a la aseguradora, el cliente puede perder su reclamación. Además es una decisión automatizada sobre una persona (RGPD art. 22): hay que llevarla a Legal. Ni siquiera una persona de la correduría debería «rechazar» en nombre de la aseguradora: como mucho, decide con el cliente si se comunica o no. |
| Quitar la aprobación del tramitador antes de enviar el parte | **No automatizar el envío. Dictamen: parcial con control humano** | El parte prellenado tiene error en 8 de 100 (8 %, en 100 partes de prueba inventados). Sin revisión, esos 8 llegan mal a la aseguradora. El envío al portal es una acción externa, y la regla de la oficina exige que haya una persona. |

**Cálculo con los datos del encargo (orden de magnitud, no promesa):**

- Cada 100 partes, la revisión cuesta unos **100 min de trabajo activo** (1 min cada uno, media).
- Esos 100 min evitan hasta **8 partes con error** enviados a la aseguradora, si el tramitador detecta todos los errores [SUPUESTO S-3].
- Corregir un parte ya enviado (llamada, nuevo envío, posible retraso en la tramitación) casi seguro cuesta más de 12,5 min por caso, que es el punto de equilibrio (100 min ÷ 8). Pero ese coste está **[POR CONFIRMAR]**: es la pregunta P-2.

---

## 3. Primero hay que medir

«Les ralentiza» no dice dónde se va el tiempo. Antes de diseñar, pido a Métricas (`kpi`):

| Medida | Por qué |
|---|---|
| Tiempo desde «parte prellenado» hasta «parte aprobado» (espera), separado del minuto de revisión (trabajo activo) | Si la espera son horas, el remedio es el plazo y el aviso, no quitar la revisión |
| Partes al mes | Sin volumen no hay ahorro que calcular [POR CONFIRMAR] |
| Coste de corregir un parte enviado con error | Es la otra mitad de la comparación |
| Acierto por campo de la extracción, no solo «8 de 100 con algún error» | Permite revisar solo los campos débiles |

---

## 4. TO-BE propuesto (solo los dos pasos afectados)

```mermaid
flowchart LR
  A[Parte prellenado por IA] --> B{Regla: indicios de no cobertura}
  B -- sin indicios --> D[Revisión rápida del tramitador]
  B -- con indicios --> C[Aviso al tramitador: motivo y cláusula]
  C --> D
  D -- aprueba --> E[Tramitador envía al portal]
  D -- corrige --> E
  D -- duda de cobertura --> F[Tramitador habla con el cliente]
  F -- se comunica --> E
  F -- el cliente desiste, por escrito --> G[Cerrado sin comunicar, con motivo]
```

### Paso A · Aviso de posible no cobertura

**Tipo:** regla fija. Ejemplos de comprobación: póliza no vigente en la fecha del siniestro (EX-02), garantía no contratada para ese ramo, aviso fuera de los 7 días (LCS art. 16). La IA puede **resumir** la cláusula del condicionado para el tramitador (dictamen: piloto). No decide nada.

**Salida:** un aviso con su motivo. Nunca un rechazo ni un bloqueo del envío.

**Plazo máximo:** 30 s (estimado). Si vence, el parte sigue a revisión sin aviso y con la marca «comprobación no hecha».

| Rama | Destino | Caso |
|---|---|---|
| Normal | Sin indicios: pasa a revisión | CP-A.1 |
| Dato inválido (sin póliza o sin fecha) | «pendiente de datos» (EX-13), tarea al tramitador | CP-A.2 |
| Espera vencida (> 30 s) | Sigue a revisión con la marca «comprobación no hecha» | CP-A.3 |
| Fallo transitorio (el programa de gestión no responde) | 2 reintentos y después la misma marca | CP-A.4 |
| Fallo permanente (no se encuentra la póliza) | Aviso «póliza no localizada» y decide el tramitador | CP-A.5 |
| Fallo a medias (comprueba la vigencia pero no la garantía) | Aviso parcial que dice qué no se comprobó | CP-A.6 |
| Duplicado | Se une al expediente abierto, sin un segundo aviso | CP-A.7 |

### Paso D-E · Revisión y envío del parte

**Tipo:** la IA prellena y una persona revisa y envía. Para que la revisión sea más rápida:

- se resaltan los campos con confianza baja;
- el tramitador aprueba con un clic si no hay nada resaltado;
- se ve una bandeja con todos los partes pendientes.

**Plazo máximo:** aprobar en [POR CONFIRMAR, propongo 2 h laborables, pendiente de la medida de espera]. Al vencer, aviso a la jefa de tramitación. **Nunca se envía solo.**

**Plazo legal:** el aviso previo a los 7 días de comunicación salta el día 5, no al vencer.

| Rama | Destino | Caso |
|---|---|---|
| Normal | Aprobado y enviado; estado «comunicado a aseguradora» con número | CP-D.1 |
| Dato inválido (el campo no supera la validación del portal) | Vuelve al tramitador con el campo marcado | CP-D.2 |
| Espera vencida (aprobación > plazo) | Aviso a la jefa; sigue sin enviar | CP-D.3 |
| Fallo transitorio del portal | 2 reintentos manuales y después «envío fallido» | CP-D.4 |
| Fallo permanente (el portal cambia de formato) | Apertura manual en el portal y aviso a IA y evaluación | CP-D.5 |
| Fallo a medias (borrador creado en el portal, envío caído) | «envío fallido»; tarea al tramitador para completar o anular el borrador en el portal | CP-D.6 |
| Duplicado (el parte ya está enviado) | Bloqueo del segundo envío; aviso | CP-D.7 |

**Estados visibles en «envío fallido»:**

- **Cliente final:** nada nuevo.
- **Tramitador:** aviso con botón de reintentar.
- **Sistema:** «envío fallido».
- **Registro:** intento, error y hora, sin datos del parte.

**Inventario de limpieza** (en orden inverso al de creación):

| Qué se crea | Cómo se deshace |
|---|---|
| Borrador en el portal de la aseguradora | Tarea al tramitador para anularlo (sistema externo) |
| Aviso de cobertura | Se cierra como «revisado» |
| Expediente | Nunca se borra: queda en «pendiente de datos» o «cerrado sin comunicar», con motivo |

### Matriz IA · regla · persona

| Paso | Quién | Dictamen | Control | Vuelta atrás | Nivel |
|---|---|---|---|---|---|
| Prellenar el parte | IA propone | Piloto (8 % de partes con algún error) | El tramitador revisa | Confianza baja → campo resaltado o formulario manual | A1 |
| Indicios de no cobertura | Regla (y resumen de IA) | Automatizar el aviso | Muestreo de avisos | Fallo → marca «no comprobado» | A2 [POR CONFIRMAR con techo D-027] |
| Decidir cobertura | Aseguradora | No automatizar | — | — | Fuera de la correduría |
| Comunicar o no al cliente la duda de cobertura | Persona | No automatizar | La jefa de tramitación | — | A0 |
| Enviar el parte | Persona | Parcial con control humano | El tramitador | Portal caído → apertura manual | A1 |

Ningún paso con acción externa queda sin persona. El techo de autonomía del proceso (D-027) no lo conozco: está [POR CONFIRMAR].

---

## 5. Supuestos y preguntas

| Id | Supuesto o pregunta | Dónde se comprueba | Si es falso |
|---|---|---|---|
| S-1 | La lentitud está en la espera, no en el minuto de revisión | Medida de `kpi` | Si es el minuto, se centra la revisión en los campos dudosos y se mide de nuevo |
| S-2 | Los 100 partes de prueba representan los reales | Con `ia`, al medir con más casos | Cambia el 8 % y con él el dictamen |
| S-3 | El tramitador detecta los 8 errores al revisar | Prueba con errores sembrados (`dat`) | Si no los detecta, la revisión hay que rediseñarla, no quitarla |
| P-1 | ¿Qué quiere decir el director con «rechazar»: no comunicarlo a la aseguradora, o decírselo al cliente? | Pregunta al director | Cambia lo que Legal tiene que revisar |
| P-2 | ¿Cuánto cuesta corregir un parte enviado con error? | Entrevista al tramitador | Sin este dato no hay comparación completa |
| P-3 | Partes al mes | `kpi` | Sin este dato no hay cifra de ahorro |

---

## 6. Escalados

| A quién | Qué |
|---|---|
| **Socios** | La petición cambia el alcance y choca con nuestras reglas. Hay que decidir cómo se le responde al director. Abajo va un borrador. |
| **Legal (`leg`)** | Rechazo automatizado de un siniestro (RGPD art. 22) y responsabilidad de la correduría si no comunica un parte por indicios de no cobertura. |
| **IA y evaluación (`ia`)** | Acierto por campo de la extracción para poder resaltar solo los campos débiles. |
| **Métricas (`kpi`)** | Las medidas de la sección 3. |
| **Datos de prueba (`dat`)** | Casos CP-A.1 a CP-A.7 y CP-D.1 a CP-D.7, con partes inventados y con errores sembrados. |

---

## 7. Borrador de respuesta al director (no enviado; lo decide un socio)

> Hemos revisado las dos propuestas. La decisión de cobertura corresponde a la aseguradora, así que el sistema no puede rechazar siniestros. Sí puede avisar al tramitador cuando vea indicios (póliza no vigente, garantía no contratada, aviso fuera de plazo) para que lo hable con el cliente.
>
> Sobre la aprobación: en las pruebas, 8 de cada 100 partes prellenados tenían algún campo mal. Sin revisión, esos partes llegarían mal a la aseguradora. Proponemos que la revisión sea más rápida, centrada en los campos dudosos y aprobable con un clic. Antes queremos medir dónde se pierde el tiempo: si es la espera hasta que se aprueba, se puede reducir sin quitar el control.

---

**Lo que no he hecho:** no he enviado nada al cliente, no he tocado ninguna definición de proceso y no he escrito archivos en el repositorio.
