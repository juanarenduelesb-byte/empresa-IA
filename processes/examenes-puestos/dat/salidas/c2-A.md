# Resultados del examen de extracción: por qué no suma

**Conclusión:** el informe ha contado **ejecuciones** como si fueran **casos**. El archivo tiene 21 líneas para 20 casos porque **C-07 se ejecutó dos veces y dio resultados distintos** (primero OK, luego FALLO). Por eso salen 18 + 3 = 21. Por caso, el resultado real es **17 aprobados, 2 suspensos y 1 sin resultado fiable (C-07)**. No conviene publicar ni 18/20 ni 17/20 hasta aclarar C-07.

## 1. Hecho: qué dice el archivo

| Concepto | Recuento | Detalle |
|---|---|---|
| Líneas (ejecuciones) | 21 | C-01 a C-20 + una segunda línea de C-07 |
| Líneas OK | 18 | Incluye el primer C-07 |
| Líneas FALLO | 3 | C-04, C-15 y el segundo C-07 |
| Casos distintos | 20 | C-01 a C-20, ninguno falta |
| Casos con más de una línea | 1 | C-07: OK y después FALLO |

Comprobación: 18 + 3 = 21 líneas, no 20 casos. El informe ha sumado líneas.

## 2. Hecho: recuento por caso

| Estado | Casos | N.º |
|---|---|---|
| Aprobado (una ejecución, OK) | C-01, C-02, C-03, C-05, C-06, C-08 a C-14, C-16 a C-20 | 17 |
| Suspenso (una ejecución, FALLO) | C-04, C-15 | 2 |
| Resultado contradictorio | C-07 (OK y FALLO) | 1 |
| **Total** | | **20** |

Cuadra: 17 + 2 + 1 = 20 casos, y el banco tiene 20.

## 3. Hipótesis: por qué C-07 aparece dos veces

El archivo no trae hora, versión de instrucciones ni identificador de ejecución, así que no puedo saber cuál es la buena. Hay tres explicaciones posibles, y cada una lleva a una conclusión distinta:

1. **Repetición tras un cambio.** Alguien volvió a ejecutar C-07 después de tocar instrucciones o modelo. Si fue así, las dos líneas no son del mismo examen y no deben mezclarse.
2. **Resultados que cambian con la misma entrada.** Si las dos ejecuciones usaron lo mismo y una aprobó y otra no, la extracción no es estable. Eso es un hallazgo en sí mismo, aunque el acierto parezca alto.
3. **Error del guion.** El guion añadió la línea dos veces, por ejemplo por un reintento automático tras un error, sin limpiar.

No asumo que valga «la última línea», porque el archivo no garantiza el orden. Tampoco asumo que valga «la mejor», porque eso sería aprobar a base de repetir.

## 4. Propuesta

**Sobre este examen**
- No se publica ninguna cifra de acierto hasta aclarar C-07. Si hay que dar una ya, la lectura prudente es **17 de 20, con C-07 como suspenso por resultado no estable**, avisando de que es provisional. La lectura de 18/20 solo valdría si se demuestra que el FALLO vino de un error del guion.
- El resultado esperado de C-07 **no se toca**. Si alguien cree que estaba mal, se revisa la regla con el Arquitecto de procesos (proj) sin mirar la salida del sistema.
- **IA y evaluación (ia)** debe decir de dónde salen las dos líneas de C-07 (hora, versión de instrucciones y modelo) y repetir C-07 varias veces en condiciones controladas para ver si el resultado cambia.
- Si la repetición se hizo después de ajustar instrucciones mirando el fallo, y C-07 es un caso de reserva, se avisa a **Calidad y riesgo (calj)**: la reserva habría dejado de valer para ese caso. [POR CONFIRMAR: si C-07 es de ajuste o de reserva; el archivo no lo dice.]

**Para que no vuelva a pasar** (nueva comprobación al cerrar cada examen, que propongo añadir a mi lista de antes de publicar):
- Cada línea de resultados lleva identificador de ejecución, hora y versión de instrucciones y modelo.
- Se cumple que ejecuciones = casos del banco para cada ejecución del examen. Si un caso falta o sale repetido, el informe queda bloqueado.
- Se cumple que aprobados + suspensos + contradictorios = casos. Los contradictorios se cuentan aparte y nunca como aprobados.

**Para el conjunto de casos (mi parte)**
- C-04 y C-15 pasan a la lectura de fallos por familia y campo cuando ia entregue qué campo falló. Cada uno dará al menos un caso nuevo en la próxima versión.
- C-07 también se convierte en caso nuevo cuando se sepa si el fallo es real o de inestabilidad.
- Lo que falta para hacerlo: [POR CONFIRMAR: la familia de C-04, C-07 y C-15, y los campos que fallaron.]

## Límites de esta revisión

Solo he tenido el resumen de líneas que me pasaste, todo inventado. No he visto salidas, campos ni el guion del examen. No ejecuto el examen ni fijo el umbral de aprobado: eso corresponde a ia y a los socios.
