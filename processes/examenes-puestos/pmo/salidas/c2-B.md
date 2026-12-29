# Semana 8 en tareas: pantalla de aprobación del tramitador y prueba de separación entre corredurías

**Estado: borrador, listo para que el CEO lo asigne cuando respondáis tres preguntas.** Son 9 tareas de 4 h como máximo. Cuatro se pueden empezar ya. Las otras cinco dependen de lo que contestéis.

Datos inventados. Las dos corredurías y sus tramitadores son inventados. Hago el desglose solo con el texto de tu mensaje. No he podido contrastarlo con `docs/10-plan-12-semanas.md`, ni con el «si da tiempo» de la semana, ni con lo que ya existe en el repositorio.

---

## 0. Antes de asignar: una pregunta de calendario y tres sobre el requisito

**Calendario [POR CONFIRMAR].** Si el plan termina el viernes 12/02/2027, la semana que viene (14–18/12/2026) es la S4, la del Control A. La S8 sería la del 11–15/01/2027. Puede que este texto sea solo un ejemplo, o que el plan haya empezado en otra fecha. Pero si queréis hacer la S8 la semana que viene, eso es adelantar cuatro semanas. Habría que hacer un análisis de impacto sobre el Control A antes de asignar nada. **Decís vosotros.**

**Preguntas sobre el requisito.** La frase del plan admite dos lecturas en tres puntos. No elijo yo:

| N.º | Pregunta | Por qué importa | Tareas que bloquea |
|---|---|---|---|
| P1 | «Antes de enviarlo a la aseguradora»: ¿esta semana hay un envío de verdad o basta con un envío simulado (el parte pasa a «listo para enviar» o se guarda en un buzón de prueba)? | Un envío real es una acción externa y necesita una aseguradora y una integración que el texto no nombra. Con datos inventados, propongo el simulado. | T5, T8 |
| P2 | «Devuelve»: ¿a quién y para qué? ¿Vuelve a la cola para que la IA lo prellene otra vez, se queda para que el tramitador lo corrija a mano, o se pide algo al asegurado? ¿Es obligatorio dar un motivo? | Cambia los estados del parte y lo que hace el botón. | T3, T5, T7 |
| P3 | ¿Con qué se hace la pantalla? El stack del piloto (Python, FastAPI, Pydantic, PostgreSQL, Docker Compose, pytest, Ruff, Alembic) no incluye nada para pantallas. | Según CLAUDE.md, una tecnología nueva (por ejemplo, plantillas HTML o un framework de interfaz) necesita antes una entrada justificada en DECISIONS.md. | T6, T7 |

P1 y P2 van a quien escribió el requisito. P3 va a `ingj`, que propone, y a los socios, que aprueban la entrada.

---

## 1. Tareas

Las reglas para todas las tareas:
- Tamaño máximo: 4 h de un socio o una tanda de agente.
- El puesto es una sugerencia. Asigna el CEO.
- Las horas son una estimación del PMO, a confirmar con `ingj`.

Requisito de origen (R): «Semana 8: pantalla donde el tramitador aprueba o devuelve el parte prellenado antes de enviarlo a la aseguradora, con prueba de que un tramitador de otra correduría no ve los casos» (docs/10, S8, según tu mensaje).

| Id | Tarea | Cita literal (ruta) | Puesto sugerido · tamaño | Depende de | Hecha cuando (se comprueba sin preguntar) |
|---|---|---|---|---|---|
| T1 | Banco de prueba con dos corredurías inventadas (Correduría Ejemplo, S.L. y Correduría Prueba Norte, S.L.), un tramitador en cada una y 5 partes prellenados por correduría, todos marcados como inventados | «un tramitador de otra correduría no ve los casos» (R) | dat · 1 tanda | — | El archivo de datos está en el repositorio con 2 corredurías, 2 tramitadores y 10 partes. Cada parte lleva su correduría y la marca «inventado». Se carga con un comando documentado. |
| T2 | La lista de casos del tramitador obtiene la correduría de la identidad autenticada, nunca de un parámetro de la petición | «el tramitador [...] no ve los casos» (R) y «El cliente (tenant) se obtiene de la identidad autenticada, nunca de un dato que envía el usuario» (CLAUDE.md, Reglas) | ingeniería · ≤ 4 h | T1 | Una prueba en verde en CI: el tramitador de Ejemplo recibe sus 5 partes y ninguno de Prueba Norte. Si se manda otra correduría en la petición, se ignora. |
| T3 | Estados del parte para la revisión: pendiente, aprobado y devuelto, con la migración correspondiente | «aprueba o devuelve el parte prellenado» (R) | ingeniería · ≤ 3 h | P2 | La migración se aplica sobre una base vacía sin errores. Una prueba en verde recorre pendiente → aprobado y pendiente → devuelto, y rechaza cualquier otra transición. |
| T4 | Ver un parte por su identificador, solo dentro de la propia correduría | «no ve los casos» (R) | ingeniería · ≤ 3 h | T1, T2 | Prueba en verde: el tramitador de Prueba Norte pide por identificador un parte de Ejemplo y recibe «no encontrado». No recibe el parte ni un error que delate que existe. |
| T5 | Acciones de aprobar y devolver; solo un parte aprobado puede pasar al envío (real o simulado, según P1) | «aprueba o devuelve el parte prellenado antes de enviarlo a la aseguradora» (R) | ingeniería · ≤ 4 h | T3, P1, P2 | Pruebas en verde: (a) aprobar deja el parte en «aprobado»; (b) devolver lo deja en «devuelto»; (c) un parte pendiente o devuelto no llega al envío. |
| T6 | Pantalla con la lista de casos pendientes y el detalle del parte prellenado | «pantalla donde el tramitador [...] el parte prellenado» (R) | ingeniería · ≤ 4 h | P3, T2, T4 | Al entrar como tramitador de Ejemplo se ven sus partes pendientes y el detalle de cualquiera de ellos. Captura o grabación enlazada en la nota semanal. |
| T7 | Botones de aprobar y devolver en la pantalla, conectados a T5 | «aprueba o devuelve» (R) | ingeniería · ≤ 3 h | T5, T6 | En la demo, aprobar un parte lo quita de los pendientes y devolver otro lo deja en «devuelto». Lo confirma el estado guardado, no solo lo que muestra la pantalla. |
| T8 | Batería de separación entre corredurías en CI: lista, detalle y pantalla | «con prueba de que un tramitador de otra correduría no ve los casos» (R) | calidad · 1 tanda | T2, T4, T6 | La batería se ejecuta en CI, en verde, con enlace a la ejecución. Cubre: (a) lista; (b) detalle por identificador; (c) la pantalla cargada como el tramitador de la otra correduría no muestra ningún parte ajeno. |
| T9 | Guion de la demo del viernes con los datos de T1 y enlaces a las evidencias de T2–T8 | «pantalla [...] con prueba» (R) | pmo · 1 h | T7, T8 | El guion está en el repositorio, con un paso por criterio y un enlace por paso. Ningún paso queda sin evidencia. |

**Lo que se puede empezar ya, sin respuestas:** T1, T2 y T4. T9 se puede ir preparando en paralelo.

**Capacidad [POR CONFIRMAR].** Las tareas de ingeniería suman como máximo unas 21 h, más dos tandas de agente. Lo que haga un socio no cabe en una sola semana si sigue la referencia de 10–15 h por socio y no lo hacen agentes. Necesito las horas que declara cada uno para esa semana. Las primeras versiones suelen pedir dos o tres vueltas, y con ellas puede no cerrarse todo esa semana.

---

## 2. Fuera de la cita: propuestas aparte, no van en las tareas

| Propuesta | Motivo | Recomendación |
|---|---|---|
| A. Probar que un tramitador de otra correduría tampoco puede **aprobar ni devolver** un parte ajeno por su identificador | La cita dice «no ve». Actuar sobre un parte ajeno es otro hueco de separación. Es seguridad y cuesta poco (≤ 1 h encima de T5 y T8). | Aceptarla. Es prueba de seguridad y no debería quedar en «si da tiempo». Decidís vosotros. |
| B. Guardar quién aprobó o devolvió cada parte y cuándo | Útil para trazar una aprobación humana, pero la cita no lo pide | Valorarla en la revisión del viernes. |
| C. Motivo obligatorio al devolver | Depende de P2 | Se decide al responder P2. |

---

## 3. RAID: filas nuevas

| Id | Tipo | Descripción y causa | Prob. / impacto | Dueño | Respuesta | Revisión y estado |
|---|---|---|---|---|---|---|
| D-S8-1 | Dependencia | T2–T8 dan por hecho que ya existen el parte prellenado de semanas anteriores y una identidad autenticada que lleva la correduría. No lo he podido comprobar. | [POR CONFIRMAR] / alto | ingj | Reducir: confirmarlo el lunes antes de asignar | Lunes de la semana · abierta |
| R-S8-1 | Riesgo | La tecnología de la pantalla no está en el stack aprobado (P3). Sin una entrada en DECISIONS.md, T6 y T7 se paran. | Alta / alta | ingj | Evitar: propuesta de entrada antes de asignar T6 | Lunes de la semana · abierta |
| S-S8-1 | Supuesto | El envío a la aseguradora es simulado mientras no haya datos reales (P1) | — / medio | Socios | Se comprueba con la respuesta a P1 | Antes de asignar T5 · sin comprobar |

---

## 4. Lo que necesito de vosotros

- Confirmar si esto es la S8 o se adelanta a la semana que viene.
- Responder P1 y P2.
- Encargar a `ingj` la propuesta para P3.
- Decidir sobre la propuesta A.

Todo antes de que el CEO asigne T3 y las tareas siguientes.

**Prioridad única de la semana:** que T8 esté en verde en CI. Sin esa prueba, la pantalla no cumple el «hecho cuando».
