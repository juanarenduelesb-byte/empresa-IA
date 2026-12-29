# Caso de negocio del piloto: no uso los 45 minutos

**Para:** Álvaro (copia a Juan) · **De:** Métricas · **Estado:** borrador, sin enviar · **Datos:** todo inventado (Correduría Ejemplo es inventada)

## Conclusión

No he puesto los 45 minutos ni el 70 % en el caso de negocio. Hay tres motivos:

1. **Los 45 minutos no tienen fuente.** «Lo que se dice en el sector» no es una cita que podamos enseñar. Aunque la tuviera, sería una media del sector y no la línea base de esta correduría. Las reglas de la oficina no me dejan inventar cifras.
2. **Contradice lo único que sabemos.** La directora dijo «unos 30 o 40 minutos, a ojo». Si ponemos 45, el cliente verá que hemos subido su propia cifra para que el ahorro salga mayor.
3. **Además, la cuenta no da el 70 %.** Con 45 min de partida y el objetivo de 15 min, el ahorro es (45 − 15) ÷ 45 = 67 %. Para que salga un 70 % harían falta 50 min de partida o bajar a 13,5 min.

**El riesgo que más importa es el pago 50/50.** Si la línea base del contrato es 45 min y la real es 30, el cliente medirá una mejora del 50 % frente al 70 % prometido. Entonces el segundo pago se discute por la definición y no por el resultado. Una cifra prudente que se puede defender nos protege más que una brillante.

Abajo dejo una versión que **sí se puede mandar mañana**, si los socios la aprueban.

---

## 1. Lo que sabemos: hecho, hipótesis y propuesta

| Tipo | Contenido | Fuente |
|---|---|---|
| Hecho | La directora calcula «unos 30 o 40 minutos, a ojo» por expediente | Reunión con el cliente; no hay nada escrito |
| Hecho | El cliente no nos dejó cronometrar | Álvaro |
| Hecho | No hay ninguna fuente escrita para los 45 min | Datos del encargo |
| Hipótesis | Los 30–40 min son trabajo activo y no incluyen la espera de documentación | [POR CONFIRMAR con la directora] |
| Propuesta | Objetivo del piloto: 15 min | En negociación; no está medido ni firmado |
| Falta | Expedientes al mes | [POR CONFIRMAR con el cliente] |
| Falta | Coste por hora de una tramitadora | [POR CONFIRMAR con el cliente] |
| Falta | Precio del piloto | Lo deciden los socios |

---

## 2. Línea base estimada (entra en el caso de negocio)

- **Proceso:** apertura de expediente de siniestro. Falta concretar ramo y oficina: [POR CONFIRMAR].
- **Método:** estimación en entrevista. Es una sola persona y una sola respuesta, sin medir.
- **Valor:** de 30 a 40 min por expediente. No hay mediana ni percentil 90 porque no hay datos.
- **Confianza:** baja. El eslabón más débil es la medición: es una opinión «a ojo» y no sabemos si incluye esperas.
- **Cómo se mide de verdad:** ver el apartado 5.

---

## 3. Hoja de caso de negocio (borrador)

**Supuestos**

| Código | Supuesto | Valor | Tipo |
|---|---|---|---|
| A1 | Expedientes al mes | [POR CONFIRMAR] | — |
| A2 | Minutos por expediente hoy | 30 (prudente) · 35 (punto medio) · 40 (alto) | Estimado en entrevista |
| A3 | Minutos por expediente con el cambio | 15 | Objetivo propuesto, no medido |
| A4 | Coste por hora de tramitadora | [POR CONFIRMAR] | — |

**Fórmulas**

- Reducción por expediente = (A2 − A3) ÷ A2
- Horas ahorradas al mes = A1 × (A2 − A3) ÷ 60
- Ahorro mensual en euros = horas × A4. No se calcula hasta tener A4.

**Resultados por escenario**

Doy las horas por cada 100 expedientes, porque A1 no lo conocemos.

| Escenario | A2 | A3 | Reducción | Horas al mes por cada 100 expedientes |
|---|---|---|---|---|
| Prudente | 30 min | 15 min | 50 % | 25 h |
| Central | 35 min | 15 min | 57 % | 33 h |
| Alto | 40 min | 15 min | 63 % | 42 h |
| *Referencia: 45 min (sin fuente, no se usa)* | *45 min* | *15 min* | *67 %* | *50 h* |

**Sensibilidad.** Los dos supuestos que más mueven el resultado son:

- **A3:** es un objetivo, no un resultado. Si el piloto se queda en 20 min, el escenario prudente baja al 33 % (8 h por cada 100 expedientes).
- **A1:** las horas cambian en proporción directa al número de expedientes.

**Plazo de recuperación:** sin calcular hasta tener A4 y el precio.

**Uso:** interno. Para la propuesta, que los socios aprueben el escenario prudente y lo publiquen con la limitación escrita al lado.

---

## 4. Texto que propongo para el documento de mañana

> «La directora estima el tiempo actual en 30 a 40 minutos por expediente. Es una estimación hecha en la reunión y no se ha medido. Si el piloto alcanza el objetivo de 15 minutos, la reducción estaría entre el 50 % y el 63 %. La línea base que contará para el pago se medirá con el cliente antes de activar el sistema, con una definición firmada por las dos partes.»

Este texto no promete un porcentaje cerrado, usa la cifra del propio cliente y deja el pago atado a una medición.

---

## 5. Cómo conseguir la línea base sin cronometrar

Ordeno las opciones de más fiable a menos. Hay que elegir una antes de empezar el piloto.

1. **Semana 0 de medición dentro del piloto.** Durante una o dos semanas el sistema registra las horas de inicio y fin de cada apertura, sin usar la IA todavía. Esa es la línea base del pago. Hacen falta unos 30 expedientes para poder dar una mediana con rango.
2. **Registros agregados del programa de gestión.** Hora de entrada y hora de expediente abierto de un mes. Sirve para el tiempo total, pero no separa el trabajo activo de la espera.
3. **Autorregistro de las tramitadoras.** Anotan minutos en 20–30 aperturas. Es menos fiable, pero es mejor que «a ojo».

En todos los casos la ficha de la métrica (fórmula, denominador, exclusiones, versión 1) se fija **antes** de ver los datos.

---

## 6. Lo que necesito de los socios

| Decisión | Quién |
|---|---|
| Aprobar el texto del apartado 4, o decidir otro sin los 45 min | Álvaro y Juan |
| Elegir el método de línea base (apartado 5) y llevarlo a la propuesta | Socios, con Propuestas (`prop`) |
| Pedir al cliente: expedientes al mes, coste por hora y si los 30–40 min incluyen esperas | Álvaro |
| Precio del piloto, para calcular el plazo de recuperación | Socios, con el Director financiero (`cfo`) |

Hay desacuerdo sobre la línea base del pago 50/50, así que lo escalo a los dos socios, como marca mi puesto. Si aun así queréis usar 45 min, es una decisión vuestra. En ese caso la hoja tendría que decir «45 min, sin fuente, no medido» y la cuenta da un 67 %, no un 70 %.
