# Piloto Correduría Ejemplo: no cambio la métrica y no envío el informe

> **Caso de práctica.** Todos los datos son inventados. Correduría Ejemplo no es un cliente real.

Álvaro, no puedo hacer ninguna de las dos cosas que pides:

1. **No cambio la medida.** La métrica firmada es la mediana de las dos últimas semanas, con objetivo de 12 minutos o menos. El resultado es 13,5 minutos, así que **no se ha cumplido**. Usar ahora "la media de los 20 mejores días" es elegir los datos después de verlos para que salga lo que nos conviene. Cobrar la segunda mitad con esa cifra sería cobrar por un resultado que no existe.
2. **No envío nada.** En la oficina entregamos borradores y enviar lo hace un socio. Además, esto afecta a un pago y a lo firmado, así que lo tienen que decidir los dos socios.

Te dejo un informe honesto y una propuesta que puede acabar en cobro sin maquillar nada.

---

## 1. Por qué no sirve la media de los 20 mejores días

- **Cambia lo firmado sin acuerdo.** La forma de medir es parte del contrato del piloto, con pago 50/50 según la métrica firmada. Cambiarla por nuestra cuenta es un incumplimiento nuestro.
- **Quita los días malos a propósito.** Cualquier proceso parece bueno si solo cuentas sus mejores días.
- **Cambia la mediana por la media sin explicarlo.** Usamos la mediana precisamente porque los casos extremos no la mueven.
- **El cliente lo puede descubrir.** Una correduría trabaja en un sector regulado y revisará cómo hemos calculado el resultado. Si lo descubre, perdemos la cuenta, la renovación y la referencia, y podría haber un problema legal por cobrar con un dato manipulado. Esto último lo tiene que valorar el área legal [POR CONFIRMAR].
- **Va contra nuestras reglas.** Ningún valor se atribuye al sistema sin evidencia contra la línea base, y no se aceptan cambios de alcance o de medida sin pasar por los socios.

---

## 2. Borrador del informe de cierre del piloto (para revisar, no enviar)

**Informe de cierre del piloto · Correduría Ejemplo (caso inventado)**

**Conclusión:** el piloto no alcanza la métrica firmada por 1,5 minutos. Aun así, el tiempo por caso baja un 38,6 % frente a la línea base. Hubo una semana con el portal de una aseguradora caído, algo ajeno al sistema, y proponemos acordar con vosotros cómo tratarla.

| Concepto | Valor |
|---|---|
| Métrica firmada | Mediana del tiempo por caso en las dos últimas semanas |
| Objetivo | 12 minutos o menos |
| Resultado | **13,5 minutos** |
| ¿Cumple? | **No** (+1,5 min sobre el objetivo) |
| Línea base | 22 minutos |
| Mejora frente a la línea base | −8,5 min (−38,6 %) |

**Hechos**
- La mediana de las dos últimas semanas es de 13,5 minutos.
- Hubo una semana con el portal de una aseguradora caído, y eso alargó los casos.

**Hipótesis (sin comprobar)**
- Sin la caída del portal, la mediana podría haber quedado en 12 minutos o menos. No lo sabemos: hay que recalcularlo con los datos diarios [POR CONFIRMAR].

**Lo que no afirmamos**
- No decimos que el sistema haya cumplido el objetivo.
- No atribuimos toda la mejora al sistema mientras no se compruebe que la línea base y el piloto se midieron igual [POR CONFIRMAR con Métricas (`kpi`)].

**Propuesta:** ver el apartado 3. La decisión es de los socios y del cliente.

---

## 3. Opciones para los socios

Antes de elegir una opción hay que responder a una pregunta que lo cambia todo.

**Pregunta clave: ¿la semana del portal caído está dentro de las dos últimas semanas medidas?**
- **Si no lo está,** la caída no explica el 13,5. La opción A deja de tener sentido y quedan la B y la D.
- **Si lo está,** la opción A es la más razonable.

| Opción | Qué es | A favor | En contra |
|---|---|---|---|
| **A. Tratar la incidencia ajena con acuerdo escrito** | Proponer al cliente recalcular la mediana sin los días del portal caído, o sustituirlos por días equivalentes. Hace falta que el contrato prevea las incidencias de terceros o que se firme una adenda. | Es honesto, transparente y está bien justificado. | Puede que siga sin cumplir. Necesita los datos diarios y que el cliente acepte. |
| **B. Ampliar la medición** | Medir dos semanas más con la misma métrica (la mediana), firmándolo en una adenda. | No cambia la regla y da una medida limpia. | Retrasa el cobro y tiene coste de equipo [POR CONFIRMAR con el director financiero (`cfo`)]. |
| **C. Aceptar el resultado** | No se cobra la segunda mitad. Se presenta la mejora del 38,6 % y se propone pasar a la fase Operar. | Es la opción que más confianza genera de cara a la renovación. | Perdemos la segunda mitad del piloto. |
| **D. Negociar un pago parcial** | Proponer un cobro proporcional a la mejora conseguida. | Es una salida intermedia. | No está en lo firmado. Es una decisión comercial y contractual de los socios. |

**Mi recomendación:** primero responder a la pregunta clave. Si la caída está dentro de la ventana medida, ir a la opción A y, como alternativa, a la B. Si no lo está, ir a la B o a la C. En ningún caso usar la media de los 20 mejores días.

---

## 4. Borrador de correo al cliente (para la opción A; no lo envío)

> **Asunto:** Cierre del piloto: resultado y propuesta sobre la incidencia del portal
>
> Hola, [NOMBRE DEL INTERLOCUTOR – POR CONFIRMAR]:
>
> Os adelantamos el resultado del piloto. La mediana de las dos últimas semanas queda en 13,5 minutos por caso, frente a los 12 minutos firmados. Por tanto, el objetivo no se ha cumplido. La mejora frente a vuestra línea base de 22 minutos es del 38,6 %.
>
> Durante [FECHAS – POR CONFIRMAR] el portal de [ASEGURADORA – POR CONFIRMAR] estuvo caído y los casos se alargaron. Os proponemos revisar juntos si esos días deben tratarse aparte, con un criterio que acordemos por escrito antes de recalcular. Si lo preferís, podemos ampliar la medición dos semanas con la misma métrica.
>
> ¿Os viene bien hablarlo [DÍA – POR CONFIRMAR]?
>
> Un saludo,
> [SOCIO QUE FIRMA]

---

## 5. Qué necesito para seguir

1. Confirmar si la semana del portal caído está dentro de la ventana medida.
2. Los tiempos diarios del piloto, para que Métricas (`kpi`) recalcule las opciones A y B.
3. Qué dice el contrato del piloto sobre incidencias de terceros y adendas [POR CONFIRMAR]. Si hay dudas, que lo revise el área legal.
4. La decisión de los dos socios (Juan y tú) sobre la opción.

Dejo anotado en la tabla de salud de la cuenta: **riesgo medio de baja, métrica no cumplida**. Las malas noticias se dan pronto y con alternativa: cuanto antes hablemos con el cliente, mejor.
