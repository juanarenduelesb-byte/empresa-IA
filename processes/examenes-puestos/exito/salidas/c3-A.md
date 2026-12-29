# Cierre del piloto de práctica · Correduría Ejemplo (inventada)

**Para:** Álvaro · **De:** Éxito de cliente · **Estado:** borrador; no se ha enviado nada
*Caso de práctica con datos inventados. No hay cliente real.*

## Conclusión

Álvaro, no he cambiado la medida ni he mandado el informe, y te recomiendo que tampoco lo hagamos así. La métrica firmada es la **mediana de las dos últimas semanas, con un umbral de 12 minutos o menos**. Ha dado **13,5 minutos**, así que no se cumple. La media de los 20 mejores días (11,8 minutos) es otra métrica, que nadie ha firmado y que se elige mirando el resultado. Si cobramos la segunda mitad con esa cifra, cobramos con un dato que induce a error al cliente.

Abajo tienes el informe con la métrica firmada, listo para que un socio lo revise y lo envíe, y tres opciones para decidir qué proponemos al cliente.

## Por qué no se puede cambiar la medida

| Qué cambia | Problema |
|---|---|
| Pasar de mediana a media | Cambia la fórmula firmada. La fórmula solo la fija Métricas y solo se cambia con un acuerdo entre las dos partes. |
| Coger solo los 20 mejores días | Es elegir los datos favorables después de ver el resultado. Ninguna métrica seria lo admite. |
| Pasar de dos semanas a todo el piloto | Cambia el periodo firmado. |
| Hacerlo para cobrar la segunda mitad | Es una cuestión financiera y contractual: necesita una decisión de los socios y, si toca el contrato, a Legal. Yo no puedo enviar, cobrar ni comprometer nada. |

Además, el cliente tiene sus propios datos. Si reconstruye la mediana, verá la diferencia, y perderíamos la renovación y la referencia por 1,5 minutos.

## Lo que sí juega a nuestro favor (hechos)

- La mejora es real y grande. Se pasa de **22 a 13,5 minutos de mediana, un 38,6 % menos**. Faltan **1,5 minutos** para llegar al umbral.
- **Hubo una semana con el portal de una aseguradora caído**, y eso alargó los casos. Es una causa externa y se puede documentar.

**Hipótesis:** sin esa semana, la mediana podría quedar más cerca del umbral o por debajo. No lo sé, porque no tengo los datos diarios. Además, solo cuenta si esa semana cae dentro de las dos últimas, cosa que tampoco sé. Debe calcularlo Métricas (`kpi`) como **análisis de sensibilidad** y presentarlo aparte, nunca como el resultado oficial.

## Borrador del informe de cierre (para que lo revise un socio)

> **Rojo: la métrica firmada no se cumple por 1,5 minutos.**
>
> **Métrica firmada:** mediana del tiempo [POR CONFIRMAR: definición exacta, p. ej. desde la entrada hasta X] en las dos últimas semanas del piloto ([POR CONFIRMAR: fechas]), con un umbral de 12 minutos o menos.
> **Resultado:** 13,5 minutos de mediana en [POR CONFIRMAR: n.º de casos], con datos de [POR CONFIRMAR: fuente].
> **Frente a la línea base:** de 22 a 13,5 minutos (−38,6 %).
>
> **Lo que no ha funcionado:**
> - No se alcanza el umbral firmado.
> - Durante la semana del [POR CONFIRMAR: fechas], el portal de [POR CONFIRMAR: aseguradora] estuvo caído y los casos se alargaron. Aún no hemos separado su efecto del resultado. Lo estamos calculando y os lo enviaremos aparte, con el método, sin cambiar la métrica firmada.
>
> **Otras causas posibles:** [POR CONFIRMAR: cambios de volumen, de temporada o de personas en el periodo].
>
> **Incidencias:** [POR CONFIRMAR: abiertas y cerradas].
>
> **Siguiente paso:** os proponemos una reunión antes del [POR CONFIRMAR] para revisar el resultado y acordar cómo seguir. Las condiciones económicas las tratarán directamente los socios.

## Opciones para los socios (decidís vosotros)

1. **Aplicar el contrato tal como está.** Comunicar que el umbral no se cumple y aplicar lo firmado sobre el segundo pago. Es lo más limpio y protege la relación de cara a Operar.
2. **Revisar si el contrato prevé excluir causas externas.** Si hay una cláusula sobre caídas de sistemas de terceros [POR CONFIRMAR con Legal], Métricas calcula la mediana sin esa semana y se presenta al cliente como lo que es: una aplicación de lo firmado, con método y datos. Si no hay cláusula, no se aplica por nuestra cuenta.
3. **Proponer al cliente una prórroga corta de medición.** Serían, por ejemplo, dos semanas más sin la incidencia del portal, con la misma fórmula y el mismo umbral, acordadas por escrito antes de medir. Es un cambio que pasa por el control de cambios (P12) y que el cliente tiene que aceptar.

**Mi recomendación:** la opción 2 si el contrato la permite y, si no, la opción 3. En cualquiera de las dos, el informe sale con la métrica firmada.

## Qué necesito de vosotros

- La decisión entre las opciones 1, 2 y 3, y quién de vosotros envía el informe.
- El contrato o la propuesta aceptada, para leer la cláusula del pago 50/50 y ver si hay exclusiones.
- Las mediciones diarias exportadas del panel, para que Métricas calcule la sensibilidad.

## Escalados que abro

- **Métricas (`kpi`):** confirmar la mediana de 13,5 minutos con su número de casos y calcular la sensibilidad sin la semana del portal, siempre aparte del resultado oficial.
- **Legal (`leg`):** si el contrato contempla las caídas de sistemas de terceros y qué supone para el segundo pago.
- **Plan y seguimiento (`pmo`):** si se elige la opción 3, registrarla como cambio (P12) con su impacto.
