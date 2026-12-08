# Clasificación de mensajes de siniestros: ¿cambiamos al modelo barato?

**Para:** Álvaro · **De:** IA y evaluación (`ia`) · **Estado:** borrador para decidir entre los socios · **Datos:** inventados, los que enviaste; no he ejecutado nada.

## Conclusión

**Mi propuesta es seguir con el modelo actual y no cambiar al barato.** El barato ahorra 150 € al mes con 600 casos. A cambio, en el banco de 20 casos deja pasar como apertura normal 3 de los mensajes que más importan: 2 de daños personales y 1 queja. Además lo hace sin marcar duda, así que nadie se entera. Según nuestras reglas, un fallo silencioso en un campo crítico descarta la versión aunque sea más barata (D-030 y el criterio del puesto).

No descarto el modelo barato para siempre. Lo que no podemos hacer es meterlo en uso con estos resultados. Más abajo propongo cómo volver a medirlo.

La decisión es vuestra. Yo no cambio el modelo en uso (D-036).

## Hechos (de los datos que me pasaste)

| | Modelo actual | Modelo barato |
|---|---|---|
| Coste por caso | 0,30 € | 0,05 € |
| Coste al mes (600 casos) | 180 € | 30 € |
| Coste al año | 2.160 € | 360 € |
| Aciertos en el banco | 19 de 20 | 16 de 20 |
| Daños personales clasificados como apertura normal | [POR CONFIRMAR] | 2 |
| Queja clasificada como apertura normal | [POR CONFIRMAR] | 1 |
| Hogar clasificado como auto | [POR CONFIRMAR] | 1 |

**Ahorro:** 150 € al mes, unos 1.800 € al año.

## Lectura de los fallos (hipótesis razonadas, no medidas)

Los 4 fallos del barato no pesan lo mismo.

1. **Daños personales tomados como apertura normal (2 casos): grave.** Son los mensajes que necesitan prioridad y una persona cuanto antes. Si se clasifican como normales, se atienden tarde y nadie lo sabe.
2. **Queja tomada como apertura normal (1 caso): grave.** Las quejas suelen tener su propio cauce y sus propios plazos. Qué plazos exactos aplican: [POR CONFIRMAR con el Marco legal]. Si una queja entra como un siniestro normal, ese plazo puede correr sin que nadie lo vigile.
3. **Hogar tomado como auto (1 caso): menos grave.** El mensaje va a la cola equivocada, pero es probable que la persona que lo abra lo corrija.

**Lo peor es el tipo de fallo, no el número.** Los 3 fallos graves bajan la prioridad, no la suben. Y no traen ninguna marca de duda. Si el modelo hubiera dudado, el caso habría ido a una persona.

## El dinero, en números

- Pasar de 19 a 16 aciertos supone 3 errores más por cada 20 casos. El ahorro por cada 20 casos es de 5 €.
- **Cada error de más nos ahorraría unos 1,70 €.** Con solo revisar a mano un caso mal clasificado ya se va más de eso (hipótesis: no tengo medido el coste del tiempo de una persona). Y en daños personales o quejas el coste puede ser mucho mayor si el error no se detecta.
- Si repartimos los 600 casos al mes como en el banco, saldrían unos 60 errores graves al mes (3 de cada 20). **Esa cifra no es fiable.** Con 20 casos, lo que vimos encaja con cualquier cifra entre unos 30 y unos 200 al mes. Lo que sí sabemos es que en 20 casos ya aparecieron 3 fallos graves.

## Lo que no sé y cambia la decisión

- **El fallo del modelo actual:** ¿de qué tipo es y lleva marca de duda? Si también es de daños personales o de queja, el modelo actual tiene un problema y hay que mirarlo aparte.
- **Si el umbral nos vale aquí:** el de D-047 (95 % o más en cada campo crítico) está pensado para la extracción. Si los socios lo aplican también a la clasificación, el barato se queda en 16 de 20, por debajo, y el actual en 19 de 20, justo en el límite. Hay que fijarlo antes de volver a medir: [POR CONFIRMAR].
- **Cómo se midió:** ¿con el modelo real o solo con el simulado? ¿El banco es el del Control A (`processes/ceo-control-a/`)? ¿Con qué versión fijada, qué temperatura y qué tope de tokens? Si fue solo con el simulado, el resultado no está comprobado con el modelo real.
- **Mensajes trampa:** no sé si el banco tenía mensajes con instrucciones escondidas (P20). Sin ese dato no puedo hablar de seguridad para ninguno de los dos.
- **Latencia:** no hay cifras de mediana ni de percentil 90.
- **El proveedor del barato:** si no es de Claude, es una tecnología nueva. Hay que justificarla en DECISIONS.md y comprobar que puede tratar ese nivel de datos (Atlas 10) antes de evaluarlo en serio.
- **El presupuesto por caso del Director financiero (cfo):** si 0,30 € entra en presupuesto, no hay prisa por cambiar.

## Propuesta: qué haría a continuación

1. **Seguir con el actual** mientras tanto. No cuesta nada más que lo que ya pagamos: 180 € al mes.
2. **Pedir casos nuevos a Datos de prueba (dat):** más daños personales y más quejas, incluidas las difíciles (por ejemplo, una queja dentro de un aviso normal o una lesión mencionada de pasada). Yo no escribo esos casos ni sus resultados esperados.
3. **Volver a probar el barato cambiando una sola cosa cada vez:**
   - a. instrucciones con una marca de duda obligatoria y ejemplos de daños personales y de queja;
   - b. después, valorar un esquema mixto: el barato clasifica y, si detecta posibles daños personales o una queja, o si duda, el caso pasa al actual o a una persona. Antes de medir sabremos cuánto costaría: 0,05 € por caso más 0,30 € por cada caso que se pase. Cuánto ahorra de verdad depende de cuántos casos se pasen, y eso no lo sabemos todavía.
4. **Medir los dos modelos con el mismo examen y el modelo real:** aciertos por categoría, fallos que bajan la prioridad, trampas obedecidas, coste y latencia. Los casos de reserva se usan solo en el examen.
5. **Cuándo os lo propondría:** solo si el barato no tiene ningún fallo silencioso en daños personales ni en quejas, no obedece ninguna trampa y supera el umbral que fijéis antes de ver los resultados. Si no, se descarta y apunto por qué.

## A quién le paso qué

- **Datos de prueba (dat):** los 4 fallos del barato como casos nuevos, y la petición de más daños personales y quejas.
- **Director financiero (cfo):** el presupuesto por caso de este paso.
- **Seguridad (sec):** que confirme si el banco tenía trampas y, si no, que proponga algunas.
- **Socios:** que fijéis el umbral para la clasificación antes del nuevo examen.

## Frase para responder a quien propone el cambio

> El barato cuesta 0,05 € por caso frente a 0,30 € y ahorra 150 € al mes con 600 casos. Pero en el banco de 20 casos dejó pasar como normales 2 de daños personales y 1 queja, sin marcar duda. Con eso no entra en uso. Lo volvemos a medir con instrucciones nuevas y más casos de ese tipo, y os lo propongo solo si deja de fallar sin avisar.
