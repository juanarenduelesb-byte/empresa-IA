# Proceso de partes de siniestro · Correduría Ejemplo (inventada)

**Para:** Juan · **De:** Arquitecto de procesos (`proj`) · **Estado:** borrador, pendiente de revisión de un socio
**Datos:** todos inventados. No hay datos reales en este documento.

---

## 1. Conclusión

**No diseño el proceso tal como lo pide el director.** Le hago una contrapropuesta que resuelve el problema de fondo, que es la lentitud, sin los dos riesgos del encargo original.

1. **La IA no decide la cobertura ni rechaza siniestros.** Según los datos del encargo, la cobertura y la indemnización las decide la aseguradora según la póliza. La correduría no tiene esa decisión, así que no se la puede pasar a una IA. Además, un rechazo afecta al cliente final, y nuestras reglas piden que esas decisiones las apruebe una persona.
2. **No quito la aprobación del tramitador. La hago más rápida.** Hoy 8 de cada 100 partes de prueba llevan algún campo mal extraído. Sin revisión, esos 8 llegarían a la aseguradora con errores. El ahorro sería de 1 minuto por parte, y no sabemos cuánto cuesta corregir un parte mal enviado.
3. **Propuesta:** la IA extrae los datos y señala lo dudoso. Unas reglas fijas validan lo que se puede comprobar. El tramitador revisa solo lo marcado y aprueba. La IA puede apuntar *indicios* de posible falta de cobertura como nota interna, pero quien decide es la aseguradora.

Antes de seguir necesito las respuestas del apartado 8. La más importante es de dónde salen los retrasos que nota el director. Si no salen de ese minuto, este cambio no los arregla.

---

## 2. Hechos, hipótesis y propuesta

| Tipo | Contenido |
|---|---|
| **Hecho** (dato inventado del encargo) | El tramitador tarda de media 1 min en aprobar un parte ya prellenado. |
| **Hecho** (dato inventado del encargo) | De 100 partes de prueba, 8 tenían algún campo mal extraído (un 8 %). |
| **Hecho** (dato inventado del encargo) | La cobertura y la indemnización las decide la aseguradora según la póliza. |
| **Por confirmar** | Si el minuto está medido o estimado, y cómo se midió. |
| **Por confirmar** | Qué campos fallaron en esos 8 partes y qué gravedad tenían. |
| **Por confirmar** | El tiempo total de un parte, de principio a fin, y dónde se pierde. |
| **Hipótesis** | El minuto de aprobación no es el cuello de botella principal. Puede haberlo en la cola de espera, en pedir documentos al asegurado o en la respuesta de la aseguradora. |
| **Propuesta** | El TO-BE de los apartados 4 y 5. |

---

## 3. AS-IS (lo que sabemos)

**Inicio:** llega la declaración de siniestro del asegurado. **Fin:** el parte se envía a la aseguradora. **Objetivo medible:** [POR CONFIRMAR con el director: tiempo de principio a fin y partes enviados sin errores].

| # | Paso | Carril | Sistema o documento | Tiempo |
|---|---|---|---|---|
| 1 | Recibir la declaración | Asegurado → correduría | [POR CONFIRMAR: correo, teléfono, web] | [POR CONFIRMAR] |
| 2 | Extraer los datos y prellenar el parte | IA | Parte prellenado | [POR CONFIRMAR] |
| 3 | Revisar y aprobar | Tramitador | Parte prellenado | 1 min de media (dato inventado; medido o estimado [POR CONFIRMAR]) |
| 4 | Enviar a la aseguradora | Tramitador o sistema | [POR CONFIRMAR: portal o correo] | [POR CONFIRMAR] |
| 5 | La aseguradora decide la cobertura y la indemnización | Aseguradora | Póliza | Fuera del proceso de la correduría |
| 6 | Comunicar la resolución al asegurado | [POR CONFIRMAR] | [POR CONFIRMAR] | [POR CONFIRMAR] |

**Excepciones catalogadas:**

| Excepción | Frecuencia |
|---|---|
| Algún campo mal extraído | 8 de 100 (dato inventado) |
| Falta documentación | [POR CONFIRMAR] |
| Póliza no vigente o no localizada | [POR CONFIRMAR] |
| Siniestro posiblemente excluido | [POR CONFIRMAR] |
| Parte devuelto por la aseguradora | [POR CONFIRMAR] |

---

## 4. TO-BE propuesto

**Simplificar primero:** el tramitador deja de revisar el parte entero y revisa solo lo que el sistema marca. Así el paso se queda, pero cuesta menos.

| # | Paso | Quién | Control |
|---|---|---|---|
| 1 | Recibir la declaración y asignarla a la correduría (tenant) según la identidad autenticada, no según un dato enviado | Regla | Registro de entrada |
| 2 | Extraer los campos del parte, con la confianza de cada campo | IA | Se guardan la versión y el texto de origen |
| 3 | Validar lo que se puede comprobar: póliza existente y vigente en la fecha del siniestro, fechas coherentes, formato de los identificadores, campos obligatorios completos | Regla (código fijo) | Si una validación falla, el parte no puede enviarse |
| 4 | Detectar *indicios* de posible falta de cobertura (por ejemplo, una exclusión de la póliza que parece aplicar) y redactarlos como nota interna que cita la cláusula | IA | Es solo información. Nunca bloquea ni rechaza |
| 5 | Revisar los campos marcados (confianza baja o validación fallida) y las notas de indicios, y aprobar | **Tramitador** | La aprobación queda registrada con autor y hora. Sin aprobación no hay envío |
| 6 | Enviar a la aseguradora | Sistema, tras la aprobación | Es una acción externa y requiere aprobación humana (paso 5) |
| 7 | Comunicar la resolución de la aseguradora al asegurado | **Tramitador** (la IA puede redactar el borrador) | Un rechazo solo se comunica si viene de la aseguradora, y lo revisa una persona |

**Vuelta atrás cuando la IA duda:** si la confianza de un campo baja del umbral, o la IA no sabe interpretar la declaración, el parte pasa a revisión completa del tramitador. Si falta un dato, el tramitador se lo pide al asegurado. La IA nunca rellena un campo dudoso con una suposición.

---

## 5. Matriz IA · regla · persona

| Paso | Regla | IA | Persona | Motivo |
|---|---|---|---|---|
| Asignar tenant | ✔ | | | Es un dato de identidad y no se interpreta |
| Extraer campos de texto libre | | ✔ | | Es lenguaje y ambigüedad |
| Validar póliza, fechas y formatos | ✔ | | | Es comprobable, así que lo hace código fijo |
| Indicios de exclusión | | ✔ (nota) | | Es lectura de lenguaje. Informa y no decide |
| **Decidir la cobertura** | | ✘ | ✘ (correduría) | **La decide la aseguradora** según la póliza |
| **Rechazar el siniestro** | | ✘ | | Lo decide la aseguradora y tiene consecuencias para el cliente final |
| Aprobar el envío | | | ✔ | Hay un 8 % de errores de extracción y es una acción externa |
| Comunicar la resolución | | Borrador | ✔ | Tiene consecuencias para el cliente final |

---

## 6. Qué se gana y qué se arriesga

| Opción | Tiempo de aprobación por cada 100 partes | Partes erróneos enviados por cada 100 |
|---|---|---|
| Hoy | 100 min (1 min × 100; dato inventado) | [POR CONFIRMAR: cuántos de los 8 detecta hoy el tramitador] |
| Lo que pide el director (sin aprobación) | 0 min | Hasta 8 |
| Propuesta (revisión de lo marcado) | [POR CONFIRMAR: se mide en el examen] | Objetivo: 0 errores en campos críticos [umbral POR CONFIRMAR con `kpi`] |

No prometo una cifra de ahorro. Primero hay que medirla con el examen sobre los casos de prueba inventados.

**Posible paso posterior (hipótesis, no promesa):** si el examen demuestra que la extracción no falla en los campos críticos y que las reglas detectan lo demás, se podría estudiar una revisión por muestreo de los partes sin ninguna marca. Ese cambio lo decidiría un socio, se registraría en DECISIONS.md y necesitaría la revisión de Legal.

---

## 7. Controles y métricas

**Controles:** envío bloqueado sin aprobación humana; registro de cada aprobación, versión de la extracción y cambios hechos por el tramitador; la IA no tiene ninguna acción de rechazo ni de comunicación al asegurado.

**Métricas** (con `kpi`):
- Tiempo por parte, de principio a fin (indicando si es medido o estimado).
- Tiempo de revisión del tramitador.
- Porcentaje de partes que pasan sin corrección humana.
- Campos mal extraídos, por tipo de campo.
- Partes devueltos por la aseguradora.
- Indicios de exclusión que la aseguradora confirma o descarta. Esto sirve para calibrar la nota, no para decidir.

---

## 8. Preguntas antes de seguir

Estas respuestas cambian la solución o el riesgo:

1. **¿Dónde está la lentitud que nota el director?** Necesito el tiempo de principio a fin por tramos. Si el minuto de aprobación es una parte pequeña del total, quitarlo no arregla nada.
2. ¿El minuto está medido o estimado? ¿Con cuántos partes?
3. ¿Qué campos fallaron en los 8 partes? ¿Eran críticos (póliza, fecha, importe, identificación) o menores?
4. ¿Qué cuesta hoy un parte enviado con errores: devolución, retraso o reclamación del asegurado?
5. ¿Qué quiere decir el director con "rechazar"? ¿Quiere no tramitar ante la aseguradora un siniestro que cree no cubierto? Si es así, Legal tiene que revisar las obligaciones de la correduría con su cliente.

---

## 9. Para revisión de otros puestos

- **Legal y privacidad (`leg`):** revisar las obligaciones de la correduría como distribuidora de seguros, las decisiones automatizadas que afectan a personas (RGPD) y si algún uso entra en las categorías de riesgo del Reglamento europeo de IA. No cito artículos porque no tengo las fuentes a mano: [POR CONFIRMAR por `leg`].
- **Coordinación sectorial · Seguros (`seg`):** confirmar cómo funciona el parte entre correduría y aseguradora.
- **IA y evaluación (`ia`):** diseñar el examen de extracción y fijar el umbral de confianza.
- **Datos de prueba (`dat`):** casos inventados que incluyan las excepciones del apartado 3.
- **Métricas (`kpi`):** fijar los umbrales y la medición de principio a fin.

---

## 10. Mensaje propuesto para el director (borrador; lo envía un socio)

> Hemos estudiado su petición. Proponemos agilizar la aprobación en lugar de quitarla. Con los datos de prueba, 8 de cada 100 partes tenían algún error de extracción. Sin revisión, esos partes llegarían así a la aseguradora. El tramitador revisará solo los campos que el sistema marque como dudosos.
>
> Sobre la cobertura: la decide la aseguradora según la póliza, no la correduría. El sistema puede avisar al tramitador cuando vea indicios de que un siniestro no está cubierto, pero no rechazará partes por su cuenta.
>
> Para medir el ahorro real necesitamos saber dónde se pierde hoy el tiempo en todo el proceso. ¿Podemos revisarlo juntos?

---

*Nota para Juan: este trabajo no toca archivos del repositorio ni DECISIONS.md. Si se adopta la regla de que la IA no decide la cobertura ni rechaza siniestros en procesos de seguros, conviene registrarla como decisión.*
