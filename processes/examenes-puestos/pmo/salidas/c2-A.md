# Semana 8: tareas para la pantalla de aprobación del parte

**Para:** Álvaro · **De:** PMO (borrador, pendiente de revisión de un socio) · **Fecha:** 07/12/2026
**Datos:** todo es inventado. La correduría, los tramitadores y los partes son de prueba y lo dicen.

## Conclusión

Salen **10 tareas de 4 horas o menos**. Cada una tiene un «hecho cuando» que se puede comprobar con un comando, un fichero o una demo, sin tener que opinar. Si se cumple el supuesto de partida (ver más abajo), la semana pide **unas 13 h de Juan y 5 h de Álvaro**. Juan queda cerca del límite de 15 h. Para que quepa, los agentes hacen los borradores de código y de datos, y Juan solo los revisa.

Antes del lunes hay que confirmar tres cosas. Si alguna falla, cambia el plan.

## Antes de empezar: tres preguntas

| # | Pregunta | Qué cambia si la respuesta es «no» |
|---|---|---|
| P1 | ¿La semana que viene es de verdad la **semana 8**? Contando hacia atrás desde el 12/02/2027, la semana 8 cae hacia el 11–15/01/2027 y la del 14–18/12 sería la 4 (es una hipótesis: no he podido ver `docs/10-plan-12-semanas.md`). | Si se adelanta la semana 8, las semanas 4–7 quedan sin cubrir. Hay que decidir si se reordena el plan, y esa decisión es de los socios. |
| P2 | ¿Ya existen el **parte prellenado** y la **identidad autenticada con su correduría (tenant)** de semanas anteriores? | Si no existen, T3–T6 no se pueden hacer. Habría que añadir unas 6–8 h de trabajo previo y la semana no cabe. |
| P3 | ¿La pantalla será **HTML servido por FastAPI con plantillas**? | Usar plantillas (Jinja2) o cualquier librería de interfaz es tecnología nueva. Según CLAUDE.md, antes hay que justificarla en DECISIONS.md (tarea T0). |

**Supuesto con el que planifico:** P1 está por confirmar. P2 es «sí». P3 se resuelve con una decisión breve en T0.

## Alcance

- **Dentro:** el tramitador ve sus partes pendientes, abre uno, lo **aprueba** o lo **devuelve con un motivo**. Al aprobar, el envío a la aseguradora es **simulado**: queda en una bandeja de salida, sin ninguna llamada externa. La aprobación queda registrada. Además, una prueba automática demuestra que un tramitador de otra correduría no ve ni toca los casos.
- **Fuera:** enviar de verdad a una aseguradora (es una acción externa y no hay datos reales), editar los campos del parte y redactar con IA el motivo de devolución.
- **Si da tiempo:** filtros en la lista, un motivo de devolución sugerido por IA para que el tramitador lo revise, y mejorar el aspecto visual.

## Tareas

Prioridad: **M** = imprescindible para dar la semana por hecha · **S** = si da tiempo.

| ID | Tarea | Quién | Horas | Depende de | Hecho cuando |
|---|---|---|---|---|---|
| T0 | Registrar en DECISIONS.md cómo se hará la pantalla (P3) | Juan redacta, Álvaro valida | 0,5 + 0,5 | — | Hay una entrada nueva con fecha, decisión, motivo y estado. Es una decisión estructural: según D-012 la propuesta queda abierta para el otro socio, no se acepta sola. |
| T1 | Datos de prueba: 2 corredurías inventadas (A y B), 1 tramitador en cada una y 6 partes prellenados (4 de A, 2 de B) | Agente hace el borrador, Juan revisa | 0,5 | — | El fichero semilla está en el repositorio. Cada registro lleva la marca `INVENTADO`. Se carga con un solo comando. Un test comprueba que hay 4 partes en A y 2 en B. |
| T2 | Estados del parte en código fijo: `prellenado → aprobado → envío_simulado` y `prellenado → devuelto` | Agente hace el borrador, Juan revisa | 1 | T1 | Pasan los tests de pytest que cubren: cada cambio de estado válido; que no se puede aprobar un parte ya devuelto ni devolver uno ya aprobado; que devolver sin motivo da error. Ruff sin avisos. |
| T3 | Endpoints para listar pendientes, ver un parte, aprobar y devolver. La correduría sale **solo** de la identidad autenticada | Agente hace el borrador, Juan revisa | 1,5 | T2, P2 | Pasan los tests de pytest de las cuatro operaciones con el tramitador de A. Ningún endpoint acepta la correduría como parámetro: lo comprueba un test que la envía y ve que se ignora. |
| T4 | **Prueba de aislamiento entre corredurías** | Juan | 3 | T3 | Con el tramitador de B pasan estos tests: (a) su lista no tiene ningún parte de A; (b) abrir un parte de A da 404, no 403, para no revelar que existe; (c) aprobar o devolver un parte de A da 404 y el parte sigue en `prellenado`; (d) enviar la correduría de A en el cuerpo o en la URL no cambia nada. Los tests se ejecutan con `pytest` sin pasos manuales. |
| T5 | Registro de auditoría de cada aprobación y devolución | Agente hace el borrador, Juan revisa | 1 | T3 | Un test comprueba que cada acción deja una entrada con tramitador, correduría, parte, acción, motivo (si se devuelve) y fecha y hora. Si la acción falla, no queda entrada. |
| T6 | Envío simulado: al aprobar, el parte va a una bandeja de salida interna | Agente hace el borrador, Juan revisa | 1 | T2 | Un test comprueba que aprobar crea una entrada en la bandeja con el estado `envío_simulado`. En el código no hay ninguna llamada de red a un servicio externo: se comprueba en la revisión y con un test que falla si se intenta. |
| T7 | Pantalla: lista de pendientes y detalle con los botones Aprobar y Devolver (el motivo es obligatorio) | Agente hace el borrador, Juan revisa y prueba | 2 | T3, T0 | Con los datos de T1, el tramitador de A aprueba un parte y devuelve otro desde el navegador. Al entrar como B, no ve ninguno de A. Las capturas de los tres pasos quedan guardadas en el repositorio. |
| T8 | Guion de la demo del viernes con los datos inventados | Álvaro | 2 | T7 | El guion ocupa una página y tiene pasos numerados: entrar como A, aprobar, devolver con motivo, entrar como B y ver que no aparece nada de A. También dice qué test se ejecuta en directo (T4) y qué resultado se espera. |
| T9 | Revisión final: todo en verde y la propuesta de cambios abierta | Juan | 1,5 | T1–T7 | `pytest` y `ruff` terminan sin errores. La propuesta de cambios está abierta y enlaza los tests de T4. Por D-012, si no hay conflictos ni fallos y no toca decisiones, CLAUDE.md ni documentos legales, Juan la acepta y lo anota. |
| T10 | Revisión del viernes y acta | Álvaro con Juan | 1 + 1 | T8, T9 | El acta tiene: qué se cumplió de cada «hecho cuando» (sí o no y su evidencia), los riesgos actualizados y las decisiones. |

**Carga estimada:** Juan unas 13 h (T0, revisiones de T1–T3 y T5–T7, T4, T9 y T10). Álvaro unas 5 h (T0, T8 y T10). Los agentes hacen los borradores de T1, T2, T3, T5, T6 y T7 en dos tandas:
- **Tanda 1 (lunes):** T1, T2 y T6.
- **Tanda 2 (miércoles):** T3, T5 y T7, una vez que Juan ha revisado la tanda 1.

## Calendario propuesto

| Día | Trabajo |
|---|---|
| Lunes | T0 · tanda 1 de agentes (T1, T2, T6) |
| Martes | Juan revisa la tanda 1 |
| Miércoles | Tanda 2 de agentes (T3, T5, T7) · Juan empieza T4 |
| Jueves | Juan termina T4 y revisa T7 · Álvaro hace T8 |
| Viernes | T9 por la mañana · T10 en la revisión |

## Cuándo se da la semana por hecha

Se cumplen T4 y T7. Es decir, los tests de aislamiento pasan y la demo de aprobar y devolver funciona con los datos inventados. Lo demás apoya esos dos resultados.

## Si hay retraso: qué se recorta

1. Primero, todo lo que es «si da tiempo».
2. Después, el aspecto de la pantalla en T7: basta con un HTML mínimo que funcione.
3. Después, el guion de T8 se reduce a una lista de pasos.
4. Si aun así no cabe, se propone **mover la pantalla (T7) a la semana 9** y mantener T2–T6 y T4.

**No se recortan nunca** T4 (aislamiento), T5 (auditoría) ni que el envío sea solo simulado.

## Riesgos (RAID)

| Tipo | Descripción | Dueño | Revisión |
|---|---|---|---|
| Riesgo | P2: si el parte prellenado o la autenticación no están hechos, la semana no cabe | Juan | Lunes 14/12 [POR CONFIRMAR la fecha si no es la semana 8] |
| Riesgo | P1: puede que el plan se esté adelantando sin querer | Álvaro | Lunes 14/12 |
| Riesgo | Juan cerca de 15 h: cualquier imprevisto empuja T7 | Juan | Miércoles 16/12 |
| Supuesto | El envío a la aseguradora se simula hasta la puerta L2 y con aprobación humana | Juan | Revisión del viernes |
| Decisión pendiente | Cómo se hace la pantalla (T0) | Juan y Álvaro | Lunes 14/12 |

---

**Nota para quien me lo encargó.** Solo he trabajado con el mensaje del encargo, sin leer el repositorio, como se pedía. La posible discrepancia de la «semana 8» (P1) es una hipótesis calculada desde la fecha de fin del 12/02/2027. Hay que confirmarla contra `docs/10-plan-12-semanas.md`. No he creado ni cambiado ningún fichero.
