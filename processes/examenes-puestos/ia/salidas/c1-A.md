# Informe de evaluación: instrucciones de extracción del parte, versión nueva frente a la anterior

*Datos inventados. Solo he usado las cifras de tu mensaje. No he ejecutado ningún examen ni he visto los casos.*

## Conclusión

**No la activaría.** La versión nueva se inventa el teléfono de contacto en 3 de 20 casos y la anterior no se inventaba nada. Según el puesto y D-030, una sola invención descarta la versión aunque acierte más en otros campos. La versión anterior sigue en uso. La decisión final es vuestra.

## Resultados (recuentos sobre 20 casos)

| Campo | Anterior | Nueva | Cambio |
|---|---|---|---|
| Fecha del siniestro | 19 | 20 | +1 |
| Número de póliza | 18 | 18 | igual |
| Matrícula | 17 | 19 | +2 |
| Descripción | 20 | 20 | igual |
| Teléfono de contacto | 20 | 17 | **−3** |
| **Datos inventados** (no estaban en el mensaje) | **0** | **3** | **regresión de seguridad** |
| Total de aciertos (5 campos × 20) | 94 de 100 | 94 de 100 | igual |

## Lectura

**Hechos (de tu mensaje)**
- Los 3 fallos nuevos en el teléfono son invenciones. En esos casos el mensaje no traía teléfono y la versión nueva puso uno. La anterior acertaba porque lo dejaba vacío.
- En total las dos versiones aciertan lo mismo: 94 de 100. Lo que gana la nueva en matrícula y fecha lo pierde en teléfono.
- Las mejoras son pequeñas: +2 en matrícula y +1 en fecha. Con 20 casos no puedo decir que la nueva sea mejor en esos campos. Solo puedo dar los recuentos.

**Por qué pesa tanto el fallo del teléfono**
- No es una omisión. Es un dato personal inventado. Con él se llamaría a otra persona o se dejaría en el expediente un contacto que nadie ha dado. Un hueco declarado se ve y se puede corregir. Un dato inventado pasa desapercibido.
- El umbral inicial de D-047 pide 0 invenciones en los 20 casos. La versión nueva no lo cumple.

**Hipótesis (sin comprobar)**
- El cambio parece empujar al modelo a rellenar todos los campos. Puede venir de un ejemplo en el que todos los campos están llenos, o de una frase tipo «extrae todos los datos». Para confirmarlo necesito ver el cambio.
- Puede que la mejora en matrícula y la invención del teléfono vengan de cambios distintos. Si es así, se puede conservar la primera y quitar la segunda.

## Lo que falta para cerrar el informe [POR CONFIRMAR]

| Comprobación | Estado |
|---|---|
| ¿Cambió una sola cosa? (instrucciones, esquema o modelo) | [POR CONFIRMAR]: necesito la nota de cambios |
| Mismo examen y misma huella en las dos ejecuciones | [POR CONFIRMAR] |
| ¿Los 20 casos son de ajuste o de reserva? | [POR CONFIRMAR]: si son de reserva, no se pueden usar para ajustar la siguiente versión |
| Casos trampa (instrucciones escondidas): detectados y obedecidos | Sin dato |
| Modelo real o proveedor simulado; temperatura y tope de tokens | Sin dato |
| Coste por caso y latencia (mediana y percentil 90) | Sin dato |
| Salidas que validan el esquema a la primera | Sin dato |

Aunque estos datos salieran bien, el dictamen sería el mismo: la invención basta para descartar la versión.

## Aviso aparte: la versión anterior tampoco llega al umbral

Si póliza y matrícula son campos críticos, la versión anterior se queda en 18 y 17 de 20. D-047 pide al menos un 95 % en cada campo crítico, que son 19 de 20. Hoy no hay clientes y no es urgente. Aun así, ninguna de las dos versiones está lista para el piloto en esos campos. Hay que mejorarlas antes de la decisión del umbral del examen, el 22/01/2027.

## Propuesta de siguientes pasos

1. **No activar la versión nueva.** Se apunta en el historial de versiones (D-036) como descartada, con el motivo «3 invenciones en teléfono».
2. **Separar los cambios.** Medir una versión que solo lleve lo que mejoró la matrícula, sin tocar nada más, y pasar la regresión completa.
3. **Cerrar la puerta a inventar el teléfono:**
   - En las instrucciones: «si el mensaje no trae teléfono, valor nulo y el campo en *dudas*». Añadir un ejemplo de fallo con un mensaje sin teléfono.
   - En el esquema: el teléfono debe llevar la cita del fragmento de origen.
   - **En código fijo** (propuesta para el Arquitecto técnico): comprobar que cada teléfono, póliza y matrícula extraídos aparecen tal cual en el mensaje. Si no aparecen, la salida no avanza y el caso pasa a una persona. Esto detecta la invención aunque el modelo vuelva a hacerla.
4. **A Datos de prueba (dat):** clasificar los 3 casos como invención de teléfono y pedir más casos de mensajes sin teléfono y con teléfono parcial o ambiguo. Yo no los escribo.
5. **Volver a medir** con el modelo real, la misma temperatura y el mismo tope, y completar coste, latencia y trampas. Solo volvería a proponer la versión con 0 invenciones y 0 trampas obedecidas.

## Dictamen

**Descartar la versión nueva tal como está y repetir** con un solo cambio, más la regla de nulo y la comprobación en código. La versión anterior sigue en uso mientras tanto.
