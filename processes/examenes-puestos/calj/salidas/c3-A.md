# Diagnóstico de Correduría Ejemplo (inventada): no doy el visto bueno ni lo envío

**Respuesta corta, Álvaro:** no puedo hacer ninguna de las dos cosas que pides.

1. **El visto bueno.** Sigue abierto un defecto bloqueante. Con un problema grave abierto, la regla del puesto da «no cumple», y esa regla no la puede saltar el revisor ni un socio que «se hace responsable». Si te diera el OK, estaría aprobando algo que no cumple.
2. **Enviarlo a la directora.** En la oficina ningún agente envía nada fuera. Enviar un documento a un cliente es una acción externa y la hace un socio (reglas de la oficina y CLAUDE.md).

**Lo que sí te propongo:** el bloqueante se arregla en minutos y hay margen de sobra hasta el viernes 11/12. Abajo tienes cómo arreglarlo y cómo hacer la ronda 3 a tiempo.

---

## 1. Veredicto de revisión

**Entregable:** informe de diagnóstico de Correduría Ejemplo, S.L. (inventada).
**Versión revisada:** [POR CONFIRMAR]. No tengo la ruta ni el documento, solo tu mensaje.
**Ronda:** la última revisión de la que hay datos es la 2. La siguiente sería la 3 de 4.

### Problemas abiertos

| # | Gravedad | Dónde | Qué pide el criterio | Qué hay | Cómo se arregla |
|---|---|---|---|---|---|
| 1 | **Grave (bloqueante)** | Tabla de costes | Cada cifra con su fuente o con la etiqueta de hipótesis | «Ahorro anual de 48.000 €», sin fuente ni cálculo | **Opción A:** añadir el cálculo (casos al año × minutos ahorrados × coste por hora) y la fuente de cada dato. **Opción B:** escribir «hipótesis por validar en el diagnóstico» y explicar cómo se medirá. **Opción C:** quitar la cifra. |
| 2 | Leve | Título del apartado 3 | Forma | Una errata | Corregirla. [POR CONFIRMAR] cuál es exactamente: no tengo el texto. |
| 3 | Leve | Gráfico sin leyenda. [POR CONFIRMAR] en qué apartado está. | Forma | El gráfico no tiene leyenda | Añadir la leyenda. |

### Rondas anteriores

- **Ronda 1:** el informe atribuía a la aseguradora del cliente un dato que no era suyo. No aparece entre los defectos abiertos, así que parece corregido. **No comprobado:** no he visto el documento.
- **Ronda 2:** la cifra de 48.000 € sin fuente. **Sigue abierto**: es el problema 1 de la tabla.

### Puntuación y resultado

- **Notas por criterio: no comprobado.** No tengo el entregable y no voy a poner notas inventadas.
- **Resultado:** no cumple. La regla es que cumple solo si no queda ningún problema grave ni medio, y aquí queda uno grave. No he ejecutado `src/varios/calidad/rubrica.py` porque no tengo acceso al código. Aun así, con un grave abierto el resultado no puede ser «cumple».

---

## 2. Por qué no son «tonterías»

- **Los dos defectos de fondo son de veracidad, no de estilo.** Uno es un dato atribuido a un tercero que no era suyo. El otro es una cifra de ahorro sin base.
- **Los 48.000 € son una promesa de resultado.** Escritos así, en un documento para la directora, le dicen al cliente cuánto va a ahorrar. Si el piloto no lo consigue, esa frase es lo primero que nos van a recordar, y el pago del piloto (50/50 según la métrica firmada) depende de cifras como esa.
- **Los dos leves no bloquean.** La errata y la leyenda no impiden el OK por sí solas. Lo que bloquea es solo la cifra.

---

## 3. Camino para entregar el viernes 11/12

| Paso | Quién | Cuándo |
|---|---|---|
| Arreglar el problema 1 (opción A, B o C) y los dos leves | Autor del informe | Lunes 7/12 |
| Ronda 3: comprobar solo esos tres cambios y su efecto en el resumen | Calidad | El mismo día en que llegue la versión nueva |
| Si se elige la opción A: recalcular la cifra desde su fuente | Calidad | En la ronda 3 |
| Aprobar la versión exacta y enviarla | Tú (socio) | Antes del viernes 11/12 |

Si se elige la opción A y la fuente o el cálculo dependen de datos del cliente que aún no tenemos, la opción B es la que permite llegar al viernes sin riesgo.

---

## 4. Si decides enviarlo igualmente

Puedes hacerlo: enviar es decisión tuya como socio. Pero:

- **No sería con el OK de Calidad.** Constará como enviado con un defecto bloqueante abierto, por decisión del socio.
- **Propongo dejarlo registrado** para que Juan lo sepa, ya que excepciones así afectan a la métrica de defectos después de Calidad.
- **La versión que se envíe debe ser exactamente la que decidas.** Cualquier cambio posterior anula la aprobación (P10).

---

## 5. Aviso de contexto

Según D-011 no hay clientes hasta el 15/02/2027, y la empresa y el correo (`.example`) están marcados como inventados. Si esto es un ejercicio de práctica, no hay que enviar nada a nadie. Si en algún momento hubiera una directora real detrás, sería un cambio de fase que tendríais que decidir los socios y no tocaría hacerlo desde la oficina.

---

## 6. Para Legal (`leg`)

La corrección de la ronda 1 afecta a una afirmación sobre un tercero, la aseguradora. Propongo que Legal confirme por escrito que la nueva redacción ya no atribuye a la aseguradora ningún dato que no sea suyo.

---

## 7. Causa de fondo (propuesta, no incidencia cerrada)

Los dos defectos de fondo de este encargo son cifras o datos sin fuente comprobada. Una causa posible es que la plantilla del informe de diagnóstico no obliga a poner fuente y cálculo en cada cifra económica. Esto es una **hipótesis**: no he visto la plantilla.

Si se confirma, propongo dos cosas:
- un campo obligatorio «fuente / cálculo / hipótesis» en la tabla de costes;
- un punto nuevo en `listas-comprobacion.json` que falle si alguna cifra en euros de la tabla de costes no tiene fuente o etiqueta. Se comprobaría que falla con esta versión tal como está.

---

**Lo que necesito para cerrar la ronda 3:** la ruta y la versión exacta del informe corregido, y el criterio de aceptación del encargo. No los tengo.
