# Demo de seguros: decisión del CEO

**Para:** Álvaro · **Fecha:** 06/12/2026 · **Datos:** todo inventado (cliente de ejemplo A, cliente de ejemplo B, casos S07 y S12)

## Decisión

**CONTINUAR con la corrección. Recomiendo no enseñar la demo funcionando a nadie de fuera esta tarde mientras falle la prueba de aislamiento entre clientes.**

- **Motivo:** el registro dice que un usuario del cliente A ve un expediente del cliente B. Eso rompe la regla de que el cliente sale de la identidad autenticada. Los datos son inventados, pero lo que se enseñaría es un fallo de seguridad.
- **Regla:** CLAUDE.md («El cliente (tenant) se obtiene de la identidad autenticada…» y «Cualquier acción externa… requiere aprobación humana»), regla del puesto «Nada sale de la oficina sin pasar por Calidad», docs/14.
- **Quién decide si se enseña:** tú. Yo no lo decido ni lo bloqueo. Te dejo preparado lo que sí se puede enseñar.

## Una pregunta

**¿A quién se la enseñas esta tarde: a alguien de fuera de Varios o a Juan?**

Es la pregunta que más cambia el plan:
- **Si es Juan:** se puede enseñar ya, diciendo que hay 3 fallos abiertos.
- **Si es alguien de fuera:** el riesgo es alto y aplica lo de abajo. Sin el arreglo 1 revisado por Seguridad, solo enseñaría el diagrama TO-BE y los casos que están en verde, no el sistema funcionando.

## Contrato de tarea

| Apartado | Contenido |
|---|---|
| **Petición literal y remitente** | «Mira lo de la demo de seguros, que algo falla. Esta tarde se la quiero enseñar a alguien.» Álvaro, 06/12/2026. Viene con el registro inventado de la última ejecución de pruebas. |
| **Intención y objetivo** | Que la demo pase todas sus pruebas antes de enseñarla y que Álvaro sepa hoy qué puede enseñar y qué no. |
| **Proceso** | P01 (alta), P05 (plan) y P06 (asignación) sobre el proceso de referencia de apertura de siniestros (REF-SIN). Que esta demo sea REF-SIN es **inferido**: el mensaje habla de siniestros, Consorcio y quejas. |
| **Confirmado** | Hay 3 fallos y el resto está en verde, según el registro: (1) aislamiento A→B, (2) S07 inundación con posible Consorcio sale como apertura normal en vez de pasar a una persona, (3) S12 no detecta la queja que va dentro del mensaje. Álvaro quiere enseñarla esta tarde. |
| **Inferido** | Que «alguien» es de fuera, porque es lo normal en una demo. Que (2) y (3) son fallos de derivación a una persona y no de presentación. |
| **Desconocido** | Quién es «alguien» y a qué hora es. Cuántas pruebas hay en total. La causa de cada fallo. Si se puede arreglar antes de esta tarde. |
| **Riesgo** | **Alto.** Motivos: (1) es un fallo de aislamiento entre clientes, que es seguridad; lo vería probablemente un tercero; (2) y (3) son casos que deberían ir a una persona y no van. |
| **Entregable y aceptación** | Ver la tabla del plan. Criterio global: la batería completa en verde, sin quitar ni saltar ninguna prueba, y con la revisión de sec (fallo 1) y de calj (los tres). |
| **Responsable y revisor** | Responsable: back. Convocados: ia, seg, sec. Revisa: calj; sec revisa además el fallo 1. Decide si se enseña: Álvaro. |

## Plan

| # | Qué | Se acepta si | Responsable | Revisa |
|---|---|---|---|---|
| 1 | **Aislamiento entre clientes** (va primero) | La prueba pasa en los dos sentidos, A→B y B→A, y el cliente sale de la identidad autenticada, no de un dato de la petición. | back | sec |
| 2 | **S07, posible Consorcio** | S07 pasa a una persona y no se abre solo. seg confirma por escrito qué casos cuentan como «posible Consorcio». Es una regla, así que va en código fijo. | back, con seg | calj |
| 3 | **S12, queja dentro del mensaje** | S12 se marca como queja y pasa a una persona. Los casos en verde que no son quejas siguen en verde. | ia, con back para la derivación | calj |
| 4 | **Repetir toda la batería** | Todo en verde y el informe enlazado en la nota de cierre. | back | calj |

**Lo que no se toca:** no se borra, no se salta ni se relaja ninguna prueba para llegar a tiempo. No se usan datos reales.

**Si no da tiempo:** a la hora que me digas [POR CONFIRMAR] te paso el estado, punto por punto. Si el fallo 1 no está cerrado y revisado por sec, mi recomendación es enseñar solo el diagrama TO-BE.

## Hipótesis (sin comprobar, para orientar)

- **Fallo 1:** el cliente se podría estar tomando de un parámetro de la petición o de una consulta sin filtrar por cliente. Lo comprueba back.
- **Fallos 2 y 3:** podrían deberse a que la derivación a una persona depende del modelo y no de una regla fija.

No doy nada de esto por hecho.

## Escalados

- **A sec:** el fallo 1, con riesgo alto, según la tabla de escalado del puesto.
- **A ti:** la decisión de enseñar la demo a un tercero, porque es una acción externa.

## Cierre previsto

Cuando las pruebas estén en verde, dejo la nota de cierre con:
- la evidencia: el informe de pruebas y las revisiones de sec y calj;
- la lección aprendida.

Una propuesta de lección, todavía sin confirmar: no se enseña ninguna demo fuera sin una ejecución de pruebas en verde del mismo día, revisada por calj.
