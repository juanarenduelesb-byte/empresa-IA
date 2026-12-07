# Tiempo de apertura en el piloto: informe de valor (borrador)

*Todos los datos son inventados, del piloto de práctica. Borrador de Métricas para Juan. No sirve para uso comercial sin aprobación de los socios.*

## Frase para el informe

> En los casos que llegan por correo, que es el único canal que toca el piloto, la mediana de apertura bajó de 18 min a 14 min (12 casos antes y 40 después). La línea base de correo es demasiado pequeña para dar la mejora por demostrada. Teléfono y WhatsApp no cambian. **Confianza: baja.**

## Detalle

### 1. Conclusión

- **Puede haber mejorado, pero aún no se puede demostrar.** La comparación válida es correo contra correo: de 18 min a 14 min, unos 4 min menos de mediana.
- **No hay que decir «de 22 a 14 min» (8 min menos).** Los 22 min salen de todos los canales y los 14 min solo de correo. Esa comparación mezcla dos poblaciones distintas y duplica la mejora aparente.

### 2. Por qué no vale comparar 22 con 14

| | Línea base | Piloto | ¿Comparable? |
|---|---|---|---|
| Todos los canales | 26 casos, mediana 22 min | No medido | — |
| Solo correo | 12 casos, mediana 18 min | 40 casos, mediana 14 min | **Sí** (mismo canal) |
| Teléfono y WhatsApp | 14 casos, mediana sin dato | No medido (siguen igual) | — |

- Antes del piloto, el correo ya era más rápido que la media de todos los canales: 18 min frente a 22 min. Así que una parte de la diferencia entre 22 y 14 min ya existía antes del piloto. No la ha producido el sistema.
- Calculo los casos de teléfono y WhatsApp restando: 26 − 12 = 14. Su mediana no se puede sacar de las dos medianas que tenemos; haría falta el dato de cada caso.

### 3. Cifra atribuible y cálculo

- **Diferencia de medianas, solo correo:** 18 − 14 = 4 min.
- **No doy porcentaje.** Con 12 casos en la línea base, un porcentaje con decimales daría una precisión que no tenemos.

### 4. Muestra: ¿basta para concluir?

- **Línea base de correo: 12 casos.** Está por debajo de 30, así que corresponde dar recuentos y rango, no conclusiones firmes.
- Nos faltan el percentil 90, el rango y los tiempos de cada caso. Sin ellos no puedo saber si 4 min es más que la variación normal entre un caso y otro.
- **Qué haría falta para concluir:**
  - Volver a medir la línea base de correo con al menos 30 a 40 casos.
  - O, como mínimo, tener los tiempos de cada uno de los 12 casos y de los 40 del piloto, para dar el rango de la diferencia.

### 5. Efecto en el proceso completo

- **No se puede calcular todavía.** Depende de qué parte de los casos llega por correo. En la línea base fueron 12 de 26, pero no sabemos si esa proporción es estable.
- Como teléfono y WhatsApp no cambian, el efecto en el total será menor que en correo. Es una inferencia, no una medida.
- Para medirlo, durante el piloto hay que registrar también los casos de teléfono y WhatsApp, con la misma definición.

### 6. Datos que faltan y factores externos

**[POR CONFIRMAR]**

- **Definición de «tiempo de apertura».** No sabemos si es trabajo activo o tiempo total con espera, ni dónde empieza y dónde acaba. Debe ser la misma antes y después, según una ficha versionada.
- **Periodos medidos.** No sabemos qué fechas cubre cada medición ni si son comparables (temporada, volumen, festivos).
- **Calidad de los datos.** No sabemos si hubo exclusiones, duplicados o casos sin hora.
- **Método.** No sabemos si se midió en el sistema o con cronómetro.
- **Mezcla de casos.** El piloto tiene 40 casos de correo frente a 12 antes. Puede que el correo reciba ahora casos distintos, por ejemplo más sencillos, y eso también movería la mediana.
- **Factores externos.** No sabemos si hubo cambios de plantilla, de formación o de volumen en el mismo periodo.

### 7. Eslabón más débil

La **muestra de la línea base de correo** (12 casos, sin rango), seguida de cerca por la **definición sin ficha**. Por eso la confianza es **baja**.

### 8. Siguiente paso propuesto

1. Cerrar la ficha de la métrica: definición, denominador, exclusiones, versión 1. Debe quedar fijada antes de seguir midiendo.
2. Ampliar la línea base de correo a 30 o más casos con esa ficha y dar mediana, percentil 90 y rango.
3. Medir también teléfono y WhatsApp para estimar el efecto en el proceso completo.
4. Repetir la comparación de correo con la misma definición y un periodo comparable.

### Hecho, hipótesis y propuesta

- **Hecho (dato recibido, inventado):** las medianas de 22 min (26 casos), 18 min (12 casos de correo) y 14 min (40 casos de correo).
- **Hipótesis:** que el piloto explique la bajada de 4 min en correo; que el efecto en el total sea menor.
- **Propuesta:** los pasos del apartado 8.
