# Revisión de la semana S6 · 28/12/2026 al 3/01/2027

Lo que pide la rutina «Revisión del viernes» ([docs/43](../../43-rutinas-desde-fuera.md)), hecho el viernes 1/01/2027 por la tarde con lo que hay en Git. Compara la semana con la fila S6 de [docs/10](../../10-plan-12-semanas.md#semana-a-semana) y con el [plan del lunes](2026-S6-plan.md).

## En tres líneas

- **El producto cumple:** lo de S6 está hecho y hoy vuelve a pasar sus pruebas. También está hecha la parte de código de S7.
- **De las seis tareas de los socios de esta semana consta una a medias.** De las otras cinco no hay nada apuntado.
- **Queda una semana para el 08/01 y dos para el Control B (15/01).** Nada de lo que falta para llegar es programar.

## Lo que tocaba y cómo está

| Línea | Qué tocaba | Cómo está | Prueba |
|---|---|---|---|
| Producto · hecho cuando | «Acción no autorizada bloqueada; aprobación pausa y reanuda» | 🟢 **Hecho** | `test_puerta.py` y `test_aprobacion_y_parada.py`, repetidas hoy |
| Producto | Catálogo, puerta con lista cerrada, aprobación humana y botón de parada | 🟢 **Hecho** | Las mismas, y `test_capacidades.py` |
| Producto · si da tiempo | Sandbox | ⚪ No se hace | Descartado en el plan del lunes: no hay nada externo que aislar |
| Producto · adelantado de S7 | «Búsqueda desde A nunca devuelve nada de B; todo con cita» | 🟢 **Hecho**, solo con texto | `test_conocimiento_originales.py` y `test_aislamiento.py`, repetidas hoy |
| Empresa y legal | Iniciar trámites | 🔴 **No consta** | Ni cita con el gestor ni abogado. Fecha límite de la forma jurídica: **08/01** |
| Comercial | Una conversación por semana | 🔴 **No consta ninguna** | El [guion](2026-S6-conversacion.md) está listo |

Hoy se han pasado 223 pruebas de lo que aquí se da por hecho, con PostgreSQL: todas bien. Siguen siendo con una **IA simulada**.

## Las tareas del lunes, una a una

| Quién | Tarea | Cómo está |
|---|---|---|
| Juan | Que GitHub vuelva a comprobar | 🟡 Comprueba desde el 29/12 y lo último está en verde. Coincide con que el repositorio pasó a ser **público**; que el pago esté arreglado no consta |
| Juan | Medir la lectura con una IA de verdad | 🔴 No consta. La [guía](../../../processes/referencia-seguros-apertura-siniestros/casos/GUIA-MEDIR.md) se ensayó el 30/12 contra una API falsa |
| Juan | Abrir la demostración en su Mac | 🔴 No consta |
| Álvaro | Cita con el gestor | 🔴 No consta |
| Álvaro | Media hora con alguien que abra siniestros | 🔴 No consta |
| Los dos | Sí o no al Control A, que era el 18/12 | 🔴 No consta |

«No consta» quiere decir que no está en el repositorio. Si se ha hecho, basta con apuntarlo.

## En qué se fue la semana

De lunes a jueves, 53 cambios con contenido, sin contar registros ni archivos generados (repartidos a mano, uno a uno):

| A qué | Cambios |
|---|---|
| La oficina y sus agentes | 32 |
| Documentos, listas e informes | 10 |
| El sistema de siniestros y sus copias | 7 |
| Clubes, un programa nuevo | 3 |
| Pruebas que iban a caducar | 1 |

Además salieron nueve versiones de esclusa.eu (v82 a v90). El viernes, festivo, no hay ninguno.

**Lo que no cuadra:** el plan del lunes decía «nada de programas nuevos esta semana» y el miércoles se abrió Clubes (D-069). Lo pidió Juan y su propio registro avisa de que es otro frente antes del 12/02. Y es la segunda semana seguida en que la mitad o más de los cambios va a algo que el plan no pide: entonces, programas; ahora, la oficina.

**Lo que sí ha avanzado:** de los 32 puntos para el 12/02 hay [13 hechos](../../44-lo-que-falta-12-febrero.md); el 30/12 eran 9. Y el 30/12 Juan aprobó de una vez las decisiones que llevaban semanas en propuesta.

## Riesgos para la semana S7 (4 al 10/01)

| Riesgo | Por qué importa | Qué hacer | Dueño |
|---|---|---|---|
| Llegar al Control B sin medir | El criterio pide extracción, y una IA simulada no extrae: copia lo anotado | Un caso el lunes 4 y los 20 antes del **viernes 8** | Juan |
| Que pase el 08/01 sin gestor | Sin forma jurídica no se puede facturar ni firmar | Llamar el lunes 4, y el mismo día pedir presupuesto al abogado | Álvaro |
| Construir algo que nadie pague | Es el riesgo principal del plan y su protección no ha empezado | Una fecha con alguien que abra siniestros, entre el 7 y el 15/01 | Álvaro |
| El repositorio sigue público | Lleva documentos pensados para dentro | Es la [primera decisión](2026-S6-decisiones.md) | Juan |
| El miércoles 6 es festivo | Quedan cuatro días de trabajo | Nada nuevo en S7: su código ya está | Los dos |

## Qué recortar

- **Otra noche de programar.** No cierra ninguno de los 19 puntos que faltan para el 12/02.
- **Clubes se queda en la demo** hasta hablar con un club.
- Si el viernes 8 no hay medición, lo que ya dice el plan: el panel y las métricas de S10, a lo mínimo.

**Ninguna prueba se recorta.**

## Lo que no se ha podido comprobar

- Lo hecho fuera del repositorio (llamadas, reuniones, papeles, pagos) y las horas de cada uno.
- El sábado y el domingo: esta revisión se cierra el viernes.
- La [hoja del Control B](../../../processes/referencia-seguros-apertura-siniestros/CONTROL-B-HOJA.md) aún dice que D-056 y D-058 son propuesta. Están aprobadas desde el 30/12; hay que corregirla antes del 15/01.
