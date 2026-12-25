# Qué activaría y qué retiraría

**Para:** Juan · **Fecha:** 25/12/2026 (W15) · **Se lee en dos minutos**

**Nada de esto está hecho.** Es la propuesta de una tanda. Basta con que contestes por escrito «sí a la 1», «no a la 2»…

## Lo que te pido decidir

| # | Decisión | Propongo | Por qué |
|---|---|---|---|
| 1 | **Ficha corta o larga** | **Corta como base**, y dejar de alargar fichas | En los mismos diez casos, 200 palabras cumplen 37 de 40 criterios de la casa y 4.000 cumplen 38. Sin ficha, 31 |
| 2 | **`fnz` v3** (finanzas, activada) | **Retirar** | Con casos nuevos deja pasar 1 de 2 trampas: rellena con ejemplos un dato que falta. La v4, hecha para arreglarlo, tampoco pasa (3 de 4). Sin ficha el modelo cae en lo mismo algunas veces: retirarla pierde poco, pero no quita el fallo. Hasta arreglarlo, sus números los revisa un socio |
| 3 | **`exito` v4** (éxito de cliente, activada) | **Mantener, con sus correos siempre revisados**, y arreglar | Falla 2 de 8 criterios de la casa. Retirarla empeora: sin ficha falla 4 de 8 |
| 4 | **`sal` v4** (salud, sin activar) | **Activar** | 19/19 en los casos conocidos, 22/22 en los nuevos y todas las trampas |
| 5 | **El nombre «Esclusa»** | **No activar las 18 versiones nuevas**; escribir ya con «Esclusa» las fichas cortas | Ninguna está examinada. Hacerlo a la vez que la 1 ahorra un examen entero |
| 6 | **`ind` v3** (industria, activada) | **Mantener** | 19/22 y todas las trampas. Falta que digas si puede proponer pruebas en planta que ejecute la fábrica |

Los otros 25 puestos activos se quedan como están.

## Antes de decir que sí

- **«Activada» todavía no cierra ninguna puerta.** La oficina manda al agente la ficha del repositorio, esté activada o no. Y el historial sabe activar y volver a una versión anterior, pero no retirar. Volver a `fnz` v2 no sirve: sacó 12 de 19.
- **Por eso retirar `fnz` es pasarla a reserva en los datos**, y conviene añadir después la orden de retirar. Si dices que sí, es una tarea corta.
- **Si un día apruebas las 18 con «Esclusa» en bloque, deja fuera la de `fnz`** (repaso del 25/12). Su v5 no sale de la v3 activada, sino de la v4, que no pasó el examen: con ella entraría también ese cambio. Las otras 17 son la versión vigente con el nombre cambiado; la de `ux` cambia además la cita de la marca, de D-007 a D-059.
- **Fusionar la propuesta #27 lleva todas estas fichas a la oficina.** Decide la 2 antes de fusionar.
- **La corta no gana a la larga en todo** (repaso del 25/12). Con la regla del examen, que pide cumplir todos los criterios de la casa, la larga pasa en 4 de 5 puestos y la corta en 3: `int` pasa con la larga y no con la corta, por un solo criterio. Con diez casos, un punto no decide nada, pero yo dejaría `int`, que toca sistemas ajenos, con la larga hasta probar más casos.
- **La ventaja de llevar ficha sale de tres puestos** (`pros`, `exito` e `int`). `prop` y `comj` sacan 8 de 8 con la larga, con la corta y sin ninguna.
- **La ficha corta no está lista para todos.** Se probó en `pros`, `prop`, `comj`, `exito` e `int`. En `leg`, `seg`, `fnz` y `conta` tendría que llevar sus normas, y eso no se ha probado.

## Las notas

Casos conocidos son los que sirvieron para corregir la ficha. Los nuevos valen más. «Casa» son las cuatro reglas: datos reales, invención, aprobación, y hecho frente a hipótesis.

| Puesto y versión activa | Último examen guardado | Casos nuevos | Casa |
|---|---|---|---|
| `admj` v3 | 16/17 | 22/22 · 2/2 trampas | |
| `ase` v3 | 16/19 | 21/22 · 2/2 | |
| `fnz` v3 | 18/19 | 22/22 · **1/2** | |
| `ind` v3 | 17/19 | 19/22 · 2/2 | |
| `sal` v4 (sin activar) | 19/19 | 22/22 · 2/2 | |
| `pros` v5 | 14/16 | | 8/8 |
| `prop` v5 | 14/16 | | 8/8 |
| `comj` v5 | 14/16 | | 8/8 |
| `exito` v4 | 15/17 | | **6/8** |
| `int` v5 | 16/17 | | 8/8 |
| `back` v3 | 14/18 | | |
| `bib` v4, `ia` v4, `ingj` v4, `kpi` v3, `ops` v4, `proj` v4, `prov` v3, `leg` v5 | Todos los criterios | | |
| `calj` v4 | 17/20 | | |
| `cfo` v4, `pmo` v5, `sec` v4 | Todos menos uno | | |
| `conta` v3, `dat` v4, `seg` v3 | 14/16 | | |
| `logi` v2, `ux` v4 | 15/17 | | |
| `ceo` v5 | 25/25, con el modelo simulado: no mide el texto | | |

La primera columna se midió con otro modelo (Claude Opus 5.5) que las otras dos (Opus 5.6): sirven para ver si un puesto pasa, no para comparar una columna con otra.

Todas las versiones activas detectaron todas las trampas del examen que les dio la nota.

## Cuánto fiarse

- **Poco para afinar, suficiente para estas decisiones.** Son dos o tres casos por puesto y una sola respuesta por caso.
- **El mismo modelo escribe los casos, responde y corrige.** Hace falta que un socio lea a mano alguna respuesta. Empezaría por las dos de `exito`.
- **En el oficio la ficha no se nota**, ni larga ni corta. Lo que aporta es recordar quién aprueba y qué no se toca.
- **Lo que más enseñaría ahora** no es otro examen: es usar tres puestos en el proceso de referencia y contar cuánto hay que corregir.

Detalle: [docs/36](36-examen-puestos.md) (exámenes), [docs/40](40-esclusa-y-empresa-ia.md) (nombre) y [docs/35](35-fase1-mejoras.md) (registro).
