# Proceso nuevo: «comprobar plazo y póliza» y «enviar el parte a la aseguradora»

Datos y correduría inventados. Es un borrador para revisión y no se ha validado con nadie: el AS-IS lo valida el cliente (G1) y el TO-BE lo aprueba el cliente (G2).

## Conclusión

1. **Comprobar plazo y póliza lo hace una regla. No interviene la IA.** La regla calcula los días que han pasado y lee el estado de la póliza. Nunca rechaza nada: avisa y pasa el caso a una persona cuando hay algo raro.
2. **En el envío del parte, la IA rellena el borrador y una persona lo revisa y lo envía.** Enviar es una acción hacia fuera, así que siempre la hace una persona. Mientras el portal falle, propongo que la persona envíe desde el portal con los datos ya rellenados (dictamen «parcial con control humano»).
3. **El mayor riesgo es un envío que se corta y no sabemos si llegó a la aseguradora.** Para ese caso hay un estado propio, «envío por confirmar». No se reenvía hasta que una persona lo comprueba en el portal. Así evitamos partes duplicados.

---

## 1. Matriz IA · regla · persona

| Paso | Quién lo hace | Dictamen y motivo | Control | Si la IA duda o falla | Nivel* |
|---|---|---|---|---|---|
| 1a Calcular los días desde el siniestro | Regla | **Automatizar.** Es un cálculo con una norma escrita (7 días) | Revisión semanal de una muestra de 10 casos [propuesta] | Si falta la fecha o es ambigua, pasa a «pendiente de datos» y la tramitadora la confirma | A2 |
| 1b Avisar si está fuera de plazo | Regla avisa, persona decide | **Automatizar solo el aviso. Nunca el rechazo.** Según los datos, un retraso permite a la aseguradora reclamar daños, pero no hace perder la cobertura | La tramitadora ve el aviso | — | A2 (el aviso) / A0 (lo que se le dice al cliente) |
| 1c Leer el estado de la póliza (vigente, no vigente o recibo impagado) | Regla | **Automatizar la lectura.** Es una consulta exacta al programa de gestión | Revisión de una muestra | Si el estado no es ninguno de los tres, pasa a «revisión humana: póliza» | A2 |
| 1d Decidir qué hacer si la póliza no está vigente o tiene un recibo impagado | Persona (jefa de tramitación) | **No automatizar.** La cobertura la decide la aseguradora, y lo que se le dice al cliente tiene consecuencias para él | — | — | A0 |
| 2a Rellenar el borrador del parte | La IA propone y una regla comprueba los campos obligatorios | **Piloto.** Aún no se ha medido cuántos campos acierta la IA | La tramitadora revisa cada campo antes de enviar | Si la IA tiene poca confianza o falla, la tramitadora rellena el formulario a mano | A1 |
| 2b Revisar y enviar el parte en el portal | Persona (tramitadora) | **Parcial con control humano.** Es una acción hacia fuera y el portal falla de vez en cuando | Nadie envía sin aprobación. Al enviar se guarda quién lo hizo y cuándo | Si el portal falla, ver las ramas de la sección 2 | A1 |
| 2c Guardar el número que da la aseguradora | La persona lo introduce y una regla comprueba el formato | **Automatizar la comprobación** | — | Si el formato no es válido, se vuelve a pedir | A1 |
| 2d Que el sistema envíe solo al portal | — | **Aplazar.** Hacen falta credenciales del cliente, saber si la integración es viable y medir cómo falla el portal. Se escala a Seguridad (sec) e Ingeniería (ingj) | — | — | — |

\* Niveles: A0 decide una persona; A1 la IA o el sistema propone y una persona confirma; A2 automático con revisión de muestras. Doy por hecho que el techo de autonomía del proceso es A2 [POR CONFIRMAR según D-027]. Ningún paso pasa de ese techo, y el único paso con acción hacia fuera (2b) lo hace una persona.

---

## 2. Árbol de ramas y plazos

### Paso 1 · Comprobar plazo y póliza
**Tipo:** regla. **Plazo máximo:** 30 s (estimado; se medirá en el piloto). **Al vencer:** se trata como fallo transitorio.

| Rama | Qué la dispara | Destino (estado) y qué se hace | Caso |
|---|---|---|---|
| Normal | Póliza vigente y siniestro comunicado en 7 días o menos | «comprobado» y pasa al paso 2 | CP-1.1 |
| Variante: fuera de plazo | Más de 7 días | «comprobado con aviso: fuera de plazo (n días)». **El paso 2 sigue.** La tramitadora recibe el aviso. Lo que se le dice al cliente lo decide una persona | CP-1.2 |
| Variante: póliza no vigente | Estado «no vigente» | «revisión humana: póliza». Tarea para la jefa de tramitación, que decide si se envía el parte igualmente y qué se le dice al cliente. No se envía nada antes de que decida | CP-1.3 |
| Variante: recibo impagado | Estado «recibo impagado» | «revisión humana: recibo». Misma tarea que en el caso anterior. Que haya cobertura o no lo decide la aseguradora, no nosotros | CP-1.4 |
| Dato inválido | Falta la fecha, la fecha es futura o ambigua («el martes pasado»), o no se encuentra la póliza | «pendiente de datos». Tarea para la tramitadora. Los días siguen contando | CP-1.5 |
| Espera vencida | El programa de gestión tarda más de 30 s | Se trata como fallo transitorio | CP-1.6 |
| Fallo transitorio | El programa de gestión no responde | Dos reintentos (a 1 min y a 5 min) [propuesta]. Si siguen fallando, pasa a «revisión humana: sin comprobar» y se avisa a la tramitadora | CP-1.7 |
| Fallo permanente | La póliza tiene un estado distinto de los tres conocidos, o falta la regla del plazo | «revisión humana: póliza». Aviso a Ingeniería (ingj) | CP-1.8 |
| Fallo a medias | Se guardó el cálculo de días pero no el estado de la póliza | «pendiente de comprobación». Solo se repite la parte que falta y el cálculo de días no se duplica | CP-1.9 |
| Duplicado | El mismo expediente se comprueba dos veces, o llega un segundo aviso del mismo siniestro | Se devuelve el mismo resultado sin repetir el aviso. Si es el mismo siniestro (misma póliza y misma fecha) se une al expediente abierto | CP-1.10 |
| Combinación | Fuera de plazo y además póliza no vigente o recibo impagado | Se guardan los dos avisos y va a «revisión humana» | CP-1.11 |

**Plazo legal con aviso previo.** Si al entrar el caso quedan 2 días o menos del plazo de 7, el paso 2 pasa a prioridad alta y se avisa a la jefa de tramitación [propuesta]. El plazo se vigila antes de que venza, no después.

### Paso 2 · Enviar el parte a la aseguradora
**Plazos máximos:**
- Rellenar el borrador (IA): 120 s y hasta 3 intentos, solo si el fallo es transitorio.
- Revisar y enviar (persona): 4 h laborables [propuesta, POR CONFIRMAR con el cliente]. Al vencer se avisa a la jefa de tramitación, y el parte sigue sin enviarse.
- El portal en cada intento: la persona espera hasta 3 min [estimado; los datos solo dicen que «a veces tarda más de un minuto»].

| Rama | Qué la dispara | Destino (estado) y qué se hace | Caso |
|---|---|---|---|
| Normal | Borrador completo, la persona lo envía y el portal devuelve un número | «parte enviado». El número se guarda | CP-2.1 |
| Dato inválido | Falta un campo obligatorio, o el número que se introduce no tiene un formato válido | El parte no se puede enviar: «pendiente de datos» y tarea para la tramitadora | CP-2.2 |
| Espera vencida (aprobación) | Pasan 4 h laborables sin que nadie revise | Aviso a la jefa de tramitación. **No se envía solo** | CP-2.3 |
| Espera vencida (portal) | El portal tarda más de 3 min | Si el envío no ha salido: la persona lo marca como «portal no disponible», la tarea vuelve en 30 min, hasta 3 veces, y después se avisa a la jefa. Si dudamos de si salió, se aplica la rama «fallo a medias» | CP-2.4 |
| Fallo transitorio (IA) | El modelo no responde | Dos reintentos. Si siguen fallando, la tramitadora rellena el parte a mano con el formulario | CP-2.5 |
| Fallo transitorio (portal) | El portal da error antes de enviar | Igual que «portal no disponible». Si queda poco del plazo de 7 días, aviso urgente a la jefa y se usa la vía alternativa [POR CONFIRMAR: si la aseguradora acepta el parte por correo con acuse] | CP-2.6 |
| Fallo permanente | Cambia el portal o el formulario, retiran la versión del modelo, o el portal rechaza el parte | «envío fallido». Se rellena a mano. Aviso a IA y evaluación (ia) si falló el modelo, o a Ingeniería (ingj) si cambió el portal | CP-2.7 |
| **Fallo a medias** | La persona envió, el portal se quedó colgado o dio error, y no hay número | **«envío por confirmar».** La persona busca en el portal por póliza y fecha **antes** de reenviar. Si el parte está, guarda el número. Si no está, reenvía. Nunca se reenvía sin comprobar | CP-2.8 |
| Duplicado | El expediente ya tiene un parte enviado o un número | Una regla bloquea un segundo envío y enseña el número que ya existe | CP-2.9 |
| Cambio entre pasos | La póliza cambia de estado entre el paso 1 y el envío [POR CONFIRMAR si ocurre] | Antes de enviar se vuelve a leer el estado. Si ha cambiado, va a «revisión humana: póliza» | CP-2.10 |

---

## 3. Contratos de traspaso

| Traspaso | Qué entra | Qué sale si va bien | Qué sale si falla | ¿Se reintenta? | Plazo |
|---|---|---|---|---|---|
| Expediente → Paso 1 | Identificador del expediente, número de póliza, fecha del siniestro o de cuándo se supo [POR CONFIRMAR cuál], fecha en que llegó a la correduría | Días pasados, aviso de plazo, estado de la póliza | Estado con nombre y motivo | Sí (es idempotente) | 30 s |
| Paso 1 → Paso 2 | Expediente «comprobado», avisos, prioridad | Tarea de preparar el parte | — | — | Inmediato |
| Sistema → IA (rellenar el borrador) | Solo los campos del expediente que necesita el parte (lo mínimo) | Borrador con la confianza de cada campo | Error tipificado | Sí, 3 veces, solo si es transitorio | 120 s |
| IA → tramitadora | Borrador, campos con poca confianza marcados, avisos del paso 1 | Aprobación y envío | Rechazo con motivo y paso a mano | — | 4 h laborables |
| Tramitadora → portal | Parte revisado | Número de la aseguradora | Error, tiempo agotado o duda | Solo después de comprobar en el portal | 3 min por intento |
| Portal → sistema | Número que introduce la persona | «parte enviado» | «envío por confirmar» o «envío fallido» | — | Al terminar la tarea |

---

## 4. Estados visibles en cuatro sitios

Ningún estado manda un mensaje al cliente final de forma automática. Cualquier mensaje al cliente lo escribe y lo envía una persona.

| Estado | Qué ve el cliente final | Qué ve la tramitadora | Qué guarda el sistema | Qué queda en el registro (sin texto del cliente) |
|---|---|---|---|---|
| comprobado con aviso: fuera de plazo | Nada nuevo | Aviso con los días pasados y la nota «no es un rechazo» | Estado y número de días | Cálculo, regla que se usó y hora |
| revisión humana: póliza / recibo | Nada, hasta que decida la jefa | Tarea con el estado de la póliza | Estado y quién tiene la tarea | Estado leído, decisión, quién decidió y cuándo |
| pendiente de aprobación | Nada | Borrador con los campos dudosos marcados | Estado y versión del borrador | Versión del modelo y confianza por campo |
| envío por confirmar | Nada | Aviso «busca en el portal antes de reenviar» | Estado | Intento, error y hora |
| parte enviado | Lo que le comunique la tramitadora | Número de la aseguradora | Estado y número | Quién envió, cuándo y el número |

---

## 5. Inventario de limpieza (se deshace en orden inverso)

| Qué se crea | En qué paso | Si el proceso falla a medias |
|---|---|---|
| Parte en el portal de la aseguradora | 2b | Es externo, así que no lo deshacemos nosotros: **tarea para la jefa de tramitación**, que decide si lo anula o se lo comunica a la aseguradora |
| Número de la aseguradora | 2c | No se borra. Si es erróneo, se anula con motivo |
| Tarea de revisión y envío | 2b | Se cierra como «sustituida» o «cancelada», con motivo |
| Borrador del parte | 2a | Se conserva para reenviar, o se anula con motivo. No se borra en silencio |
| Avisos y tareas del paso 1 | 1 | Se cierran como «sustituida» si se corrige un dato |
| Resultado de la comprobación | 1 | No se borra. Si cambia un dato, se crea una comprobación nueva y la anterior se anula con motivo |
| Expediente | Anterior | Nunca se borra. Queda en un estado con nombre |

Si la limpieza también falla, el caso va a «revisión humana: limpieza pendiente» y se avisa a la jefa de tramitación.

---

## 6. Controles y RACI

| Actividad | Responsable (R) | Rinde cuentas (A) | Consultado (C) | Informado (I) |
|---|---|---|---|---|
| Regla de plazo y póliza | Sistema | Jefa de tramitación | Legal (leg) | Tramitadora |
| Decidir qué hacer si la póliza no está vigente o hay un recibo impagado | Jefa de tramitación | Jefa de tramitación | Legal (leg) | Cliente final, lo informa una persona |
| Revisar y enviar el parte | Tramitadora | Jefa de tramitación | — | — |
| Confirmar un envío dudoso | Tramitadora | Jefa de tramitación | — | — |

---

## 7. Supuestos y preguntas abiertas

| # | Supuesto o pregunta | Dónde se comprueba | Qué pasa si es falso |
|---|---|---|---|
| S1 | Los 7 días son naturales y se cuentan desde que el cliente conoce el siniestro | Legal (leg) | Cambia la regla 1a y sus casos de prueba |
| S2 | No sé si avisar a la correduría cuenta como avisar a la aseguradora a efectos del plazo | Legal (leg) | Si no cuenta, nuestro retraso consume el plazo del cliente y hay que bajar el aviso previo de 2 días |
| S3 | El programa de gestión da el estado de la póliza con solo esos tres valores | Ingeniería (ingj) y el cliente | Se añaden ramas |
| S4 | En el portal se puede buscar un parte por póliza y fecha | Visita al cliente | Si no se puede, «envío por confirmar» necesita preguntar a la aseguradora por teléfono o correo |
| S5 | Cuánto tarda y cuántas veces falla el portal: solo sabemos que «a veces tarda más de un minuto o da error» | Medición en el piloto | Ajustar el plazo de 3 min y los reintentos |
| S6 | La aseguradora acepta el parte por correo como vía alternativa | El cliente y la aseguradora | Sin vía alternativa, solo queda avisar con urgencia |
| S7 | Qué se le dice al cliente cuando hay un recibo impagado o el parte va fuera de plazo | Legal (leg) | Hace falta una plantilla revisada antes del piloto |
| S8 | No hay AS-IS ni línea base, así que no puedo decir qué pasos se eliminan ni cuánto se ahorra | Métricas (kpi) y el AS-IS | No prometo ninguna mejora |

---

## 8. Borrador de la definición (no está activa)

Nombre: REF-SIN-PLAZO-PARTE, versión 1, en borrador. Dueño en Varios: Arquitecto de procesos. Dueña en el cliente: la jefa de tramitación.

| Tarea | Tipo | timeout_s | Intentos | Aprobación |
|---|---|---|---|---|
| comprobar_plazo_poliza | regla | 30 | 3, solo fallos transitorios | — |
| preparar_parte | ia | 120 | 3, solo fallos transitorios | — |
| revisar_y_enviar_parte | humano | 14 400 (4 h laborables) | 1 | Tramitadora, siempre |
| confirmar_envio | humano | 14 400 | 1 | Tramitadora |

Hay 21 casos de prueba (CP-1.1 a CP-1.11 y CP-2.1 a CP-2.10), una por rama, pendientes de pasar a Datos de prueba (dat). La definición no se ha validado con `definiciones.py`, porque no tengo acceso al repositorio. Publicarla lo aprueban los socios (P34).

## Qué necesito de ti, Álvaro

1. ¿Te parece bien empezar con envío manual en el portal (2b) y aplazar que el sistema envíe solo (2d)?
2. ¿Llevo S1, S2 y S7 a Legal (leg) antes de seguir? Cambian la regla y lo que se le dice al cliente.
3. ¿Confirmas 4 h laborables como plazo de revisión? Me lo he inventado y lo tiene que validar el cliente.

Escalados pendientes: Legal (leg) por S1, S2 y S7; Seguridad (sec) e Ingeniería (ingj) por 2d y S4; IA y evaluación (ia) para medir el acierto por campo en 2a; Métricas (kpi) por la línea base; Datos de prueba (dat) por los 21 casos.
