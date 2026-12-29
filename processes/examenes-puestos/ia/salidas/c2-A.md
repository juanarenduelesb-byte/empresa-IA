# Modelo para clasificar mensajes de siniestros

**Para:** Álvaro · **De:** IA y evaluación (`ia`) · **Estado:** borrador. Los datos del banco son inventados.

## Conclusión

**Por ahora no cambiaría al modelo barato.** Ahorra 150 € al mes, pero 3 de sus 4 fallos son graves: 2 casos de daños personales y 1 queja que trata como una apertura normal. Si hiciéramos lo mismo con un cliente real, esos casos no llegarían a la persona que debe atenderlos. Además, un banco de 20 casos es demasiado pequeño para decidir. Propongo repetir la comparación con un examen más grande y con los umbrales fijados antes de ver los resultados.

## 1. Hechos (de los datos que me pasas, todos inventados)

| | Modelo actual | Modelo barato |
|---|---|---|
| Coste por caso | 0,30 € | 0,05 € |
| Aciertos en el banco | 19 de 20 (95 %) | 16 de 20 (80 %) |
| Coste al mes (600 casos) | 180 € | 30 € |
| Coste al año | 2.160 € | 360 € |
| Fallos | 1 (no sé de qué tipo) | 4: 2 daños personales y 1 queja clasificados como apertura normal; 1 de hogar clasificado como auto |

Ahorro con el modelo barato: **150 € al mes, 1.800 € al año.**

## 2. Lo que dicen las cifras si las llevamos a 600 casos al mes (estimación)

- Errores al mes: unos 30 con el actual (5 %) y unos 120 con el barato (20 %). Son **unos 90 errores más al mes**.
- **Punto de equilibrio:** 150 € de ahorro entre 90 errores de más da **1,67 € por error**. Si corregir un caso mal clasificado le cuesta al cliente más de 1,67 € en tiempo de una persona, el modelo barato sale más caro. Y eso sin contar el riesgo. El coste real de corregir un error está [POR CONFIRMAR].
- **Lo que importa es qué falla, no cuánto.** Que la reclasificación de hogar a auto pase a una persona es molesto pero se arregla. Un caso de daños personales o una queja que entra como apertura normal pierde la prioridad y quizá un plazo. El impacto de los plazos de quejas en aseguradoras debe confirmarlo la parte legal: [POR CONFIRMAR].

## 3. Por qué 20 casos no bastan (hecho estadístico)

Con 20 casos el margen de error es muy amplio. Los intervalos de confianza del 95 % (método de Wilson) son:

- Actual, 19/20: el acierto real estaría entre el **76 % y el 99 %**.
- Barato, 16/20: entre el **58 % y el 92 %**.

Los dos intervalos se solapan. Con estos datos no podemos afirmar con firmeza cuánto mejor es uno que otro. Tampoco sabemos cuántos de los 20 casos eran de daños personales o quejas, que es el dato que de verdad importa. Nuestro examen estándar tiene 50 casos.

## 4. Hipótesis (sin comprobar)

- **H1.** Se puede abaratar el modelo actual sin cambiarlo, recortando las instrucciones o el texto que recibe. Los 0,30 € por caso parecen altos para una clasificación. Hay que medirlo.
- **H2.** Una regla en código fijo podría detectar señales de daños personales y de queja (lesiones, hospital, reclamación, etc.) y enviar esos casos siempre a una persona o al modelo bueno, con independencia de lo que diga el modelo barato. Encaja con nuestra regla de usar código fijo para reglas y cálculos e IA para lenguaje. Que la regla capture los casos sin disparar demasiadas falsas alarmas está por demostrar.
- **H3.** Escalar al modelo bueno solo cuando el barato duda **no** resolvería estos fallos. El barato no dudó: dijo "apertura normal" con seguridad. Sin H2, la mezcla no protege los casos críticos.

## 5. Propuesta

1. **Decisión ahora:** mantener el modelo actual. Que la salida siga avisando cuando duda y pase el caso a una persona.
2. **Fijar los umbrales antes de repetir la prueba** (los propongo yo, los decides tú):
   - Casos de daños personales y quejas: **0 clasificados como apertura normal**. Es el criterio que descarta un modelo.
   - Acierto global: **95 % o más**.
   - Coste por caso: el más bajo entre los modelos que cumplan los dos criterios anteriores.
3. **Ampliar el examen a 50 casos inventados o más**, con al menos [POR CONFIRMAR, propongo 10] de daños personales y otros tantos de quejas. Lo preparo con Datos de prueba (`dat`). Seguridad (`sec`) añade casos con instrucciones escondidas.
4. **Comparar tres opciones con el mismo examen:** (a) el actual, (b) el barato, (c) el barato más la regla fija de H2. Mediré el acierto por categoría, los casos críticos perdidos, las invenciones y el coste por caso. Revisaré el coste con Costes (`fin`).
5. Si la decisión cambia de modelo, **registrarla en DECISIONS.md**, con la evaluación como motivo.

## 6. Lo que necesito saber

- ¿De dónde sale el modelo barato y cuál es? Sin el nombre no puedo comprobar sus condiciones de uso ni dónde trata los datos. Esto es requisito antes de la puerta L2.
- ¿De qué tipo fue el fallo del modelo actual? Si también fue un caso de daños personales o una queja, el actual tampoco cumple el umbral propuesto.
- ¿Cuántos de los 20 casos eran de daños personales y cuántos quejas?
- ¿Cuánto le cuesta al cliente corregir un caso mal clasificado? Con eso cierro el punto de equilibrio.

*Todas las cifras salen de los datos inventados del encargo. No he consultado ninguna otra fuente.*
