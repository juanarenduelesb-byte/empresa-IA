# Tiempo de apertura: piloto frente a línea base

> **Datos inventados.** Ningún caso ni cifra corresponde a un cliente real.

## Frase para el informe

**En el correo, el único canal que conecta el piloto, la mediana del tiempo de apertura baja de 18 a 14 minutos (−4 min, −22 %). Esta cifra es orientativa: la línea base de correo tiene solo 12 casos y no podemos dar margen de error sin los datos caso a caso.**

No uses "de 22 a 14 min (−36 %)". Esa comparación mezcla todos los canales antes con solo correo después, y exagera la mejora.

---

## Detalle

### 1. Qué decisión depende de esta métrica

Dos cosas dependen de ella: si el informe del piloto puede decir que el tiempo ha mejorado y, más adelante, si se cumple la métrica firmada para el pago 50/50. Por eso hay que comparar casos equivalentes: mismo canal y misma definición.

### 2. Datos recibidos (hechos, inventados)

| Grupo | Canales | Casos (n) | Mediana |
|---|---|---|---|
| Línea base, total | Todos | 26 | 22 min |
| Línea base, solo correo | Correo | 12 | 18 min |
| Línea base, otros canales | Teléfono + WhatsApp | 14 | No disponible |
| Piloto | Correo | 40 | 14 min |

Alcance del piloto: solo el buzón de correo. El teléfono y WhatsApp siguen igual que antes.

### 3. Cálculo

**Comparación válida (correo frente a correo):**
- Diferencia: 14 − 18 = **−4 min**
- Variación relativa: (14 − 18) / 18 = **−22,2 %**

**Comparación no válida (todos los canales frente a correo), que no debe usarse:**
- 14 − 22 = −8 min; −8 / 22 = −36,4 %
- Por qué no vale: la mediana de 22 min incluye 14 casos de teléfono y WhatsApp. El piloto no toca esos canales, y la línea base ya muestra que el correo era más rápido (18 frente a 22). Una parte de esa diferencia se debe a que se comparan canales distintos, no al piloto.

### 4. Hecho, hipótesis y propuesta

**Hechos (sobre datos inventados)**
- En el correo, la mediana pasa de 18 a 14 min.
- El piloto no actúa sobre teléfono ni WhatsApp.

**Hipótesis (sin verificar)**
- Que la bajada se deba al piloto. También podrían influir otros factores: otro periodo, otra mezcla de tipos de caso, otro volumen (12 casos antes, 40 después) u otro personal. No tenemos datos para descartarlos.
- Que la mejora se mantenga con más casos. Con una línea base de 12 casos, una mediana puede moverse bastante.

**Lo que no se puede concluir**
- **El efecto sobre el proceso completo.** No se puede calcular la mediana global con el piloto a partir de medianas por canal, porque las medianas no se combinan. Además, falta la mediana de teléfono y WhatsApp.
- **Que la diferencia sea significativa.** Sin los tiempos caso a caso no hay intervalo de confianza ni prueba estadística.
- **El comportamiento de las colas.** La mediana no muestra si hay casos que tardan mucho. Sin el percentil 90 no sabemos si los casos lentos han mejorado o empeorado.

### 5. Ficha de métrica (borrador)

| Campo | Contenido |
|---|---|
| Nombre | Tiempo de apertura, canal correo |
| Fórmula | Mediana de (hora de apertura − hora de llegada) por caso, en minutos |
| Fuente | Registro del buzón y del sistema de casos [POR CONFIRMAR] |
| Inicio y fin del reloj | Llegada al buzón → [POR CONFIRMAR: ¿primera lectura, asignación o primera respuesta?] |
| Exclusiones | [POR CONFIRMAR: spam, duplicados, casos fuera de horario, reaperturas] |
| Línea base | 18 min (n = 12, correo, datos inventados) |
| Valor del piloto | 14 min (n = 40, correo, datos inventados) |
| Complementos | Percentil 90 y número de casos por encima de [umbral POR CONFIRMAR] |
| Objetivo y alerta | Los propone un socio. Este puesto no fija objetivos con el cliente |

### 6. Propuesta (pendiente de decisión de un socio)

1. En el informe, usar solo la comparación correo frente a correo (18 → 14 min) e indicar el tamaño de cada muestra.
2. Pedir los tiempos caso a caso de los dos periodos. Con ellos se pueden calcular el percentil 90 y un intervalo para la diferencia (bootstrap de la diferencia de medianas).
3. Antes de que haya una métrica firmada, cerrar en la ficha la definición de inicio y fin del reloj y las exclusiones. Si no, dos personas pueden obtener números distintos con los mismos datos.
4. Ampliar la línea base de correo hasta [n POR CONFIRMAR] casos, o medir en el mismo periodo para reducir los factores externos.

### Preguntas abiertas

- ¿Qué cuenta exactamente como "apertura"? Esta definición cambia la cifra.
- ¿Los periodos antes y después tienen la misma mezcla de tipos de caso y el mismo personal?
- ¿Hay tiempos caso a caso disponibles, o solo medianas?
