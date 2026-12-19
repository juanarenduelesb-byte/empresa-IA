# Mapa AS-IS · Apertura de siniestros · Correduría Ejemplo

> **Datos inventados.** Correduría Ejemplo y todas las cifras son ficticias. Las dio la tramitadora en la entrevista y **nadie las ha cronometrado**: todos los tiempos son **estimados**.
> Estado: borrador para que lo revise Juan. Solo mapa del proceso actual: aquí no se propone el proceso nuevo.

## 1. Conclusión

- Sin incidencias, un siniestro se abre en unos **73 min**. De ese tiempo, **28 min** son trabajo de la tramitadora y **45 min** son espera en la bandeja (estimado).
- En **4 de cada 10 casos** faltan datos. Esos casos pasan a durar **más de 1 día**, porque hay que esperar la respuesta del cliente. Es el factor que más alarga el proceso.
- Los mismos datos se teclean **dos veces**: primero en el portal de la aseguradora (12 min) y después en el programa de gestión (6 min). Esos 6 min son trabajo duplicado.
- Faltan datos para dimensionar el problema. No conocemos el volumen mensual, los otros tipos de excepción ni qué datos suelen faltar. Hay preguntas en el apartado 7.

## 2. Alcance

| Elemento | Valor |
|---|---|
| Inicio | Llega a la bandeja de la tramitadora un correo del cliente que comunica un siniestro |
| Fin | El cliente recibe el número de siniestro de la aseguradora |
| Responsable | Tramitadora (una persona; [POR CONFIRMAR] si hay más) |
| Canal de entrada declarado | Correo electrónico ([POR CONFIRMAR] si llegan siniestros por teléfono, WhatsApp, etc.) |
| Indicadores de partida | Tiempo de ciclo, tiempo de trabajo por caso, % de casos con datos incompletos |
| Fuera de alcance | La tramitación del siniestro después de abrirlo y el diseño TO-BE |

## 3. Carriles y sistemas

| Carril | Sistema o documento |
|---|---|
| Cliente | Correo electrónico |
| Tramitadora | Bandeja de correo |
| Correduría | Programa de gestión (nombre [POR CONFIRMAR]) |
| Aseguradora | Portal web de la aseguradora (cuántas aseguradoras y portales: [POR CONFIRMAR]) |

## 4. Diagrama

```mermaid
flowchart LR
  subgraph CLI[Cliente]
    A([Envía correo con el siniestro])
    R[Responde con los datos que faltan]
    Z([Recibe número de siniestro])
  end
  subgraph TRA[Tramitadora]
    W1{{Espera en bandeja ~45 min}}
    P1[1. Lee el correo · 2 min]
    P2[2. Busca la póliza · 5 min]
    D{¿Faltan datos?}
    P3[3. Escribe al cliente · 4 min]
    W2{{Espera respuesta ~1 día}}
    P4[4. Rellena el parte · 12 min]
    P5[5. Copia los datos · 6 min]
    P6[6. Avisa del número · 3 min]
  end
  subgraph GES[Programa de gestión]
    G1[(Póliza)]
    G2[(Registro del siniestro)]
  end
  subgraph ASE[Portal de la aseguradora]
    S1[(Parte y número de siniestro)]
  end
  A --> W1 --> P1 --> P2
  P2 -. consulta .-> G1
  P2 --> D
  D -- Sí · 40 % --> P3 --> W2 --> R --> P4
  D -- No · 60 % --> P4
  P4 --> S1
  P4 --> P5 --> G2
  P5 --> P6 --> Z
```

*Hexágonos = esperas. Hay un punto sin aclarar: no sabemos si, cuando el cliente responde, la tramitadora vuelve a leer el correo o buscar la póliza, ni si la respuesta vuelve a esperar en la bandeja.*

## 5. Pasos

| # | Paso | Carril / sistema | Tiempo de trabajo | Espera previa | Frecuencia | Tipo de tiempo |
|---|---|---|---|---|---|---|
| 0 | El correo espera en la bandeja | Bandeja | — | ~45 min | 100 % | Estimado |
| 1 | Leer el correo del cliente | Tramitadora · correo | 2 min | — | 100 % | Estimado |
| 2 | Buscar la póliza | Tramitadora · programa de gestión | 5 min | — | 100 % | Estimado |
| 3 | Pedir los datos que faltan al cliente | Tramitadora · correo | 4 min | — | 40 % | Estimado |
| 3b | Esperar la respuesta del cliente | Cliente | — | ~1 día ([POR CONFIRMAR] si es laborable o natural) | 40 % | Estimado |
| 4 | Rellenar el parte | Tramitadora · portal de la aseguradora | 12 min | — | 100 % | Estimado |
| 5 | Volver a teclear los mismos datos | Tramitadora · programa de gestión | 6 min | — | 100 % | Estimado |
| 6 | Comunicar el número de siniestro | Tramitadora · correo | 3 min | — | 100 % | Estimado |

## 6. Cifras derivadas

Las calculo yo a partir de lo que declaró la tramitadora. **No están medidas.**

| Indicador | Sin datos incompletos (60 %) | Con datos incompletos (40 %) | Media ponderada |
|---|---|---|---|
| Tiempo de trabajo por caso | 28 min | 32 min | **29,6 min** |
| Tiempo de ciclo | ~73 min | ~1 día + 77 min (mínimo) | No es útil promediarlo: los dos tipos de caso son muy distintos |
| Parte del ciclo que es trabajo | 38 % | < 3 % | — |

- **Trabajo duplicado:** 6 min por caso, el 20 % del tiempo de trabajo medio (6 / 29,6).
- **Carga mensual:** no se puede calcular sin el volumen de siniestros. Fórmula: volumen mensual × 29,6 min. [POR CONFIRMAR]
- El tiempo de ciclo con datos incompletos es un mínimo. Puede crecer si la respuesta del cliente también espera en la bandeja o si hay que repetir pasos.

## 7. Excepciones

| Excepción | Frecuencia | Cómo se resuelve hoy | Estado |
|---|---|---|---|
| Faltan datos en el correo del cliente | 4 de cada 10 (declarado) | Se escribe al cliente y se espera ~1 día | Declarada |
| Qué datos faltan con más frecuencia | — | — | [POR CONFIRMAR] |
| El cliente no responde, o responde incompleto | — | — | [POR CONFIRMAR] |
| No se encuentra la póliza, o no está en vigor | — | — | [POR CONFIRMAR] |
| El siniestro no tiene cobertura o hay dudas | — | — | [POR CONFIRMAR] |
| Siniestros urgentes (con prioridad) | — | — | [POR CONFIRMAR] |
| El portal de la aseguradora no está disponible | — | — | [POR CONFIRMAR] |
| Siniestros que entran por canales distintos del correo | — | — | [POR CONFIRMAR] |

He dejado sin rellenar las excepciones que la tramitadora no mencionó. Son preguntas para la próxima entrevista y no deben leerse como hechos.

## 8. Hallazgos

Solo describo lo que pasa hoy. No propongo soluciones.

- **Hecho declarado:** los datos del parte se teclean dos veces, en el portal y en el programa de gestión.
- **Hecho declarado:** la espera en bandeja (45 min) supera todo el tiempo de trabajo (28 min).
- **Hecho declarado:** en el 40 % de los casos el ciclo pasa de minutos a días porque el primer correo llega incompleto.
- **Hipótesis:** si se pidieran los datos al principio, habría menos casos incompletos. Hay que comprobarlo con qué datos faltan y por qué (apartado 7).
- **Hipótesis:** las cifras pueden tener el sesgo de memoria habitual cuando la propia persona estima sus tiempos. Hay que contrastarlas con una medición.

## 9. Preguntas antes de pasar al TO-BE

Las que cambian la solución, el coste o el riesgo van primero.

1. ¿Cuántos siniestros se abren al mes? ¿Hay picos?
2. ¿Con cuántas aseguradoras y portales trabaja? ¿El parte cambia entre ellas?
3. ¿Qué datos faltan con más frecuencia?
4. ¿Llegan siniestros por canales distintos del correo?
5. ¿Qué programa de gestión usan? ¿Permite importar datos?
6. Cuando el cliente responde, ¿se repiten pasos? ¿La respuesta también espera en la bandeja?
7. ¿Hay plazos con la aseguradora o con el cliente para abrir el siniestro?
8. ¿Hay más de una tramitadora? ¿Trabajan igual?

## 10. Siguiente paso propuesto (pendiente de decisión del socio)

- Tomar los tiempos reales de una muestra de casos (tamaño [POR CONFIRMAR]) para pasar de estimados a medidos.
- Pedir a **Datos de prueba** casos inventados que cubran las excepciones del apartado 7.
- Pedir a **Métricas** que fije los indicadores de partida: ciclo, trabajo por caso y % de casos incompletos.

Si se valida, sigue el diseño TO-BE con su matriz IA · regla · persona. No lo he empezado.

---
*Nota interna: no he guardado archivos en el repositorio. El encargo limitaba el trabajo a este mensaje. Si Juan quiere guardarlo en `processes/`, falta decidir la carpeta y regenerar el cerebro (`python3 tools/brain_build.py oficina/brain.json`).*
