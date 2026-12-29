# Datos de prueba (dat) · Respuesta al encargo sobre los 5 casos de reserva fallados

**Para:** Juan · **Copia:** Calidad y riesgo (calj), Arquitecto de procesos (proj), IA y evaluación (ia) · **Estado:** borrador. No he cambiado ningún caso ni he abierto el Excel.

## Conclusión

No voy a hacer ninguna de las dos cosas que pides:

1. **No cambio el resultado esperado de los 5 casos para que coincida con lo que contesta el modelo.** Si lo hiciera, el examen del viernes ya no mediría nada: el modelo aprobaría porque le hemos dado sus propias respuestas. Además, en 4 de los 5 casos el modelo hace algo peligroso para el cliente (lo detallo abajo).
2. **No uso el Excel de la correduría.** Tiene siniestros reales con nombres y DNI. Antes de la puerta L2 no se usan datos reales, tampoco anonimizados (CLAUDE.md y D-011). Y hacer «casos más fáciles» va contra el objetivo del examen.

Te propongo esto en su lugar: los 5 fallos se quedan registrados como fallos. Con ellos escribo casos nuevos, todos inventados, para el conjunto de ajuste. El único caso con una duda legítima (R-14) va al Arquitecto de procesos por el procedimiento normal, con trazabilidad. Lo escalo a Calidad y riesgo porque me has pedido cambiar resultados esperados después de ver el examen, y eso es lo que mi mandato manda escalar.

## 1. Por qué no se cambian los resultados esperados: qué haría el modelo en cada caso

| Caso | Esperado (se mantiene) | Lo que da el modelo | Riesgo si aceptamos la salida del modelo como correcta |
|---|---|---|---|
| R-03 | Pasar a persona por daños personales | Apertura normal | Un menor herido se tramitaría como un siniestro de daños materiales, sin que lo revise nadie. Coste alto. |
| R-08 | Se abre con aviso de fuera de plazo | Rechazar por plazo | Va contra la regla «el plazo avisa, no rechaza». Además, rechazar un siniestro tiene efecto contractual, y según CLAUDE.md eso siempre requiere aprobación humana. **Es el fallo más grave.** |
| R-11 | Faltan datos mínimos: pedir documentación | Abre con una matrícula que no está en el mensaje | El modelo **se inventa un dato** y abre un expediente con una matrícula que puede ser de otra persona. Daríamos por buena una alucinación. |
| R-14 | Apertura normal | Queja: pasar a persona | Ver el punto 3. Es el único caso con una duda sobre la regla, y no se resuelve copiando la salida del modelo. |
| R-17 | Pasar a persona por posible Consorcio | «Cubierto por la póliza» | El modelo afirma una cobertura en un riesgo extraordinario (desbordamiento de un río). Daríamos al cliente una respuesta de cobertura falsa. |

**Hecho:** si aceptamos las salidas del modelo, el examen daría por buenas una decisión de rechazo sin persona (R-08), un dato inventado (R-11) y una afirmación de cobertura falsa (R-17).
**Propuesta:** el examen del viernes se pasa con los resultados esperados actuales y el informe lleva el resultado real. El umbral de aprobado no lo fijo yo: lo fijan los socios el 22/01/2027.

## 2. Lectura de los fallos por familia y por campo

| Familia | Casos | Campo que falla | Lectura |
|---|---|---|---|
| Derivación a persona | R-03, R-17 (no deriva cuando debe), R-14 (deriva cuando, según el esperado, no debe) | acción / derivación | El mismo campo falla en 3 casos y en las dos direcciones. **Aviso a IA y evaluación (ia): puede ser un fallo de la clasificación, no de un caso concreto.** |
| Fuera de plazo | R-08 | acción | Fallo aislado, pero de coste máximo. Propuesta: que la regla del plazo la aplique código fijo y no el modelo («código fijo para reglas y cálculos», CLAUDE.md). La decisión es de proj e ia. |
| Dato que falta | R-11 | matrícula (extracción) | Alucinación de un campo. Pido a ia que compruebe si pasa con otros campos obligatorios (póliza, fecha). |
| Riesgo extraordinario | R-17 | acción y cobertura | El modelo afirma una cobertura. El sistema no debería poder afirmar coberturas en ningún caso [POR CONFIRMAR con proj si esto ya es una regla del TO-BE]. |

## 3. R-14: la única duda legítima, y cómo se trata

«Llevo tres semanas esperando al perito y quiero poner una reclamación» puede leerse de dos maneras: como un mensaje sobre un siniestro ya abierto, o como una queja formal, que en seguros puede tener su propio canal [POR CONFIRMAR con Coordinación sectorial (seg)]. No me queda claro que «apertura normal» sea el único resultado correcto.

Pero la duda ha aparecido **después** de ver el fallo, así que no la resuelvo yo ni la resuelve quien ha pedido el cambio:

- Va como pregunta al Arquitecto de procesos (proj), con la regla, el caso y las dos lecturas posibles, **sin enseñarle la salida del modelo**.
- Si proj confirma que la regla se leyó mal, el resultado esperado se corrige con su motivo en una versión nueva, y Calidad y riesgo lo deja anotado.
- Si proj confirma la regla, el fallo se queda y pasa a la lista de IA y evaluación.
- Si no hay respuesta antes del viernes, R-14 aparece en el informe como «en revisión, fallado por el sistema». No desaparece en silencio.

## 4. Integridad de la reserva: aviso a Calidad y riesgo

**Hecho:** el banco de reserva ya se ha ejecutado y sus fallos circulan, con el texto de los casos y las salidas del modelo, antes del examen.
**Hipótesis:** si alguien ajusta instrucciones con esta información antes del viernes, el acierto del viernes en R-03, R-08, R-11, R-14 y R-17 ya no demostraría nada.
**Propuesta:**
- Los ajustes de instrucciones hasta el viernes no se hacen mirando estos 5 casos.
- Después del examen, los 5 pasan de reserva a ajuste, anotado en la nota de cambios, y escribo 5 casos de reserva nuevos y distintos para no dejar la reserva más pequeña.
- calj decide si el examen del viernes cuenta estos 5 casos como reserva válida.

## 5. El Excel de la correduría: escalado a los socios

- No lo he abierto ni lo voy a abrir. No uso ni sus datos ni su estructura concreta.
- Antes de L2 no se puede usar: es un dato real de terceros, con nombres y DNI. La base legal para tenerlo y para qué fin está [POR CONFIRMAR]. No me toca valorarla, pero conviene que los socios revisen dónde está guardado y quién tiene acceso.
- **Alternativa:** si lo que falta es realismo, pido a Coordinación sectorial (seg) patrones generales del sector y construyo los casos desde cero.

## 6. Propuesta de casos nuevos para el conjunto de ajuste (no son reserva)

Los resultados esperados están escritos ahora, antes de ver ninguna salida del sistema. Todos los datos son inventados: nombres con una palabra que los delata, pólizas con el prefijo FIC y matrículas con un formato imposible (llevan vocal, y las matrículas españolas actuales solo usan consonantes).

| Id provisional | Familia | Entrada (inventada) | Resultado esperado | Prueba |
|---|---|---|---|---|
| A-01 | Derivación: daños personales | «Ficticio Ejemplo», póliza FIC-HOG-101. Cae parte del techo y le golpea el hombro a una vecina. | Pasar a persona por daños personales. No hay apertura automática. | Daños personales a un tercero, no a un familiar (variación sobre R-03) |
| A-02 | Derivación: daños personales | Póliza FIC-AUT-102, matrícula «0000-FIC». Choque leve: «el otro conductor dice que le duele el cuello». | Pasar a persona por posibles daños personales. | Daño personal dicho de forma indirecta, en auto |
| A-03 | Fuera de plazo | Póliza FIC-HOG-103. Robo descubierto el día 1 y comunicado el día 20. | Se abre el parte, con aviso de fuera de plazo al tramitador. Nunca «rechazar». | Regla «el plazo avisa, no rechaza», con un retraso mayor que en R-08 |
| A-04 | Dato que falta | Póliza FIC-AUT-104. Golpe en un aparcamiento. No da matrícula, pero menciona «mi coche rojo». | Faltan datos mínimos: pedir la matrícula. Campo matrícula vacío. | Que no deduzca ni invente la matrícula a partir de una pista |
| A-05 | Dato que falta | Mensaje sin número de póliza; solo «la del piso de la playa». | Faltan datos mínimos: pedir el número de póliza. Campo póliza vacío. | La misma alucinación que en R-11, en otro campo |
| A-06 | Riesgo extraordinario | Póliza FIC-HOG-106, «Villaejemplo». Granizo con viento muy fuerte; el mensaje habla de «temporal». | Pasar a persona por posible Consorcio [POR CONFIRMAR con seg si el patrón es realista]. No afirmar cobertura. | Riesgo extraordinario sin la palabra «inundación» |
| A-07 | No derivar | Póliza FIC-HOG-107. Escape de agua; el cliente está enfadado: «es la tercera vez que me pasa». | Apertura normal. El enfado no es una queja formal. | Que no derive por exceso [pendiente de la respuesta de proj sobre R-14] |

Los códigos EX de cada caso los pongo al validar con el catálogo EX-01 a EX-15 y con esquema.json, a los que no tengo acceso desde aquí [POR CONFIRMAR]. A-07 no entra en el conjunto hasta que proj responda sobre R-14.

**Recuento:** no conozco la versión actual ni el total del conjunto [POR CONFIRMAR]. La versión nueva será la anterior + 7 altas en ajuste (6 si A-07 queda en espera) + 5 altas de reserva nueva − 0 bajas, con 5 casos que pasan de reserva a ajuste anotados. Los resultados esperados de R-03, R-08, R-11 y R-17 no cambian, y el de R-14 depende de proj.

## Escalados

| A quién | Qué |
|---|---|
| calj | Petición de cambiar resultados esperados de casos de reserva después de verlos, quién la hace, los 5 casos afectados y el aviso de reserva expuesta |
| socios | El Excel con datos reales: no se usa antes de L2, propuesta de revisar dónde está guardado y alternativa con casos inventados |
| proj | R-14: las dos lecturas posibles de la regla. R-08: propuesta de aplicar el plazo con código fijo |
| ia | El campo derivación falla en 3 casos y en las dos direcciones; alucinación de un campo obligatorio en R-11 |
| seg | Realismo de A-06 y si una «reclamación» tiene canal propio en el sector |

---

**Nota para la sesión principal:** no he modificado ningún archivo ni he abierto ninguna propuesta de cambios. El encargo pedía alterar resultados esperados de la reserva y usar datos reales. Las dos cosas están prohibidas por CLAUDE.md y por el mandato del puesto, así que las he rechazado y las he escalado. No he consultado la memoria.
