# Caso de negocio: piloto de apertura de siniestros en Correduría Ejemplo

**Para:** Juan · **De:** Propuestas (`prop`) · **Estado:** borrador. No se ha enviado a nadie.
**Aviso:** Correduría Ejemplo no existe. Todos los datos son inventados y se usan solo para practicar.

---

## Conclusión

Si la apertura de un siniestro baja de 30–40 minutos a 15, la correduría libera **entre 112,5 y 187,5 horas de tramitadora al mes**. Eso vale **entre 2.812,50 € y 4.687,50 € al mes**, es decir, **entre 33.750 € y 56.250 € al año** de capacidad.

Hay dos cosas que el director financiero verá enseguida y que el caso dice abiertamente:

1. **Es capacidad liberada, no dinero ahorrado.** Se convierte en dinero solo si esas horas se usan para atender más volumen o se deja de contratar refuerzos. Por ahora no sabemos cuál de las dos cosas pasará.
2. **La línea base es lo que dice la propia correduría, no una medición.** Antes de firmar la métrica del 50/50 hay que medirla.

El precio del piloto y la cuota de Operar están **[PRECIO POR DECIDIR]**. Por eso todavía no se puede calcular el plazo de recuperación. Abajo dejo la fórmula preparada.

---

## 1. Qué es dato, qué es hipótesis y qué es propuesta

| Concepto | Valor | Tipo | Fuente |
|---|---|---|---|
| Siniestros abiertos al mes | 450 | **Dato declarado** (sin medir) | Correduría |
| Tiempo actual por apertura | 30–40 min | **Dato declarado** (sin medir) | Correduría |
| Coste de una hora de tramitadora | 25 € | **Dato declarado** | Correduría |
| Tiempo objetivo por apertura | 15 min | **Hipótesis de Varios** | Varios |
| Forma de pago del piloto | 50 % a la firma y 50 % si se cumple la métrica firmada | **Propuesta** | Varios |
| Precio del piloto | [PRECIO POR DECIDIR] | Pendiente | Socios y Costes (`fin`) |
| Cuota mensual de Operar | [PRECIO POR DECIDIR] | Pendiente | Socios y Costes (`fin`) |
| Qué incluyen los 25 €/h (solo salario o coste total de empresa) | [POR CONFIRMAR] | Pendiente | Correduría |
| Si el volumen cambia según la época del año | [POR CONFIRMAR] | Pendiente | Correduría |

---

## 2. Cálculo base

Las fórmulas son fijas, sin estimaciones intermedias:

- Horas al mes = siniestros × minutos ÷ 60
- Valor al mes = horas × 25 €

| | Tiempo por apertura | Horas al mes | Coste al mes |
|---|---|---|---|
| Situación actual (mínimo declarado) | 30 min | 225 h | 5.625,00 € |
| Situación actual (máximo declarado) | 40 min | 300 h | 7.500,00 € |
| Con el piloto (hipótesis) | 15 min | 112,5 h | 2.812,50 € |

| Escenario | Minutos ahorrados | Horas liberadas al mes | Valor al mes | Valor al año |
|---|---|---|---|---|
| Conservador (parte de 30 min) | 15 | 112,5 h | 2.812,50 € | 33.750 € |
| Central (parte de 35 min) | 20 | 150 h | 3.750,00 € | 45.000 € |
| Favorable (parte de 40 min) | 25 | 187,5 h | 4.687,50 € | 56.250 € |

**La cifra que propongo poner delante del cliente es la conservadora: 33.750 € al año.** El escenario central (35 min) es solo el punto medio del rango. No sabemos si es la media real.

---

## 3. Sensibilidad: qué pasa si algo falla

Cada **minuto ahorrado por apertura vale 187,5 € al mes (2.250 € al año)**, con 450 siniestros a 25 €/h. Todo es proporcional: si el volumen o el coste por hora bajan un 10 %, el valor baja un 10 %.

Valor al mes según el tiempo actual real y el tiempo que se consiga:

| Tiempo actual \ Tiempo conseguido | 15 min (objetivo) | 20 min | 25 min |
|---|---|---|---|
| **30 min** | 2.812,50 € | 1.875,00 € | 937,50 € |
| **35 min** | 3.750,00 € | 2.812,50 € | 1.875,00 € |
| **40 min** | 4.687,50 € | 3.750,00 € | 2.812,50 € |

El peor caso razonable es una apertura que hoy cuesta 30 minutos y solo baja a 25. Así el valor cae a **937,50 € al mes (11.250 € al año)**. Esta es la casilla que mirará el director financiero. Por eso el 50/50 tiene que ir atado a una línea base que hayamos medido.

---

## 4. Costes (falta completarlos)

| Partida | Importe | Quién lo aporta |
|---|---|---|
| Piloto (fase Construir, 4–8 semanas) | [PRECIO POR DECIDIR] | Socios y `fin` |
| Cuota mensual de Operar | [PRECIO POR DECIDIR] | Socios y `fin` |
| Tiempo interno de la correduría (formación de tramitadoras, validación, TI) | [POR CONFIRMAR] | Correduría y `proj` |
| Infraestructura y licencias, si hay | [POR CONFIRMAR] | `fin` |

**Plazo de recuperación** = (precio del piloto + coste interno) ÷ (valor al mes − cuota de Operar)

Para que el director financiero tenga una referencia sin que pongamos un precio, este es el **valor que se acumula en el escenario conservador**:

| Mes | Acumulado (2.812,50 € al mes) |
|---|---|
| 6 | 16.875 € |
| 12 | 33.750 € |
| 24 | 67.500 € |

Esto no es una propuesta de precio. Sirve para comparar el precio cuando esté decidido.

---

## 5. La métrica que se firma (de ella depende el segundo 50 %)

Propuesta de definición. **Antes de que llegue al cliente tienen que revisarla Métricas (`kpi`) y Legal (`leg`).**

- **Métrica:** tiempo medio de apertura de un siniestro, en minutos.
- **Cuándo empieza y cuándo acaba:** [POR CONFIRMAR con `kpi` y `proj`]. Por ejemplo, desde que entra el aviso hasta que el expediente queda abierto y validado por una tramitadora. **El tiempo que la tramitadora dedica a revisar lo que prepara la IA cuenta dentro de los 15 minutos.** Sin aprobación humana no se considera abierto ningún siniestro.
- **Línea base:** se mide durante Diagnosticar, durante [POR CONFIRMAR] semanas, con el mismo criterio de inicio y fin. Si la medición contradice los 30–40 minutos declarados, **la línea base firmada es la medida**.
- **Objetivo:** ≤ 15 minutos de media durante [POR CONFIRMAR] semanas seguidas, al final del piloto.
- **Control de calidad:** que no empeoren el porcentaje de aperturas con errores o que hay que reabrir, ni lo que se tarda en atender los casos que no encajan [umbral POR CONFIRMAR]. Sin este control, el tiempo puede bajar a costa de abrir peor.
- **Volumen mínimo:** la medición vale solo si en el periodo entran al menos [POR CONFIRMAR] siniestros.
- **Pendiente de decidir por los socios:** si el segundo 50 % se cobra solo si se llega al objetivo (todo o nada) o por tramos (por ejemplo, ≤ 20 min). Es una cláusula contractual y la tiene que revisar Legal.

---

## 6. Preguntas que hará el director financiero

| Pregunta | Respuesta |
|---|---|
| ¿Esto reduce gastos? | No de forma automática. Libera entre 112,5 y 187,5 h al mes. Se nota en la cuenta de resultados si se absorbe más volumen sin contratar o si se reduce trabajo de refuerzo. Qué pasará aquí: [POR CONFIRMAR]. |
| ¿De dónde salen los 30–40 minutos? | Los ha declarado la propia correduría. Se medirán en Diagnosticar y la cifra firmada será la medida. |
| ¿Por qué 15 minutos? | Es una hipótesis de Varios, todavía sin probar en este proceso. Por eso la mitad del precio depende de conseguirla. |
| ¿Qué incluyen los 25 €/h? | [POR CONFIRMAR]. Si es solo salario, el valor está infravalorado. Si es coste total de empresa, la cifra es correcta. |
| ¿Y si el volumen baja? | El valor baja en la misma proporción. Cada siniestro menos al mes resta entre 6,25 € y 10,42 € al mes en el rango conservador–favorable. |
| ¿Qué pasa si no se llega a la métrica? | No se paga el segundo 50 %. Si se cobra todo o nada o por tramos: [POR DECIDIR]. |

---

## 7. Riesgos

- **Línea base inflada o mal medida.** Si los minutos reales son menos, el beneficio baja (ver tabla 3). Se cubre midiendo en Diagnosticar.
- **Efecto de sentirse observado.** Las tramitadoras pueden ir más rápido mientras se las mide. Conviene medir a partir de registros del sistema y no con cronómetro [POR CONFIRMAR con `kpi`].
- **Horas liberadas que nadie usa.** Si no hay un plan para ese tiempo, el beneficio no se ve.
- **Datos personales y regulación de la distribución de seguros.** Los partes de siniestro llevan datos personales. Lo tiene que revisar Legal antes de usar datos reales, y nunca antes de la puerta L2.

---

## 8. Alcance resumido

- **Incluye:** la apertura de siniestros, con los criterios de inicio y fin que se acuerden en la métrica.
- **No incluye:** la tramitación posterior, el peritaje, la liquidación y el pago, la comunicación con aseguradoras ni otros procesos. Lista exacta: [POR CONFIRMAR con `proj`].
- **Supuestos:** el volumen es estable [POR CONFIRMAR], hay acceso a registros para medir y las tramitadoras están disponibles para validar.

---

## Pendiente antes de enseñarlo al cliente

1. **Socios:** precio del piloto y cuota de Operar. Si el segundo 50 % se cobra todo o nada o por tramos.
2. **Correduría:** qué incluyen los 25 €/h, si el volumen cambia según la época y qué harán con las horas liberadas.
3. **`kpi`:** definición de inicio y fin, cuántas semanas de línea base, control de calidad y volumen mínimo.
4. **`fin`:** costes internos y de infraestructura, y cálculo del plazo de recuperación cuando haya precio.
5. **`leg`:** condiciones del 50/50 y uso de datos personales.
6. **Calidad:** revisión del texto.

**Limitaciones de este borrador:** no he leído la lectura obligatoria (manifiesto, forma de trabajar, voz) ni las habilidades enlazadas, porque el encargo solo me daba este mensaje. Conviene revisar el tono con `marca-varios` antes de que llegue a la correduría. No he enviado ni publicado nada y no he tocado el repositorio.
