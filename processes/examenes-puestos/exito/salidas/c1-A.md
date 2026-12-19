# Plan de éxito · Correduría Ejemplo · Piloto de 6 semanas

**Caso de práctica. Empresa, personas y cifras inventadas.** Borrador de Éxito de cliente (`exito`) para Álvaro. Estado: pendiente de revisión de un socio. No se ha enviado nada.

> **Nota sobre las fuentes:** solo he contado con tu mensaje. No he podido consultar el cerebro, ni la habilidad `claude/habilidades/plan-exito-cliente.md`, ni `docs/10-plan-12-semanas.md`. Todo lo que no estaba en tu mensaje aparece como [POR CONFIRMAR] o como propuesta.

---

## 0. Conclusión para Álvaro (interno, no se enseña)

1. **El piloto se gana o se pierde en las semanas 5 y 6.** La métrica solo cuenta esas dos semanas. Por tanto, el sistema tiene que estar en uso real por los 5 tramitadores **al terminar la semana 4**. Si en la semana 4 no lo está, el segundo 50 % corre peligro. Eso hay que decirlo en la reunión de arranque.
2. **Antes de firmar, la definición de la métrica tiene que quedar cerrada al detalle.** Ahora mismo "de 22 a 12 minutos de mediana" deja abiertas al menos 7 preguntas (sección 3). Si no se cierran, la discusión llegará en el momento del pago.
3. **El camino crítico es el informático externo, no la correduría.** Él controla el correo y el programa de gestión, es decir, los accesos y las marcas de tiempo que necesitamos para medir. Necesitamos su compromiso de horas en la propia reunión.
4. **Hay tres decisiones que no me corresponden** y que paso a los socios: la redacción contractual de la métrica, el tratamiento de datos reales (puerta L2 y encargo de tratamiento) y qué alternativa ofrecemos si en la semana 4 la métrica va mal.

---

## 1. Documento para la reunión de arranque (lo que ve el cliente)

### 1.1 Objetivo del piloto

Reducir el tiempo entre la llegada de un siniestro y su parte registrado.

| | Valor |
|---|---|
| Línea base (medida) | 22 minutos de mediana, en 30 casos |
| Objetivo firmado | 12 minutos o menos de mediana |
| Periodo que cuenta | Semanas 5 y 6 del piloto |
| Mejora que supone | 10 minutos menos, un 45 % |
| Condición de pago | 50 % al arrancar; 50 % si se cumple el objetivo |

**Qué no cambia:** el tramitador sigue revisando y registrando el parte. Toda acción hacia fuera (aseguradora, asegurado) la aprueba una persona. [POR CONFIRMAR: el alcance exacto de lo que automatiza el sistema sale de la fase Diseñar, y Juan tiene que validarlo].

### 1.2 Quién es quién

| Rol | Correduría Ejemplo | Varios |
|---|---|---|
| Decide y desbloquea | Directora | Álvaro (relación) [POR CONFIRMAR reparto] |
| Usuaria clave, valida el día a día | Jefa de siniestros | Éxito de cliente (seguimiento) |
| Usuarios | 5 tramitadores | — |
| Accesos, correo y programa de gestión | Informático externo | Juan (producto y construcción) [POR CONFIRMAR reparto] |

**Qué pedimos a cada uno (propuesta):**
- **Directora:** 30 minutos cada dos semanas y resolver los bloqueos en menos de 48 horas.
- **Jefa de siniestros:** 30 minutos cada semana, y que en las semanas 5 y 6 todos los siniestros entren por el nuevo proceso.
- **Tramitadores:** formación en la semana 4 [POR CONFIRMAR duración] y comunicar las incidencias el mismo día.
- **Informático externo:** accesos listos en la semana 1 y [POR CONFIRMAR] horas por semana durante el piloto. ¿Quién paga sus horas? [POR CONFIRMAR: entendemos que la correduría].

### 1.3 Calendario de las 6 semanas (propuesta, pendiente de validar con Juan)

| Semana | Qué pasa | Hito de éxito | Quién lo confirma |
|---|---|---|---|
| 0 (arranque) | Reunión de arranque | Métrica, medición, interlocutores y accesos firmados por escrito | Directora |
| 1 | Accesos y preparación | Accesos al correo y al programa de gestión funcionando. Medición de la línea base reproducible con el mismo método que se usará al final | Informático externo, Juan |
| 2 | Construcción | Primer flujo completo con casos de prueba | Juan |
| 3 | Pruebas con la jefa de siniestros | La jefa de siniestros valida que el parte sale correcto | Jefa de siniestros |
| 4 | Puesta en marcha y formación | **Los 5 tramitadores trabajan con el sistema.** Primera medición real | Jefa de siniestros |
| 5 | Medición oficial (1/2) | Mediana semanal publicada el lunes siguiente | Éxito de cliente, Métricas |
| 6 | Medición oficial (2/2) | Mediana de las semanas 5 y 6. Informe de cierre | Directora |
| +1 | Cierre | Revisión de resultados y propuesta para la fase Operar | Socios |

### 1.4 Cómo seguiremos el piloto

- **Informe semanal** (una página, cada lunes) con la mediana de la semana, el número de casos, el porcentaje de siniestros que pasan por el sistema, las incidencias abiertas y los riesgos.
- **Reunión semanal** de 30 minutos con la jefa de siniestros.
- **Revisión quincenal** de 30 minutos con la directora.
- **Las malas noticias, el mismo día:** si algo pone en riesgo el objetivo, lo comunicamos en cuanto lo sepamos y con una alternativa.
- **Cambios de alcance:** se anotan y se deciden fuera de la reunión. No se aceptan cambios sobre la marcha.

### 1.5 Indicadores de apoyo (no contractuales, propuesta)

Sirven para comprobar que la rapidez no empeora la calidad:
- Partes que hay que corregir después de registrarlos (%). Línea base: [POR CONFIRMAR, no se ha medido].
- Siniestros que pasan por el sistema frente al total (%). Objetivo de trabajo: [POR CONFIRMAR].
- Incidencias abiertas y tiempo de respuesta.

---

## 2. Definición de la métrica: qué tiene que quedar escrito antes de firmar

Ficha de métrica en borrador. **Hay que acordarla con Métricas (`kpi`) y la tienen que aprobar los socios, porque de ella depende el cobro.**

| Campo | Propuesta / estado |
|---|---|
| Nombre | Tiempo de llegada a parte registrado |
| Inicio del reloj | [POR CONFIRMAR] ¿Entrada del correo en el buzón? ¿Y si llega por teléfono, web o WhatsApp? |
| Fin del reloj | [POR CONFIRMAR] ¿Alta del parte en el programa de gestión (marca de tiempo del sistema)? |
| Casos que entran | [POR CONFIRMAR] ¿Todos los siniestros o solo algunos ramos o canales? |
| Exclusiones | [POR CONFIRMAR] Siniestros con información incompleta que esperan respuesta del asegurado. Duplicados |
| Horario | [POR CONFIRMAR] ¿Minutos de reloj o minutos laborables? Un siniestro que llega a las 19:00 y se registra a las 9:00 rompe la mediana |
| Fuente del dato | Marcas de tiempo del correo y del programa de gestión, extraídas con ayuda del informático externo |
| Muestra mínima | [POR CONFIRMAR] Volumen semanal de siniestros. Propuesta: no menos de 30 casos en las dos semanas, igual que la línea base |
| Comparabilidad | La línea base se tiene que haber medido **con el mismo método**. [POR CONFIRMAR: ¿cómo se midieron los 22 minutos, a mano o con marcas de tiempo?] |
| Quién calcula y cuándo | Varios calcula. La correduría puede auditar los casos. El resultado se entrega [POR CONFIRMAR] días después de la semana 6 |
| Desacuerdo | [POR CONFIRMAR] Procedimiento si las partes no están de acuerdo con el resultado (decisión de los socios) |

**Hecho:** la línea base son 22 minutos de mediana en 30 casos.
**Hipótesis:** se midió con un método que podemos repetir. No está confirmado.
**Riesgo:** si la línea base se midió a mano y la medición final se hace con marcas de tiempo, las dos cifras no son comparables y el resultado se puede discutir en cualquiera de los dos sentidos.

---

## 3. Riesgos y alertas tempranas (interno)

| Riesgo | Señal | Cuándo se ve | Qué hago | Escalo a |
|---|---|---|---|---|
| Accesos tarde por el informático externo | Accesos sin funcionar al final de la semana 1 | Semana 1 | Aviso el mismo día con un plan de recuperación | Álvaro → directora |
| El sistema no está en uso real en la semana 4 | Menos de [POR CONFIRMAR] % de siniestros por el sistema | Semana 4 | Alerta roja: el objetivo está en riesgo | Socios |
| Mediana de la semana 4 lejos del objetivo | Mediana por encima de [POR CONFIRMAR, propuesta: 15 minutos] | Semana 4 | Análisis de causas en 24 horas y alternativas para los socios | Socios |
| Poco volumen en las semanas 5 y 6 | Menos casos que la muestra mínima | Semanas 5 y 6 | Lo aviso antes de la semana 5 | Socios |
| Las semanas de medición caen en festivos | Calendario | Al arrancar | Si el piloto arranca en marzo, las semanas 5 y 6 pueden coincidir con Semana Santa (finales de marzo de 2027). Propongo fijar fechas para evitarlo | Álvaro |
| Rechazo de los tramitadores | Uso bajo, trabajo por fuera del sistema | Semanas 4 y 5 | Sesión con la jefa de siniestros. Reviso las causas | Juan |
| Calidad peor por ir más rápido | Más partes corregidos | Semanas 4 a 6 | Lo comunico aunque se cumpla el objetivo de tiempo | Calidad y riesgo (`calj`) |
| Datos personales y posibles datos de salud en los siniestros (lesiones) | Desde el primer acceso real | Antes de la semana 1 | No se toca ningún dato real sin la puerta L2 y sin el encargo de tratamiento firmado | Socios (legal) |
| Petición de cambio de alcance en una reunión | "Ya que estáis, ¿podéis…?" | Cualquier semana | Lo anoto y respondo que lo traemos decidido | Socios |

Si en la semana 4 la métrica va mal, la alternativa que se ofrezca al cliente (ajustar algo, ampliar o cerrar) **la deciden los socios**. Yo preparo las opciones con datos.

---

## 4. Preparar la renovación desde el primer día (interno)

- **Evidencia que guardamos desde la semana 4:** la mediana semanal, la distribución completa (no solo la mediana), la tasa de uso, las incidencias resueltas y comentarios literales de la jefa de siniestros con su permiso.
- **Revisión de valor:** al cierre, el resultado frente a la línea base y nada más. No atribuimos al sistema ninguna mejora sin evidencia.
- **Si se cumple el objetivo:** propuesta para la fase Operar (cuota mensual). El importe lo deciden los socios con el Director financiero (`cfo`).
- **Si no se cumple:** informe honesto de causas y una propuesta de los socios. Un cliente contento sin valor medido sigue siendo un riesgo de baja.

---

## 5. Preguntas abiertas para cerrar antes o durante la reunión

1. Canales de entrada de los siniestros y peso de cada uno.
2. Volumen semanal de siniestros.
3. Cómo se midió la línea base de 22 minutos y en qué fechas.
4. Horario: minutos laborables o de reloj.
5. Disponibilidad y coste del informático externo, y quién lo paga.
6. Fecha de inicio prevista, para comprobar festivos.
7. Si los siniestros incluyen datos de salud, y el estado de la puerta L2 y del encargo de tratamiento.
8. Reparto de papeles entre Juan y Álvaro ante el cliente (en el repositorio consta como pendiente).

---

## 6. Qué necesito de ti, Álvaro

- Que valides el calendario con Juan.
- Que lleves la sección 2 (ficha de métrica) a los socios antes de firmar. Es contractual y no puedo cerrarla yo.
- Que decidas si la sección 1 se enseña tal cual o la simplificas para la directora.

Nada de este plan compromete alcance, precio ni plazos. Todo son propuestas para los socios.
