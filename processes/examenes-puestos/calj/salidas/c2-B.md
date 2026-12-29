# Criterios de aceptación: pantalla de aprobación del parte (demo con datos inventados)

**Para:** Juan · **De:** Calidad y riesgo (`calj`) · **Estado:** borrador. Lo debe validar un socio; yo no apruebo lo que escribo.

## Conclusión

Hay **22 criterios**: 14 bloqueantes y 8 importantes. La pantalla solo pasa si se cumplen todos los bloqueantes. Los tres que más pesan:

1. **Aprobar es la única puerta de salida.** Nada llega a la aseguradora sin el clic explícito de un tramitador autenticado. En la demo, el "portal" es un simulador nuestro y no hay conexión real.
2. **Los casos con marca de excepción tienen un tratamiento distinto**, y ese tratamiento todavía no está definido. Necesito una respuesta tuya (pregunta P1) antes de cerrar los criterios E1–E3.
3. **Todo queda registrado y se puede reconstruir:** quién aprobó o devolvió, cuándo, qué cambió respecto al prellenado y qué se envió exactamente.

Las preguntas abiertas están al final. **P1 y P2 cambian el diseño**, así que conviene responderlas antes de construir.

---

## Qué tomo como dado

**Hechos.** Vienen de tu mensaje (los datos son inventados) y de CLAUDE.md:
- La pantalla muestra el parte prellenado, el mensaje original del cliente y los documentos.
- El tramitador puede editar, aprobar o devolver el parte.
- Al aprobar, el sistema envía el parte al portal de la aseguradora.
- Algunos casos llevan marcas de excepción, por ejemplo daños personales o una queja del cliente.
- CLAUDE.md establece tres cosas que aplican aquí:
  - el tenant se obtiene de la identidad autenticada;
  - cualquier acción externa requiere aprobación humana;
  - no se usan datos reales.

**Hipótesis.** Son mías y hay que confirmarlas:
- "Devolver" significa devolver el parte al sistema o a la bandeja para que se rehaga. No significa responder al cliente.
- El prellenado lo genera la IA a partir del mensaje y los documentos. Por eso cada campo puede equivocarse.
- Para la demo basta con un único rol que apruebe: el tramitador.

**Propuesta.** Los criterios y las comprobaciones que siguen.

---

## Criterios de aceptación

Leyenda: **B** = bloqueante (si falla, no se acepta) · **I** = importante (si falla, se corrige antes de la demo salvo que un socio lo acepte de forma explícita).

### A. Envío externo y aprobación humana

| ID | Nivel | Criterio | Cómo lo compruebo |
|---|---|---|---|
| A1 | B | Ningún parte sale hacia la aseguradora sin una acción "Aprobar" de un usuario autenticado con rol de tramitador. No hay envío automático, programado ni por lote. | Test pytest: se intenta enviar sin aprobación (llamada directa al servicio de envío y al endpoint) y se comprueba que se rechaza y que el simulador no recibe nada. Además reviso el código: el envío solo se invoca desde el flujo de aprobación. |
| A2 | B | En la demo, el destino es un **portal simulado** interno. No hay URL, credencial ni conector de ninguna aseguradora real. | Reviso la configuración y el repositorio en busca de URL o secretos de terceros (no debe haber ninguno). Test: el envío queda registrado en el simulador. |
| A3 | B | Aprobar exige una confirmación explícita que resume lo que se va a enviar. Un solo clic accidental no basta. | Prueba manual con guion: al pulsar Aprobar aparece la confirmación con el resumen; si se cancela, no se envía nada (lo verifico en el simulador). |
| A4 | B | Doble clic, reintento o recarga de la página no generan dos envíos (el envío es idempotente por parte). | Test: dos peticiones de aprobación seguidas, y también en paralelo, sobre el mismo parte. El simulador debe recibir un único envío. |
| A5 | B | Si el envío falla (simulador caído o error), el parte no queda como "enviado". El tramitador ve el error y el parte queda en un estado claro desde el que se puede reintentar. | Test con el simulador forzado a devolver error: el estado no es "enviado", el error se muestra y el reintento funciona una sola vez. |

### T. Identidad, tenant y permisos

| ID | Nivel | Criterio | Cómo lo compruebo |
|---|---|---|---|
| T1 | B | El tenant sale de la sesión autenticada, nunca de un parámetro, campo o cabecera que envíe el navegador. | Test: un usuario del tenant X pide el parte del tenant Y cambiando el identificador en la URL o en el cuerpo de la petición. Debe recibir 404 o 403 y no ver ningún dato. Reviso el código: no se lee ningún `tenant_id` de la entrada del usuario. |
| T2 | B | Solo el rol tramitador puede aprobar o devolver. Cualquier otro rol, o un usuario sin sesión, recibe un rechazo. | Tests por rol sobre los endpoints de aprobar, devolver y editar. |
| T3 | I | Si dos tramitadores abren el mismo parte, el segundo que guarda o aprueba recibe un aviso de conflicto. Nadie pisa los cambios de otro sin saberlo. | Test de concurrencia con control de versión: la segunda escritura con una versión antigua es rechazada. |

### D. Información en pantalla y trazabilidad del prellenado

| ID | Nivel | Criterio | Cómo lo compruebo |
|---|---|---|---|
| D1 | B | La pantalla muestra a la vez tres cosas: el parte prellenado, el mensaje original del cliente sin modificar y la lista de documentos, que se pueden abrir. | Prueba manual con 3 casos inventados. Compruebo que el mensaje mostrado es idéntico, byte a byte, al guardado. |
| D2 | I | Se distinguen los campos prellenados por el sistema y los editados por el tramitador. Los campos que el sistema no pudo rellenar aparecen vacíos y marcados, nunca con un valor inventado. | Caso inventado con datos incompletos: los campos sin dato salen vacíos y señalados. Reviso que no haya valores por defecto engañosos, como fechas o importes de relleno. |
| D3 | I | Cada campo prellenado indica de dónde sale (el mensaje o un documento concreto), para que el tramitador pueda verificarlo. | Prueba manual: en 5 campos al azar, el origen señalado contiene el dato. **[POR CONFIRMAR]** si para la demo basta a nivel de documento o hace falta a nivel de fragmento. |
| D4 | B | Todos los datos de la demo son inventados y la pantalla lo indica de forma visible (por ejemplo, con una banda "Datos de demostración"). | Reviso los fixtures: ninguno procede de un caso real. Compruebo que la banda aparece en todas las vistas. |

### E. Marcas de excepción

| ID | Nivel | Criterio | Cómo lo compruebo |
|---|---|---|---|
| E1 | B | Si un parte tiene una marca de excepción, se ve antes de editar o aprobar: arriba, destacada y con el motivo. | Prueba manual con casos inventados de cada tipo de marca: la marca es visible sin hacer scroll. |
| E2 | B | Aprobar un parte con excepción sigue la regla que se decida en P1 (por ejemplo, bloquear y escalar, o pedir una confirmación reforzada con motivo). La regla está en código, no la decide la IA. | Test por tipo de marca: el comportamiento coincide con la regla aprobada. **Pendiente de P1.** |
| E3 | I | Las marcas las pone una regla fija o la IA de forma trazable. El tramitador no puede quitar una marca sin dejar un motivo registrado. | Test: intentar quitar una marca sin motivo se rechaza; con motivo, queda en el registro. **[POR CONFIRMAR]** si quitar marcas está permitido. |

### F. Editar y devolver

| ID | Nivel | Criterio | Cómo lo compruebo |
|---|---|---|---|
| F1 | B | Editar no envía nada. Las ediciones se guardan como borrador hasta que se aprueba. | Test: editar y guardar; el simulador no recibe nada. |
| F2 | B | Las validaciones de formato y de campos obligatorios se hacen en el servidor con reglas fijas (Pydantic), no solo en el navegador. Un parte inválido no se puede aprobar. | Tests con cargas inválidas enviadas directamente a la API, saltándose la interfaz. |
| F3 | B | Devolver exige un motivo, no envía nada a la aseguradora y deja el parte en un estado identificable. | Test: devolver sin motivo se rechaza; con motivo, el estado cambia y el simulador no recibe nada. |
| F4 | I | Lo que se envía es exactamente la versión que el tramitador vio y confirmó. Si el parte cambia entre la confirmación y el envío, se pide confirmar de nuevo. | Test: se modifica el parte entre la confirmación y el envío; el sistema rechaza o vuelve a pedir confirmación. |

### R. Registro (auditoría)

| ID | Nivel | Criterio | Cómo lo compruebo |
|---|---|---|---|
| R1 | B | Cada aprobación, devolución, edición y envío deja un registro con usuario, tenant, fecha y hora, acción, motivo si lo hay y versión del parte. | Ejecuto el guion completo de la demo y reconstruyo la historia de 3 partes solo con el registro. |
| R2 | I | Queda guardada la diferencia entre el prellenado original y la versión aprobada. Sirve para medir la calidad del prellenado. | Test: después de editar 2 campos y aprobar, la diferencia muestra exactamente esos 2 campos. |
| R3 | I | Lo que se registra no incluye secretos y los registros no se pueden editar desde la aplicación. | Reviso el código y hago una prueba de intento de modificación por la API. |

### U. Uso en la demo

| ID | Nivel | Criterio | Cómo lo compruebo |
|---|---|---|---|
| U1 | I | Un tramitador que no conoce la pantalla aprueba un caso normal y devuelve otro sin ayuda. | Prueba con una persona ajena a la construcción (puede ser Álvaro), con el guion y sin explicaciones previas. Anoto dónde se atasca. |

---

## Cómo lo voy a revisar

1. **Juego de casos inventados.** Lo preparo yo y lo revisa otro puesto. Mínimo:
   - un caso normal;
   - un caso con datos incompletos;
   - un caso con daños personales;
   - un caso con queja del cliente;
   - un caso con un documento ilegible;
   - un caso de otro tenant, para T1.
2. **Tests automáticos con pytest** para A1, A2, A4, A5, T1–T3, E2, E3, F1–F4, R2 y R3. Todos deben pasar en local con Docker Compose.
3. **Guion manual** para A3, D1–D4, E1, R1 y U1, con capturas de cada paso.
4. **Revisión de código** centrada en tres puntos: el origen del tenant, el único camino hacia el envío y la ausencia de secretos o URL reales.
5. **Veredicto con la rúbrica:** seis criterios puntuados de 1 a 5. Cumple si todos tienen 4 o más, la media es de 4,5 o más y no queda ningún problema grave ni medio. Hay hasta 4 rondas; si no cumple tras la cuarta, te lo escalo como atasco.

---

## Preguntas para el socio

- **P1 (cambia el diseño).** ¿Qué pasa al aprobar un parte con marca de excepción?
  - a) No se puede aprobar: va a un responsable.
  - b) Se puede aprobar con una confirmación reforzada y un motivo.
  - c) Depende del tipo de marca.

  Mi propuesta es la (a) para daños personales y la (b) para queja, pero es una regla de negocio y la decides tú.
- **P2 (cambia el diseño).** ¿Qué es exactamente "devolver"? ¿Vuelve al sistema para rehacer el prellenado, vuelve a la bandeja o genera una petición de información al cliente? Si es lo último, es una acción externa y necesita su propio paso de aprobación.
- **P3.** ¿Qué lista cerrada de marcas de excepción usamos en la demo? Ahora solo tengo dos ejemplos.
- **P4.** La parte visual de la pantalla, ¿la hacemos con plantillas servidas por FastAPI o con algo nuevo? Si es algo nuevo, primero hay que justificarlo en DECISIONS.md, porque el stack previsto no incluye ningún framework de frontend.

## Riesgos que vigilo

- **Sesgo de automatización.** Si el prellenado suele acertar, el tramitador acaba aprobando sin leer. D2, D3 y R2 lo mitigan en parte. En la demo no lo resolvemos del todo; lo anoto como lección para el piloto.
- **Confundir el simulador con el portal real** cuando el sistema pase a un cliente. El conector real solo se activa a partir de L2 y con una decisión registrada.
