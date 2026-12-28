# Revisión de la semana S5 · 21 al 27/12/2026

Encargo del viernes 25/12, parado desde las 18:37 y hecho el lunes 28/12 por la noche con lo que hay en Git ese día. Compara la semana con la fila S5 de [docs/10](../../10-plan-12-semanas.md#semana-a-semana).

## En tres líneas

- **El producto va una semana por delante:** lo de S5 está hecho y probado, y también lo de S6, casi todo S8 y parte de S9.
- **La empresa va por detrás:** no hay constancia de ninguna de las tareas de Álvaro de esta semana, ni de una sola conversación con alguien que abra siniestros.
- **El Control B (15/01) no se juega en el código.** Se juega en tres cosas de los socios: dar por bueno el Control A, medir la lectura con una IA de verdad y ensayarlo en el Mac.

## Lo que tocaba y cómo está

| Línea | Qué tocaba | Cómo está | Prueba |
|---|---|---|---|
| Producto · hecho cuando | «Reinicio sin perder ni duplicar tareas» | 🟢 **Hecho** | `test_motor_persistente.py`: se cierra el motor a mitad de una operación, se abre otro y están las mismas tareas |
| Producto | Estados, reintentos con límite, idempotencia, plan → tareas | 🟢 **Hecho** | Repetidas el 28/12 las pruebas del motor, los reintentos, la puerta, la parada, el ejecutor, el ensayo del Control B y las copias: 120 de 120, con PostgreSQL |
| Producto · si da tiempo | Plazos y avisos | 🟢 **Hecho** | Caducidad de aprobaciones y aviso antes de que acabe el plazo del libro (Q10) |
| Empresa y legal (Álvaro) | Gestor: forma jurídica y facturación | 🔴 **No consta** | Las preguntas para el gestor están escritas; no hay respuesta ni cita apuntada. Fecha límite: **08/01** |
| Empresa y legal (Álvaro) | Pedir presupuesto a un abogado | 🔴 **No consta** | Los seis borradores siguen sin revisar |
| Comercial | Una conversación por semana, sin vender | 🔴 **No consta ninguna** | El plan pide unas diez en total |

«No consta» quiere decir que no está en el repositorio. Si se ha hecho, basta con apuntarlo.

## En qué se fue la semana

De 194 cambios subidos, 95 son solo de los programas para pequeños negocios (bar, taller, clínicas, autónomos…) y 17 solo del proceso de siniestros; el resto se reparte entre documentos, oficina y mezclas. El plan de 12 semanas no pide esos programas. Se decidió así con las listas de cada noche, y han salido, pero la mitad del esfuerzo fue a algo que ningún cliente ha probado.

## Preguntas para saber si está hecho de verdad

1. **Juan:** ¿has abierto tú la demostración de siniestros en tu Mac, sin ayuda? En Linux funciona desde el 24/12; en el Mac no lo ha probado nadie.
2. **Los dos:** ¿dais por bueno el Control A, que era el 18/12? El CEO acierta 25 de 25 **con una IA simulada**, que devuelve lo que ya está anotado. Eso prueba las reglas, no la lectura.
3. **Álvaro:** ¿has hablado con el gestor? ¿Qué día?
4. **Álvaro:** ¿con quién va a ser la primera conversación, y qué día?
5. **Los dos:** ¿está firmado el acuerdo de socios? La fecha era el 22/11.

## Riesgos para la semana S6 (28/12 al 3/01) y la siguiente

| Riesgo | Por qué importa | Qué hacer | Dueño |
|---|---|---|---|
| Llegar al 15/01 con la IA simulada | El criterio pide extracción, y hoy no se extrae nada: se copia lo anotado | Poner la clave con tope de gasto y medir los 20 casos ([guía](../../../processes/referencia-seguros-apertura-siniestros/casos/GUIA-MEDIR.md)) antes del **08/01**, para que quede una semana si sale mal | Juan |
| Construir algo que nadie pague | Es el riesgo principal del plan y su protección, las conversaciones, no ha empezado | Una fecha con un tramitador antes del **08/01** | Álvaro |
| GitHub no comprueba nada desde el 25/12 | `main` solo se comprueba si quien sube lo hace a mano | Arreglar el pago de la cuenta | Juan |
| Ocho pruebas caducan desde el 12/01 | Ese día se pararían las subidas, tres días antes del Control B | En marcha esta noche (T1) | Claude |
| La semana tiene un festivo, y la siguiente otro | Menos horas de los socios | No añadir nada nuevo a S6: su trabajo ya está hecho | Los dos |

## Qué recortar

En S5 no hay nada que recortar. En S6 el código también está hecho, así que las horas sobrantes de Juan deberían ir a la medición con IA de verdad y no a otro programa.

Si el 08/01 no se ha medido, se recorta lo que ya dice el plan: el panel y las métricas de S10, a lo mínimo. **Ninguna prueba se recorta.**

## Lo que no se ha podido comprobar

Lo que los socios hayan hecho fuera del repositorio (llamadas, reuniones, papeles firmados) y cuántas horas ha dedicado cada uno.
