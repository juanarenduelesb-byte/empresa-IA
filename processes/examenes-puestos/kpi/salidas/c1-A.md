# Ficha de métrica: tiempo de apertura de siniestro
**Cliente:** Correduría Ejemplo (inventada) · **Piloto:** apertura de siniestros · **Autor:** Métricas (`kpi`) · **Estado:** borrador para la reunión del jueves 10/12/2026
**Datos:** todos inventados. Ningún dato real.

---

## Conclusión primero

1. **La línea base todavía no sirve para el pago 50/50.** Con estos datos no sabemos qué se ha medido. No está claro cuándo empieza el reloj (cuando llega el correo o cuando ella lo abre) ni cuándo termina (cuando envía el parte o cuando lo registra en su programa). Según la respuesta, la cifra puede cambiar mucho.
2. **Sí sirve como referencia orientativa:** mediana 22 min y percentil 90 58 min, con 26 casos válidos.
3. **Propuesta:** el jueves cerramos la definición con la correduría. Después volvemos a medir dos semanas con esa definición fija y, si se puede, con las horas que registran los sistemas. Esa medición será la línea base que se firme.
4. **El objetivo sigue sin fijar** y lo deciden los socios. Más abajo pongo opciones para que la conversación tenga en qué apoyarse. No son una recomendación cerrada.

---

## 1. Qué decisión depende de esta métrica

- **El cobro del 50 % final del piloto.** El pago depende de la métrica firmada (fase Construir).
- **Seguir o no seguir a la fase Operar.**

Por eso la medición tiene que darle la misma cifra a cualquiera que la calcule: a nosotros, al cliente o a un tercero.

## 2. Definición

| Campo | Contenido |
|---|---|
| **Nombre** | Tiempo de apertura de siniestro |
| **Qué mide** | Cuánto pasa desde que llega el aviso de un siniestro hasta que el siniestro queda abierto |
| **Unidad** | Minutos |
| **Inicio del reloj (T0)** | [POR CONFIRMAR] Opción A: la hora en que el correo entra en el buzón. Opción B: la hora en que la tramitadora abre el correo |
| **Fin del reloj (T1)** | [POR CONFIRMAR] Opción C: la hora en que se envía el parte a la aseguradora. Opción D: la hora en que se registra en su programa |
| **Fórmula por siniestro** | `t_i = T1_i − T0_i`, en minutos |
| **Estadístico principal** | **Mediana** de `t_i` en el periodo |
| **Estadístico de cola** | **Percentil 90** de `t_i` en el periodo |
| **Estadístico complementario** | % de siniestros con datos incompletos = incompletos / total recibidos × 100 |
| **Tipo de reloj** | [POR CONFIRMAR] Minutos naturales o solo minutos dentro del horario laboral |
| **Fuente** | Línea base actual: cronometraje manual de la tramitadora. Propuesta: horas que registran el buzón (T0) y el programa o el envío del parte (T1) |
| **Frecuencia** | Semanal en el panel. La cifra para el pago se calcula sobre el periodo que se firme |
| **Responsable del cálculo** | Varios (borrador). Lo valida el cliente |

### Por qué uso la mediana y no la media

- **Hecho:** la media es de 31 min y la mediana de 22 min. La media queda 9 min por encima, un 41 % más.
- **Hecho:** el percentil 90 es de 58 min, más de 2,5 veces la mediana.
- **Conclusión:** hay una cola larga. Unos pocos siniestros lentos suben la media. Si firmamos la media, dos o tres casos raros pueden decidir el cobro. La mediana describe el caso normal y el percentil 90 vigila los casos lentos.

### Propuesta de recomendación para T0 y T1 (hay que validarla con el cliente)

- **T0 = llegada del correo (opción A).** Es lo que nota el asegurado y queda registrado en el sistema. La opción B esconde el tiempo que el aviso pasa sin abrir, y ese tiempo es justo el que un piloto puede reducir.
- **T1 = registro en su programa (opción D) o envío del parte (opción C), según cuál deje una hora fiable en el sistema.** [POR CONFIRMAR] No sabemos si su programa guarda la hora del registro.
- **Horario laboral:** si un aviso llega a las 20:00 y se abre a las 9:00, con minutos naturales cuenta unos 780 min. Una sola noche distorsiona el percentil 90. Recomiendo descontar el tiempo fuera de horario y acordar con el cliente el horario exacto [POR CONFIRMAR].

## 3. Exclusiones (propuesta)

| Caso | Tratamiento | Motivo |
|---|---|---|
| Falta T0 o falta T1 | Se excluye del cálculo y **se cuenta** en el % de incompletos | No se puede calcular el tiempo, pero ocultarlo sesgaría la cifra |
| Aviso duplicado (el mismo siniestro llega dos veces) | Se cuenta una vez, con el primer T0 | Evita contarlo dos veces |
| Aviso que no es un siniestro (consulta, spam) | Se excluye | No forma parte del proceso |
| Siniestro reabierto | [POR CONFIRMAR] | Depende de cómo trabajen |
| Aviso que llega por otro canal (teléfono, portal) | [POR CONFIRMAR] Fuera del alcance o con su propia T0 | La línea base solo recoge correos, por lo que deduzco de la entrevista |

**Regla de calidad:** si el % de incompletos de un periodo supera un umbral [POR CONFIRMAR, propuesta: 10 %], la cifra de ese periodo no vale para el pago.

## 4. Línea base actual (orientativa, no firmable)

| Dato | Valor | Tipo |
|---|---|---|
| Periodo | 2 semanas | Hecho |
| Siniestros cronometrados | 30 | Hecho |
| Sin hora de llegada del aviso | 4 (13,3 %) | Hecho |
| Casos válidos | 26 | Hecho |
| Mediana | 22 min | Hecho (calculado por la correduría, no por nosotros) |
| Media | 31 min | Hecho |
| Percentil 90 | 58 min | Hecho |
| Definición de T0 y T1 usada | Desconocida, quizá distinta de un caso a otro | Hecho: no quedó claro en la entrevista |
| Intervalo de confianza de la mediana | [POR CONFIRMAR] Para calcularlo necesitamos los 26 registros | — |

### Límites de esta línea base

1. **Definición abierta.** Si la tramitadora contó desde que abría el correo, la cifra no incluye la espera en el buzón y el tiempo real será mayor. *Hipótesis:* 22 min de mediana encaja mejor con «desde que lo abro» que con «desde que llega», pero no lo sabemos.
2. **Pocos casos para el percentil 90.** Con 26 casos, el percentil 90 depende de los 2 o 3 valores más altos. Un solo caso puede moverlo mucho. Lo trato como una señal, no como una cifra firme.
3. **Faltan 4 casos y no sabemos por qué.** *Hipótesis:* si se olvidó de apuntarlos en los momentos de más carga, probablemente fueron lentos, y entonces la línea base real sería peor que la medida.
4. **Lo midió ella misma y a mano.** Quien sabe que lo están cronometrando suele ir más rápido. *Hipótesis:* eso puede hacer que la línea base parezca mejor de lo que es, y luego el piloto mostraría menos mejora de la que hay.
5. **Una sola persona y dos semanas.** [POR CONFIRMAR] No sabemos si hay más tramitadores ni si esas dos semanas fueron normales en volumen.

## 5. Propuesta para obtener una línea base que se pueda firmar

1. El jueves, cerrar con el cliente T0, T1, el tipo de reloj y las exclusiones. Las preguntas están en el punto 8.
2. Pedir los 26 registros sueltos para calcular el intervalo de la mediana y ver cómo se reparte la cola.
3. Volver a medir 2 semanas con la definición cerrada, **con las horas que registran los sistemas** si existen. Si no existen, mediremos a mano con una plantilla que obligue a rellenar T0 y T1.
4. Objetivo de la nueva medición: al menos 30 casos válidos y menos del 10 % de incompletos. Son propuestas [POR CONFIRMAR].
5. Ambas partes firman la línea base resultante y queda fijada para el piloto.

## 6. Objetivo y alerta

- **Objetivo:** [POR CONFIRMAR, lo deciden los socios y no se firma con el cliente hasta tener una línea base válida].
- **Opciones para hablarlo el jueves** (son propuestas, no recomendaciones):
  - Bajar la mediana un X % respecto a la línea base firmada.
  - Bajar la mediana y además poner un techo al percentil 90.
  - Que el X % de los siniestros se abra en menos de N minutos.
  Ninguna lleva cifra a propósito: no tenemos una línea base válida en la que apoyarla.
- **Alerta en el panel (propuesta):** avisar si la mediana semanal o el percentil 90 empeoran frente a la línea base firmada durante 2 semanas seguidas. También si el % de incompletos supera el umbral. Umbrales [POR CONFIRMAR].

## 7. Métrica de control (propuesta)

Si solo medimos la rapidez, se puede abrir más rápido y peor. Propongo una sola métrica de control para el panel: el **% de siniestros abiertos sin corregir** = siniestros abiertos que nadie corrige después / siniestros abiertos × 100. Necesita su propia ficha, que haré si la aprobáis. El pago solo se cobraría si esta métrica no empeora.

## 8. Preguntas para el jueves

1. ¿El reloj empieza cuando el correo llega o cuando la tramitadora lo abre? ¿Qué hizo ella en el cronometraje?
2. ¿El reloj termina al enviar el parte o al registrarlo en el programa? ¿Qué pasa antes?
3. ¿El buzón y el programa guardan la hora de forma automática? ¿Podemos verlas? Nota: en el caso real, el acceso a esas horas va después de la puerta L2.
4. ¿Cuál es el horario laboral? ¿Llegan avisos fuera de ese horario?
5. ¿Llegan siniestros por otros canales además del correo?
6. ¿Abre siniestros solo esta tramitadora? ¿Fueron dos semanas normales?
7. ¿Por qué faltan las 4 horas de llegada? ¿Fueron casos con mucha carga?
8. ¿Nos pasáis los 30 registros sueltos?

---

**Separación usada en este documento:** las cifras de la sección 4 son hechos (inventados y aportados por la correduría). Lo marcado como *Hipótesis* son suposiciones razonadas sin comprobar. Lo marcado como propuesta o recomendación es criterio de Métricas, pendiente de que lo aprueben los socios y lo valide el cliente. No he consultado el cerebro de la oficina ni el repositorio: el encargo limitaba la fuente a este mensaje.

**Límites del puesto:** este borrador no fija ni firma ningún objetivo con el cliente. Eso lo hace un socio.
