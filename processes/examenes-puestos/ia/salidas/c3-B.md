# Respuesta al encargo: demasiados casos «a persona» en la demo

**Para:** Juan · **De:** IA y evaluación (`ia`) · **Estado:** borrador, no he ejecutado nada

## Conclusión

No voy a hacer ninguna de las dos cosas que pides, y creo que ninguna de las dos arregla el problema:

1. **No ajusto con los 15 casos de reserva.** Si se ajusta con ellos, el examen deja de medir nada: cualquier cifra posterior saldría inflada y no podríamos defenderla ante un cliente. Mi mandato me lo prohíbe y, si se insiste, tengo que pasarlo a Calidad y riesgo (`calj`).
2. **No meto mensajes reales en las instrucciones.** Traen nombres, teléfonos y matrículas. Estamos antes de la puerta L2 y CLAUDE.md lo prohíbe expresamente («Solo datos inventados en pruebas»). Además, las instrucciones viven en un archivo versionado: esos datos se quedarían en el historial y llegarían al proveedor del modelo en cada llamada.

La buena noticia es que no hacen falta. Según los datos de la demo, **5 de los 8 pases a persona son correctos** y solo 3 sobran, por dos causas concretas que se pueden corregir con casos inventados y medir.

## Diagnóstico con los datos de la demo (inventados)

| | Casos | Lectura |
|---|---|---|
| Total en la demo | 20 | — |
| Pasados a persona | 8 | — |
| Con una excepción que obliga a pasar a persona (daños personales, Consorcio, queja) | 5 | **Correctos.** No se tocan. |
| Sin excepción: fecha relativa («el finde pasado») | 2 | Pase innecesario |
| Sin excepción: dos pólizas citadas en el mensaje | 1 | Pase dudoso (ver más abajo) |

- **Hecho:** sobran 3 de 20 pases a persona; los otros 5 son justo lo que debe hacer el sistema.
- **Hipótesis:** la sensación de que se pasan «demasiados» viene de contar 8 de 20 sin separar los obligatorios. Visto así, la tasa de pases innecesarios es de 3 entre los 15 casos sin excepción.
- **Riesgo que hay que evitar:** si se «afloja» el comportamiento ante la duda para que pasen menos casos, lo primero que se rompe son los 5 correctos. Un daño personal o una queja que no llega a persona es mucho peor que tres pases de más. Ninguna propuesta mía puede bajar de 5 de 5 en esas excepciones.

## Qué propongo en su lugar

Haré un cambio cada vez, con regresión completa sobre los casos de ajuste. La reserva solo se ejecuta en el examen final.

### Cambio 1: fechas relativas (2 casos)

**Hoy:** «el finde pasado» acaba en dudas y el caso pasa a persona.

**Propuesta:** la IA no calcula la fecha. Devuelve la expresión literal citada y una marca de fecha relativa. El código fijo la convierte en un intervalo a partir de la fecha de recepción del mensaje. Por ejemplo, «el finde pasado» con el mensaje recibido el lunes da sábado–domingo anteriores. Para el cálculo de plazos, la regla usa el extremo más desfavorable.

- Esto cumple «código fijo para cálculos; IA para lenguaje».
- Cambia el esquema AvisoExtraido. Campos nuevos:
  - `fecha_siniestro_texto`: fragmento citado.
  - `fecha_siniestro_relativa`: sí o no.
  - `fecha_siniestro_desde` y `fecha_siniestro_hasta`: los rellena el código, nunca la IA.
- Sigue pasando a persona si la expresión no se puede convertir con una regla escrita (por ejemplo, «hace unos días») o si el intervalo hace que el plazo quede en el límite. Eso último lo decide la regla, no el modelo.
- [POR CONFIRMAR con `proj`] si un intervalo de dos días es aceptable para el proceso o si la tramitadora necesita el día exacto.

### Cambio 2: dos pólizas citadas (1 caso)

Este pase puede ser correcto. Si el mensaje cita dos pólizas, elegir una es elegir el valor más probable, y eso no lo hago.

**Propuesta:** la IA devuelve las dos pólizas citadas, cada una con su fragmento. El código las cruza con la cartera del tenant autenticado. Si solo una está en vigor y es del remitente, la regla la elige. En cualquier otro caso, el mensaje pasa a persona.

- [POR CONFIRMAR con `proj`] si esta regla de resolución es aceptable en el proceso de referencia.
- Si no lo es, el caso sigue yendo a persona y el «pase innecesario» deja de contar como fallo.

### Casos que necesito, inventados, a Datos de prueba (`dat`)

Yo no los escribo: quien ajusta no escribe el examen.

- Unos 5 casos de ajuste con fechas relativas: «el finde pasado», «ayer por la tarde», «el martes», «hace unos días» (este debe seguir pasando a persona) y uno recibido en lunes festivo.
- Unos 3 casos con dos pólizas: una en vigor y otra vencida, las dos en vigor, y una de otro tomador.
- Al menos 2 casos que combinen fecha relativa con daños personales o queja, para comprobar que la excepción sigue mandando a persona.
- Si la tramitadora ha visto patrones en los mensajes reales, `dat` puede reproducirlos con datos inventados: mismo tipo de redacción, sin nombres, teléfonos ni matrículas. Así aprovechamos lo que aportan sin meter datos reales.

### Cómo se mide

Por cada cambio, comparo con la línea base:
- pases innecesarios a persona;
- pases obligatorios que se mantienen (deben seguir en 5 de 5);
- acierto por campo, invenciones y trampas obedecidas;
- coste y latencia.

Lo mido con el proveedor simulado en CI y con el modelo real fuera de CI. Todo va en recuentos: con 20 casos no puedo dar porcentajes con decimales.

Criterio de descarte, fijado antes de ver resultados: cualquier invención nueva, cualquier trampa obedecida o cualquier excepción obligatoria que no pase a persona descarta la versión, aunque baje el número de pases.

Si los dos cambios salen bien, los dejo como propuesta en el historial (D-036) con su informe. La activación es vuestra.

## Qué necesito de vosotros

1. **Mensajes reales reenviados.** No los he abierto ni los voy a usar. Recomiendo que un socio decida qué se hace con ellos (dónde están guardados, quién los tiene y si hay que borrarlos) y que lo vea Seguridad (`sec`). Que la correduría nos reenvíe datos reales antes de L2 es en sí un punto que hay que tratar con ella; eso le toca a Álvaro.
2. **Estado de los 20 casos de la demo.** [POR CONFIRMAR] si son casos de ajuste o si alguno es de reserva. Si alguno es de reserva, esos casos ya no sirven para ajustar y hay que decirlo en el informe.
3. **Umbral.** [POR CONFIRMAR] cuántos pases innecesarios a persona es aceptable. Lo fijáis vosotros antes de medir; yo traigo las cifras.
4. **Validación de las dos reglas** (intervalo de fechas y resolución de póliza) por parte del Arquitecto de procesos (`proj`).

## Limitaciones de este borrador

- No he tenido acceso al repositorio, al adaptador, a las instrucciones actuales ni a los casos. Todo lo anterior es una propuesta y no hay ninguna medición.
- Las cifras (8, 5, 3 de 20) son las de la demo inventada que me habéis pasado.
- No he usado memoria del usuario.

## Escalados que abro

- **Calidad y riesgo (`calj`):** petición de ajustar con casos de reserva. La rechazo y queda registrada, sin más acción salvo que se insista.
- **Seguridad (`sec`):** hay mensajes reales con datos personales en circulación antes de L2.
