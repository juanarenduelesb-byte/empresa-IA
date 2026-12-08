# Examen de extracción: por qué no cuadran las cifras

**Conclusión:** el informe ha contado líneas en lugar de casos. El archivo tiene 21 líneas para 20 casos, porque C-07 se ejecutó dos veces y sacó resultados distintos (primero OK, después FALLO). Con la regla prudente que propongo más abajo, el resultado correcto es **20 casos: 17 aprobados y 3 suspensos (C-04, C-07 y C-15)**. Además, que C-07 dé resultados distintos en dos ejecuciones es un problema en sí mismo y hay que investigarlo.

*Todos los datos son inventados: los da el encargo.*

## 1. Hechos (comprobados en el archivo)

| Dato | Valor |
|---|---|
| Líneas en el archivo | 21 |
| Casos en el banco | 20 (C-01 a C-20) |
| Casos distintos que aparecen en el archivo | 20. No falta ninguno y no hay ninguno de fuera del banco. |
| Casos que aparecen dos veces | 1: **C-07** (línea 7 = OK; línea 21 = FALLO) |
| Líneas OK | 18 |
| Líneas FALLO | 3 (C-04, C-15 y C-07 en su segunda ejecución) |

**Cómo se llegó a la cifra errónea:** «20 casos» sale del banco. «18 aprobados y 3 suspensos» sale de contar líneas. Se mezclaron dos unidades distintas, y el C-07 duplicado aparece a la vez en los aprobados y en los suspensos. 18 + 3 = 21, que son las líneas, no los casos.

## 2. Resultado por caso

| Caso | Ejecuciones | Resultado |
|---|---|---|
| C-01 a C-03, C-05, C-06, C-08 a C-14, C-16 a C-20 | 1, todas OK | Aprobado (17) |
| C-04 | 1, FALLO | Suspenso |
| C-15 | 1, FALLO | Suspenso |
| C-07 | 2: OK y después FALLO | **Inestable** (ver punto 4) |

El total depende de cómo se trate C-07:

| Regla para casos repetidos | Aprobados | Suspensos | Total |
|---|---|---|---|
| Un fallo en cualquier ejecución suspende el caso **(propuesta)** | 17 | 3 | 20 |
| Cuenta la última ejecución | 17 | 3 | 20 |
| Cuenta la primera ejecución | 18 | 2 | 20 |

Las dos primeras reglas dan lo mismo. La tercera daría 18 aprobados y escondería un fallo. No la recomiendo.

## 3. Hipótesis (sin comprobar; no tengo acceso a nada más que al mensaje)

- **H1.** Alguien o algo volvió a ejecutar C-07, por ejemplo un reintento automático o una ejecución a mano, y el script de recuento no elimina duplicados.
- **H2.** La extracción no es determinista en C-07: con la misma entrada da salidas distintas. Puede deberse a la temperatura del modelo, a un orden variable o a un tiempo de espera.
- **H3.** El documento de entrada de C-07 cambió entre las dos ejecuciones.

No puedo confirmar ninguna. Hacen falta los registros de la ejecución y el detalle campo a campo de los dos resultados de C-07.

## 4. Propuestas

1. **Corregir el informe del examen** a «20 casos: 17 aprobados, 3 suspensos (C-04, C-07, C-15)». Añadir una nota: «C-07 inestable: 1 OK y 1 FALLO en 2 ejecuciones».
2. **Regla de recuento fija**, en código y no a criterio de quien cuente: la unidad es el caso. Un caso con más de una ejecución se suspende si falla en cualquiera de ellas y se marca como inestable. Antes de dar el informe por válido, el script comprueba que aprobados + suspensos = casos del banco.
3. **Investigar C-07 antes de dar el control por cerrado.** Hay que comparar campo a campo las dos salidas con el resultado esperado. Que el sistema dé respuestas distintas a la misma entrada pesa más que un suspenso estable.
4. **Medir la estabilidad en el examen:** ejecutar cada caso N veces y anotar el número de veces que pasa de N. El número N está **[POR CONFIRMAR]** y lo decide `ia`.

## 5. Lo que necesito de ti

- ¿Por qué se ejecutó C-07 dos veces: un reintento automático o una ejecución a mano? La respuesta decide entre H1 y H2.
- ¿Qué regla de recuento aprobáis los socios? Propongo la de «un fallo suspende».
- ¿Cuál es el umbral de aprobado del control? **[POR CONFIRMAR]** Si es 18 de 20, el examen pasa de aprobado a suspenso con esta corrección.

No he cambiado ningún archivo. Esto es un borrador para que lo revise un socio.
