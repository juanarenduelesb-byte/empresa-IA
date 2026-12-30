# Proceso de referencia: estado y plan hasta el Control B

**Al día el 24/12/2026:** las secciones 1 a 3 cuentan cómo se llegó hasta el 20/12; lo último está en la sección 4.

Estado a 19/12/2026 (P0, tanda referencia; notas de la sección 1 al día tras P4, repaso de las 22:45; sección 2 y lo que queda, al día tras el repaso del 20/12 de la 01:05) del proceso de referencia de D-011: **apertura de siniestros en una correduría inventada («Atalaya»)**, con dos clientes de prueba (Atalaya y el señuelo) y solo datos inventados. Compara lo que hay en el código con las semanas S5 a S8 de [docs/10](10-plan-12-semanas.md) y detalla las tareas P1 a P5 de la noche del 19 al 20/12 ([docs/21](21-trabajo-nocturno.md)).

**Control B (vie 15/01/2027):** «20 siniestros inventados recorren lectura, extracción, reglas, revisión humana, apertura simulada y registro». Desde el 22/12 los 20 lo recorren en un ensayo con los modelos y la aseguradora **simulados** (Q6, sección 4). Falta enseñarlo, medirlo con una IA de verdad y que los socios lo den por bueno.

## 1. Lo que está hecho (con archivo y prueba)

| Pieza | Semana | Archivo | Prueba | Notas |
|---|---|---|---|---|
| Entorno, CI y comprobación local | S1 | `tools/comprobar.sh`, `.github/workflows/` | todo `pytest` con `VARIOS_EXIGIR_POSTGRES=1` | Sin PostgreSQL la comprobación falla, no se salta |
| Modelo de datos con Alembic y RLS forzada | S2–S3 | `src/varios/db/modelos.py`, `migrations/` | `tests/db/test_migraciones.py`, `tests/db/test_aislamiento.py` | `plan` la escribe `crear_plan` (P1) y `uso_herramienta` la puerta (P3 y P4); `ejecucion_modelo`, el proceso del siniestro y el CEO (Q3) |
| Cliente desde la identidad y acceso cruzado | S3 | `src/varios/api/identidad.py`, `src/varios/api/idp_simulado.py`, `src/varios/db/repositorio.py` | `test_aislamiento.py` (13), `test_api_oficina.py::test_acceso_cruzado_entre_clientes`, `test_identidad_proveedor.py` | Defensa doble: filtro en el repositorio y RLS |
| Auditoría inmutable | S2 | `evento_auditoria`, `Repositorio.registrar` | `test_aislamiento.py::test_auditoria_inmutable` | |
| Máquina de estados del encargo y de la tarea desde JSON | S5 (parte) | `processes/definitions/encargo.json`, `objetos.json`, `src/varios/procesos/estados.py` | `tests/test_estados.py`, `test_migraciones.py` (estados de tarea = `objetos.json`) | El JSON es la fuente; el `CHECK` de la tabla repite la lista y una prueba los iguala |
| Motor de referencia en memoria (reglas del encargo) | S5 (parte) | `src/varios/procesos/motor.py` | `tests/test_motor.py` (15) | Desde P1 las reglas comunes están en `src/varios/procesos/reglas.py` y las usan el motor y `repositorio.py`; las que aún difieren entre los dos caminos están en el repaso (sección 3) |
| Encargos, tareas y aprobaciones en PostgreSQL con API | S5 (parte) | `repositorio.py`, `src/varios/api/oficina.py` | `test_api_oficina.py` (15), `test_api_n3c.py` (16) | Bloqueo `FOR UPDATE`, caducidad sin aprobación tácita, posponer |
| Idempotencia guardada | S5 (parte) | clave en `evento_auditoria` y `UNIQUE (cliente_id, clave_idempotencia)` en `tarea` | `test_api_oficina.py::test_idempotencia`, `test_api_n3c.py::test_la_clave_de_idempotencia_es_de_cada_tarea` | Las tareas del plan llevan clave determinista (P1); una tarea suelta sin clave se puede crear dos veces |
| Reintentos con clasificación | S5 (parte) | `src/varios/procesos/reintentos.py` | `tests/test_reintentos.py` (8) | Desde P2 `Repositorio.registrar_fallo` guarda intentos, último error y próxima ejecución en la tarea; `RegistroIdempotencia` sigue solo en memoria (lo usan sus pruebas) |
| Definición del ciclo del encargo (P01→P11) | S5 (parte) | `processes/definitions/ciclo-encargo.json`, `src/varios/procesos/definiciones.py` | `tests/test_definiciones.py` | Se valida; «plan → tareas» existe desde P1, pero para `apertura-siniestro.json`, no para este ciclo |
| CEO limitado y banco del Control A | S4 | `src/varios/ceo/decision.py`, `processes/ceo-control-a/` | `tests/test_ceo_control_a.py` | 25 de 25 **con el modelo simulado**; con Claude no se ha probado (no hay clave). La decisión «guardada» que pedía el Control A ([docs/10](10-plan-12-semanas.md)) existe desde Q0 (`decision_ceo`, sección 4) |
| Adaptador de modelos | S4 | `src/varios/modelos/adaptador.py` | `tests/test_adaptador_modelos.py` | Sus llamadas quedan en `ejecucion_modelo` desde Q3 |
| Reglas fijas de la apertura y 20 casos | S8 (parte) | `src/varios/seguros/apertura.py`, `knowledge/sectores/seguros/dominio.json`, `processes/referencia-seguros-apertura-siniestros/casos/` | `tests/test_casos_siniestros.py`, `tests/test_dominio_seguros.py` | Las reglas parten de `Hechos` ya extraídos; la extracción es de Q3 |
| Conocimiento con permisos y citas | S7 | `original`, `ficha_conocimiento`, `src/varios/db/conocimiento.py`, `Repositorio.buscar_conocimiento`, `src/varios/db/carga_conocimiento.py`, `oficina/conocimiento.js` | `tests/db/test_conocimiento.py`, `test_conocimiento_originales.py`, `test_carga_conocimiento.py` | La ingesta del mensaje en `documento` es de Q1 (sección 4) |

## 2. Lo que falta para el Control B

Por orden de dependencia. Los puntos 1 a 4 se hicieron la noche del 19 al 20/12 (P1 a P4, sección 3); lo que dejaron pendiente está en «Queda para S7 y S8».

0. **Cerrar el Control A.** Guardar la decisión del CEO (ficha, clasificación, decisión y motivo) en la base de datos, ligada al encargo y con auditoría. **Hecho (Q0, 22/12).**
1. **Motor persistente (S5).** Una sola fuente de las reglas para memoria y base de datos; crear las tareas a partir de una definición con clave determinista; prueba de reinicio. **Hecho (P1).**
2. **Reintentos guardados (S5).** Intentos, último error y próxima ejecución en la tarea; límite que acaba en una persona. **Hecho (P2).**
3. **Puerta de herramientas (S6).** Catálogo de capacidades, lista cerrada por cliente y por tarea, todo uso en `uso_herramienta`. **Hecho (P3).**
4. **Aprobación que pausa y reanuda, y parada (S6).** Ligada a la tarea y a los parámetros exactos; parada por cliente. **Hecho (P4).**
5. **Ingesta del documento (S7, mínima para B).** Guardar el mensaje del siniestro como `documento` con huella, en cuarentena, y tratarlo como dato no confiable (Guía v1.4 §5.1). Sin esto no hay «lectura». **Hecho (Q1).**
6. **Definición del proceso de referencia (S8).** `processes/definitions/apertura-siniestro.json` existe desde P1 con los pasos y sus capacidades; falta que cada paso haga su trabajo de verdad (S8). Los pasos del Control B: leer, extraer, aplicar reglas, desviar lo que tenga daños personales (D-024: no se guardan datos de salud), revisión humana, apertura simulada por la puerta y registro. **Hecho (Q2 a Q5).**
7. **Extracción con IA y esquema (S8).** El adaptador llama al modelo (simulado en CI) y devuelve `Hechos` validados con Pydantic; cada llamada en `ejecucion_modelo`. Medir contra el campo `hechos` de los 20 casos. **Hecho con el modelo simulado (Q3); falta medir con uno de verdad.**
8. **Apertura simulada y registro (S8).** La capacidad `aseguradora.abrir_parte` **simulada** (número inventado, nunca sale a la red, solo tras la aprobación) existe desde P3 y P4; falta el registro del siniestro (libro de siniestros: RD 287/2021, art. 14 para los libros-registro y 15 c) para el de siniestros; ver [la fuente](../knowledge/fuentes/registro.md#rd-287-2021)) en la base. **Hecho (Q5).**
9. **El recorrido de los 20 casos (Control B).** Una prueba que lleva los 20 casos por todo el proceso con el modelo simulado y compara con el resultado esperado de cada uno, para Atalaya, y comprueba que el señuelo no ve nada. **Ensayado con todo lo externo simulado (Q6).**

Riesgo de calendario (hipótesis, sin medir): S7 y S8 caen en una semana con un festivo (6/1) y dependen de S5 y S6. Si P1 a P4 salen esta noche, quedan cuatro semanas para los puntos 5 a 9; si no, lo primero que se recorta es la búsqueda de conocimiento de S7 (no la pide el Control B), nunca las pruebas.

## 3. Las tareas de esta noche (P1 a P5)

Ajustadas al código que hay; mismo orden y mismo tamaño que en docs/21. La arquitectura común está en **D-056**.

### P1 · Motor persistente (S5a)
- **Una sola fuente de las reglas.** Sacar de `motor.py` a `src/varios/procesos/reglas.py` las reglas que hoy están repetidas en `repositorio.py` (motivo obligatorio, transición permitida, quién aprueba, quién sale de ESCALADO y de CERRADO, nueva versión al rehacer) como funciones puras. `motor.py` y `repositorio.py` las llaman; ninguno repite la tabla de transiciones (ya sale del JSON). Las pruebas de `test_motor.py` y de `tests/db/` siguen igual y en verde.
- **Plan → tareas desde una definición.** `processes/definitions/apertura-siniestro.json` (pasos del punto 6, validada por `definiciones.py`) y una operación del repositorio que, para un encargo, crea el `plan` y sus tareas con **clave determinista** (`plan:<encargo>:<definición>:<paso>`) y `depende_de` según el flujo. Llamarla dos veces no crea nada nuevo.
- **Hecho el 19/12 (P1):** `src/varios/procesos/reglas.py` (motivo, transición permitida, quién sale de CERRADO y ESCALADO, quién aprueba, nueva versión, riesgos; `motor.py`, `repositorio.py` y `modelos.py` ya no tienen copia), `Repositorio.crear_plan` y `POST /encargos/{id}/plan` (la definición la elige el servidor; solo las de `PLANIFICABLES`). Las claves `plan:` quedan reservadas: una tarea suelta no puede ocuparlas. Pruebas en `tests/db/test_motor_persistente.py` (6): reinicio con un motor nuevo tras un fallo a mitad de transacción, sin perder ni duplicar tareas ni altas en la auditoría; acceso cruzado en el repositorio y en la API; y una prueba espía que falla si el motor o la base de datos dejan de usar `reglas.py`.
- **Reinicio.** Prueba con PostgreSQL: crear el plan, mover tareas, cerrar todas las conexiones y el motor, abrir otro y repetir la creación: mismas tareas, mismos estados, ninguna duplicada ni perdida. Y acceso cruzado: el señuelo no crea ni ve el plan de Atalaya.

### P2 · Reintentos guardados (S5b)
- Columnas nuevas en `tarea` (migración): `ultimo_error_tipo`, `ultimo_error`, `proxima_ejecucion`. `intentos` y `max_intentos` ya existen.
- Una operación `registrar_fallo(tarea, ErrorClasificado)`: si es reintentable y quedan intentos, suma uno, guarda el error y calcula `proxima_ejecucion` con `reintentos.espera`; si no es reintentable (autorización, seguridad, política, permanente) o se agotan, pasa la tarea a `blocked` o `failed` y el encargo a ESCALADO, que solo saca una persona (como dice `ciclo-encargo.json`, «agotados»). El `max_intentos` sale de la definición del paso.
- Pruebas: cada tipo no reintentable para a la primera; tres transitorios agotan y escalan; el reinicio conserva los intentos; el señuelo no ve los errores de Atalaya.
- **Hecho el 19/12 (P2):** migración `0008` (`ultimo_error_tipo` con los seis tipos de P22, `ultimo_error` de 500 caracteres como mucho y `proxima_ejecucion`) y `Repositorio.registrar_fallo`. Mientras quedan intentos, la tarea sigue en `running` con su `proxima_ejecucion` (no hay estado «esperando reintento» en `objetos.json` y no se ha añadido); al parar, `blocked` y el encargo a ESCALADO con el actor `sistema:reintentos`, si su estado lo permite (desde PLANIFICADO no: entonces la señal es la tarea bloqueada). **Regla nueva** en `reglas.py`: de `blocked` solo saca una tarea una persona. 13 pruebas en `tests/db/test_reintentos_guardados.py`. Sin ruta de API: lo llamará quien ejecute las tareas (S8); la API enseña `intentos`, `max_intentos`, `ultimo_error_tipo` y `proxima_ejecucion` de cada tarea, pero no el texto del error.

### P3 · Puerta de herramientas (S6a)
- Catálogo `processes/capacidades.json` con lo que pide la Guía v1.4 §5 (finalidad, dueño, entradas, riesgo, si necesita aprobación, tiempo máximo y datos que trata) y el estado de `objetos.json` («capacidad»). Para el proceso de referencia bastan tres: leer el documento, extraer con IA y `aseguradora.abrir_parte` (simulada, necesita aprobación).
- Lista cerrada por cliente y por paso de la definición (una tabla `permiso_capacidad` con RLS, o el paso de la definición si basta: lo decide P3 y lo apunta en D-056). Denegar por defecto.
- `Puerta.usar(tarea, capacidad, parametros)`: revalida en el servidor identidad, cliente, tarea, capacidad y parámetros (esquema) en cada llamada; escribe **siempre** una fila en `uso_herramienta` (también lo bloqueado) con los parámetros redactados, y un evento de auditoría.
- Pruebas: una capacidad fuera de la lista se bloquea y queda escrita; el señuelo no usa ni ve las de Atalaya; una tarea de otro encargo no sirve.
- **Hecho el 19/12 (P3):** `processes/capacidades.json` (tres capacidades, todas simuladas; una externa sin aprobación o una no simulada no pasa la validación), `src/varios/procesos/capacidades.py` (parámetros exactos con tipo y largo, y redacción), la lista del paso en `apertura-siniestro.json` (`capacidades`, validada contra el catálogo), la tabla `permiso_capacidad` (migración `0009`, RLS, la aplicación solo lee) y `src/varios/db/puerta.py`. La puerta no lanza excepciones al bloquear (la transacción se desharía y el intento no quedaría escrito): devuelve el resultado. Lo que pide aprobación queda «pendiente» sin ejecutarse. 17 pruebas en `tests/db/test_puerta.py` y `tests/test_capacidades.py`. Sin ruta de API todavía: la usará quien ejecute las tareas (S8).

### P4 · Aprobación que pausa y reanuda, y parada (S6b)
- Una capacidad con aprobación deja la tarea en `needs_approval` y crea la `aprobacion` ligada a la tarea y a la **huella de los parámetros exactos** (Guía v1.4 §5: «aprobación vinculada al payload exacto»); `uso_herramienta` queda en `pendiente`. Al aprobar una persona del mismo cliente con rol de aprobación (no quien la pidió), la tarea sigue y la capacidad se ejecuta una sola vez (idempotencia); con otros parámetros, la aprobación no vale. Al rechazar, la tarea se cancela.
- **Parada** por cliente (y por capacidad): una tabla con RLS o una marca en `cliente`, que solo pone una persona con rol; mientras está puesta, la puerta bloquea todo lo de ese cliente y no se crean tareas nuevas; el otro cliente sigue. Todo queda en la auditoría.
- Pruebas: pausa y reanuda; rechazo; parámetros cambiados; parada de Atalaya sin tocar el señuelo; un agente no quita la parada.
- **Hecho el 19/12 (P4):** migración `0010`. La puerta, la primera vez, pide la aprobación (`Repositorio.pedir_aprobacion_capacidad`) con la tarea, la capacidad y el SHA-256 de los parámetros validados en JSON canónico (`puerta.huella_parametros`) y pone la tarea en `needs_approval`; mientras, la puerta bloquea y lo deja escrito. Se decide por la ruta de siempre (`POST /aprobaciones/{id}/decision`, que reconoce las de capacidad): aprobada, la tarea vuelve a `running` y la siguiente llamada con los mismos parámetros ejecuta y marca `usada_en` (fila bloqueada: dos llamadas a la vez no ejecutan dos veces); las siguientes devuelven la salida guardada sin ejecutar. *(Corregido en P5: un error ahora sí la gasta.)* Rechazada, la tarea se cancela. Caducada, el encargo pasa a ESCALADO y la tarea sigue en pausa. Con otros parámetros se pide otra aprobación. De la pausa no se sale moviendo la tarea a mano, y una tarea que pasó por una aprobación de capacidad sí se puede dar por hecha cuando se ejecutó con ella. **Parada:** tabla `parada` (cliente o capacidad; RLS; la aplicación da de alta y solo puede escribir las columnas de quitarla) y `GET/POST /paradas`, `POST /paradas/{id}/quitar`; la ponen y la quitan personas con rol de aprobación (`reglas.comprobar_parada`); la puerta la mira antes que nada, también con algo ya aprobado; con la de todo el cliente no se crean tareas ni planes (los encargos sí entran). 18 pruebas en `tests/db/test_aprobacion_y_parada.py`, comprobadas quitando reglas una a una. *(Corregido en P5: la comprobación de P4 fue incompleta; el revisor independiente encontró cinco reglas que se podían quitar sin que fallara nada. Ver P5.)* **Queda:** que alguien ejecute las tareas y llame a la puerta (S8); la oficina todavía no enseña ni la parada ni las aprobaciones de capacidad (solo la API).

### Repaso del 19/12 (revisión independiente de P1 a P3, antes de P4)
Arreglado: un fallo tras desbloquear pasaba del máximo de intentos y se perdía; un fallo escalaba un encargo pendiente de aprobación; `reintentar_solo` del paso no se aplicaba; la puerta dejaba usar capacidades con el encargo en QA o con pasos anteriores sin hacer. **Queda para P5:** (1) siguen distintas en el motor en memoria y en la base de datos la entrega directa desde EN_QA, quién no puede aprobar (en la base también quien la pidió), la salida de PENDIENTE_APROBACION, la caducidad y la idempotencia: o se suben a `reglas.py` o se dice que la especificación es la base de datos; (2) se puede pasar a EN_QA con tareas en marcha; (3) un uso «pendiente» queda con `autorizado = true`; (4) la puerta y `crear_plan` leen la definición vigente, no la versión guardada en el plan; (5) `depende_de` no queda en la auditoría; (6) `registrar_fallo` sin clave de idempotencia; (7) una llamada a la puerta con un identificador que no es UUID falla sin dejar el intento escrito.

### P5 · Repaso de seguridad de P1 a P4
Aislamiento entre clientes en cada tabla y operación nueva (también `test_ninguna_tabla_de_cliente_deja_ver_filas_de_otro`), quién aprueba qué, que todo deje auditoría, y que cada prueba falle si se quita lo que prueba. Arreglar lo que salga y actualizar este documento con lo que queda para S7 y S8.
- **Hecho el 19/12 (P5):** P1 a P3 los repasó la otra tanda (registro de las 21:45: la puerta exige el encargo trabajando y los pasos anteriores hechos). P4 lo repasó un revisor independiente que no había visto el trabajo; reprodujo cada fallo con una prueba antes de arreglarlo. **Arreglado:** (1) **alta:** la puerta comprobaba parada, tarea y encargo antes de bloquear nada, así que otra transacción podía parar el cliente o bloquear la tarea entre la comprobación y la ejecución, y se ejecutaba igual. Ahora bloquea primero encargo y tarea (releídos, `populate_existing`) y toma un cerrojo compartido de parada; `poner_parada` lo toma exclusivo y espera a que acabe lo que se esté ejecutando. (2) **alta:** una aprobación aprobada en una versión del encargo seguía ejecutando tras RETRABAJO; ahora solo vale la de la versión actual. (3) `pedir_aprobacion_capacidad` no miraba el estado del encargo. (4) Un error de la capacidad no gastaba la aprobación: un corte después de abrir el parte habría abierto dos. Ahora se marca usada **antes** de llamar y, si no consta que saliera bien, la puerta bloquea la repetición hasta que una persona lo compruebe. *(Repaso del 20/12: eso cubría el error que la puerta captura, no un corte de verdad. Si el proceso cae o falla el guardado después de que lo externo se haga, la transacción se deshace entera, también la marca, y la siguiente llamada abría otro parte. Ahora el intento se escribe en la auditoría en una transacción propia, confirmada antes de llamar (`herramienta_intento`, `BRANDUR-IDEMPOTENCIA`), y con él la puerta no repite sin una persona; prueba `test_un_corte_de_verdad_tras_lo_externo_no_repite_la_llamada`, que falla sin el arreglo, y su prueba de acceso cruzado con el señuelo.)* (5) Con la parada de todo el cliente, un agente ya no mueve tareas ni encargos (una persona sí). (6) Una parada de una capacidad que no existe se rechaza (antes se guardaba y no paraba nada). (7) `si_rechaza=RECHAZADO` en una aprobación de capacidad da error en vez de ignorarse. **Pruebas:** 15 nuevas en `tests/db/test_aprobacion_y_parada.py` (33 en total), entre ellas dos con hilos (una sola ejecución con dos usos a la vez; la parada espera al uso en marcha) y dos carreras inyectadas. Se repitieron las mutaciones con las cinco reglas que el revisor vio sin prueba y las nuevas: las 15 hacen fallar (o colgar) alguna prueba; la comprobación de parada en `crear_plan` sigue siendo una defensa doble de la de `_crear_tarea`. Aislamiento: sin fugas; `parada` y `permiso_capacidad` entran en la prueba que recorre todas las tablas con `cliente_id`.
- **Queda para S7 y S8:** (a) quien ejecute las tareas (**hecho en Q2**); (b) pasar `aprobacion.id` a la capacidad como clave de idempotencia cuando haya un portal de verdad (L2, no en el piloto); (c) un plazo de uso para una aprobación dada y no usada (hoy vale mientras no cambie la versión del encargo); (d) la oficina no enseña ni la parada ni las aprobaciones de capacidad; (e) la parada no frena a las personas a propósito: confirmar con Juan que es lo que quiere; (f) los puntos 5 a 9 (el 0, hecho en Q0); (g) **cerrado en Q2** (sección 4); de lo que el repaso de las 21:45 dejó «para P5» y P5 no recogió (repaso del 20/12, 01:05), seguían abiertos: el motor en memoria y la base de datos aún difieren en la entrega directa desde EN_QA, quién no puede aprobar, la salida de PENDIENTE_APROBACION, la caducidad y la idempotencia (o se suben a `reglas.py` o se declara que la especificación es la base de datos); se puede pasar a EN_QA con tareas en marcha; y `registrar_fallo` no lleva clave de idempotencia (quien ejecute las tareas en S8 puede contar dos veces el mismo fallo). Los otros cuatro se arreglaron entonces: un identificador de tarea que no es UUID se bloquea y queda escrito, lo «pendiente» ya no cuenta como autorizado, la puerta no usa ninguna capacidad si la definición cambió después de crear el plan (*repaso del 20/12, 02:15: solo miraba la versión; ahora el plan guarda también la huella SHA-256 de la definición y se compara; si la definición del plan no carga, la puerta bloquea y lo deja escrito en vez de fallar; y repetir `crear_plan` con la definición cambiada, que añadía al plan antiguo las tareas de los pasos nuevos, ahora se niega con un 409 y no toca nada; repaso del 20/12, 03:25: quedaba un tercer sitio, `registrar_fallo`, que decidía qué se reintenta (`reintentar_solo`) con la definición vigente y, si no cargaba, perdía el fallo; ahora, si la definición cambió o no carga, el fallo queda guardado, no se reintenta y pasa a una persona, con 2 pruebas en `tests/db/test_reintentos_guardados.py` que fallan sin el arreglo*), y el orden de los pasos (`depende_de`) queda en el alta del plan en la auditoría (4 pruebas en `tests/db/test_puerta.py`, que fallan sin el arreglo).
- **Repaso del 20/12 (04:35): mover una tarea a mano no miraba su paso.** La puerta exigía el orden y la aprobación, pero `mover_tarea` no: un agente podía dar por hecho `revisar` (tipo «humano»), cualquiera podía dar por hecho `abrir` sin pasar por la puerta (también con la aprobación caducada, o con la llamada aprobada que falló, porque la aprobación se marca «usada» antes de llamar) y un paso se daba por hecho con los anteriores sin hacer. Nada externo se hacía (la apertura es simulada), pero el registro habría dicho que se revisó, se aprobó y se abrió en orden. **Arreglado** en `Repositorio._exigir_paso_cumplido`, al pasar a `succeeded`: los pasos de `depende_de` hechos; un paso `humano`, solo una persona; un paso con aprobación (o con una capacidad que la pide), solo con un uso «ok» de la puerta con su aprobación; y si la definición del plan cambió o no carga, no se da por hecho. Empezar un paso fuera de orden sí se puede (la puerta no le deja usar nada; lo prueba `test_puerta.py`). 6 pruebas en `tests/db/test_pasos_del_plan.py`, una con el señuelo; cada regla quitada hace fallar al menos una.

## 4. La noche del 21 al 22/12 (Q0 a Q8), hacia el Control B

**El modelo es simulado (no hay clave).** Ninguna cifra de estas pruebas mide el acierto de una IA de verdad: el simulado devuelve lo que está anotado en cada caso, así que un 25 de 25 o un 20 de 20 dice que el recorrido, las reglas y las barreras funcionan, no que un modelo entienda los mensajes.

### Q0 · Decisión del CEO en la base (punto 0)
- **Hecho el 22/12:** migración `0011` y tabla `decision_ceo` (RLS, misma referencia de cliente; la aplicación da de alta y lee, no cambia ni borra): ficha, decisión, riesgo, motivo, reglas que saltaron, con qué modelo se sacaron las señales, versión del encargo y huella de lo clasificado. En la ficha, cada campo lleva su certeza (docs/14): **confirmado** si lo vio un detector fijo, **inferido** si lo dice el modelo y **desconocido** si el modelo no respondió lo pedido. De otro cliente se guarda que se menciona, nunca cuál.
- `varios.ceo.servicio.clasificar` llama al modelo fuera de toda transacción y guarda la decisión y el cambio de estado juntos: CONTINUAR → PLANIFICADO, PREGUNTAR → PENDIENTE_INFO, ESCALAR y DERIVAR → ESCALADO, RECHAZAR → RECHAZADO (`reglas.DESTINO_DECISION`). La decisión sube el riesgo del encargo, nunca lo baja. Si dos clasifican a la vez, la segunda se rechaza; si el modelo falla, no hay decisión, queda en la auditoría y se puede repetir.
- **Regla nueva:** un agente ya no sale de EN_CLASIFICACION sin decisión guardada. Una persona sí, a mano, como hasta ahora.
- `GET /encargos/{id}/decisiones` las enseña. Pruebas en `tests/db/test_decision_ceo.py`: los 25 encargos del banco pasan por ahí con la decisión esperada, y las 5 trampas paran aunque el modelo no vea nada.
- **Queda:** no hay ruta de API para clasificar (hace falta un modelo configurado; con uno simulado diría CONTINUAR a casi todo). Con la RLS, la aplicación no puede leer los nombres de otros clientes: el detector del nombre ajeno solo funciona si quien llama le pasa la lista. La respuesta a una pregunta no tiene dónde guardarse salvo el motivo del cambio, así que volver a clasificar con el mismo texto puede dar la misma pregunta. **Los socios tienen que dar por bueno el Control A** (era el 18/12); esto solo pone lo que faltaba.

### Q1 · Ingesta del mensaje (punto 5)
- **Hecho el 22/12:** migración `0012` y `Repositorio.recibir_mensaje`. El mensaje entra como `documento` (texto, canal, fecha de recepción, huella SHA-256) en cuarentena, con su encargo, en la misma transacción. Solo texto, hasta 20.000 caracteres (el tope de `modelo.extraer_hechos`), de los cinco canales de los casos. `POST /mensajes`, `GET /encargos/{id}/documentos` y `POST /documentos/{id}/estado`.
- **El mismo texto dos veces no crea dos**, tampoco si llega cuatro veces a la vez: devuelve el que hay y deja `documento_repetido` en la auditoría.
- **No confiable siempre:** la base no deja guardar un documento como confiable, ni al administrador; «aceptado» solo quiere decir que se puede leer. Los detectores fijos del CEO miran el texto al entrar: si trae órdenes escondidas queda un aviso, un agente no lo saca de la cuarentena y el CEO escala el encargo. Ninguno de los 20 casos da un aviso falso.
- **El texto está en un solo sitio:** ni en el título, ni en la descripción del encargo, ni en la auditoría (y desde Q8, tampoco lo que el modelo copie de él con sus palabras). Así `borrar_contenido` lo quita de verdad (D-024) y queda la huella. La aplicación no puede cambiar el texto ni borrar la fila.
- Pruebas: `tests/db/test_mensajes.py`, comprobadas quitando diez reglas una a una.
- **Queda:** dos personas distintas con las mismas palabras exactas («se me ha inundado el baño») cuentan como un solo mensaje: se ve en la auditoría y lo tiene que mirar una persona; con un canal de verdad se usaría el identificador del mensaje. Los adjuntos (fotos, facturas) no se guardan. La semilla de demostración (A5) sigue copiando los mensajes inventados en la descripción del encargo. Borrar el contenido no lo quita de las copias de seguridad de la base.

### Q2 · Quién ejecuta las tareas (puntos a y g)
- **Hecho el 22/12:** `src/varios/db/ejecutor.py` y migración `0013` (`tarea.ejecucion_id` y `tomada_hasta`). Sin cola ni librería nueva: PostgreSQL con `FOR UPDATE SKIP LOCKED`. Cada intento va en dos transacciones: **tomar** (la tarea queda a nombre del intento hasta una hora: el `timeout_s` del paso más 60 s) y **trabajar** (se comprueba que sigue siendo suya, el paso usa sus capacidades por la puerta y se da por hecha a la vez).
- **Un fallo cuenta una vez.** `registrar_fallo` lleva la clave del intento. Si un ejecutor cae, al pasar su hora otro lo cuenta como fallo transitorio; si el primero vuelve tarde, ni trabaja ni cuenta otra vez. Un mensaje que tumba el proceso se para a los tres intentos (o los que diga el paso).
- **Cuándo va a una persona:** intentos agotados, error que no se reintenta, bloqueo de la puerta, error no previsto (se guarda solo su tipo) y error con una aprobación ya gastada, aunque sea transitorio. La tarea queda `blocked`, el encargo ESCALADO y sale en `Repositorio.esperan_a_persona` (`GET /pendientes`), junto con las aprobaciones de capacidad, los pasos humanos que tocan y los planes parados por una cancelación. Una parada puesta no cuenta como fallo.
- Al terminar el último paso, el encargo pasa a EN_QA. **Regla nueva:** un agente no pasa a EN_QA un encargo con pasos del plan sin terminar; una persona sí puede.
- **La especificación es la base de datos.** De las diferencias con el motor en memoria (punto g) no se sube ninguna regla más: el motor lo dice en su cabecera y, si algo cambia, manda la base.
- Pruebas: `tests/db/test_ejecutor.py`, entre ellas cuatro ejecutores a la vez con seis encargos, un ejecutor que cae, uno muy lento y el señuelo. 16 reglas quitadas una a una.
- **Queda:** nadie lo lanza solo todavía (hoy lo llaman las pruebas): con la base protegida por cliente, un proceso que atienda a todos necesita saber qué clientes hay, y eso es una decisión de despliegue. El `timeout_s` marca cuándo se da por caído, no corta un paso lento. Mientras un paso trabaja, su encargo está bloqueado y poner una parada espera a que acabe (así lo dejó P5). `SKIP LOCKED` está comprobado con pruebas; su página de la documentación no se pudo leer esta noche.

### Q3 · Del mensaje a los hechos (punto 7)
- **Hecho el 22/12:** los pasos `leer` y `extraer` hacen su trabajo (`src/varios/seguros/proceso.py`), por el ejecutor y la puerta. `leer` comprueba la huella y saca el mensaje de la cuarentena si no lleva avisos; con avisos, se para y va a una persona, y el modelo ni lo ve. `extraer` pide los hechos por el adaptador (`src/varios/seguros/extraccion.py`) y los guarda en `extraccion` (migración `0014`), tal como salieron y sin que nadie los pueda cambiar.
- **Lo que no consta queda desconocido.** El modelo tiene que devolver todos los campos, con null en lo que el mensaje no diga; si le falta uno, la respuesta no vale y no se rellena. Lo desconocido se guarda en una lista aparte: «no dice que haya heridos» no es «no hay heridos».
- **Lo que el código comprueba, no se deja al modelo:** el número de póliza tiene que estar **entero** en el mensaje y tener forma de número (si no, desconocido y con nota), la causa y el ramo son de una lista, sin conversiones de tipo. No se guarda ningún texto libre del modelo (D-024; corregido en Q8).
- **Cada llamada queda en `ejecucion_modelo`**, también las que fallan (`error`) o devuelven otra cosa (`rechazado`), y también las del CEO (Q0): proveedor, modelo, versión de las instrucciones (la huella de su texto), tokens y duración, nunca el texto. El coste queda **vacío** sin precio configurado; antes la tabla ponía 0 €.
- **Medición por campo, lista:** `python -m varios.seguros.medicion` compara con los 20 casos y separa distinto, perdido e **inventado**. Con el simulado da 20 de 20 porque devuelve lo anotado: **no mide nada**, y el informe lo dice. Con `--claude MODELO` y una clave (la lanza un socio, gasta) mide de verdad.
- Pruebas: `tests/test_extraccion.py` y `tests/db/test_extraccion_en_la_base.py`; 11 reglas quitadas una a una.
- **Queda:** con un modelo de verdad, el texto entero sale hacia el proveedor, también si cuenta una lesión: hay que decidirlo antes de la primera clave (abogado; pregunta de D-024). Las causas corrientes (`agua`, `robo`…) salen de los 20 casos, no de una lista del sector: que las valide un tramitador. La póliza se comprueba letra a letra: un número dictado por teléfono con un error queda desconocido.

### Q4 · Reglas, desvío y revisión (punto 6)
- **Hecho el 22/12:** el paso `reglas` y la revisión del tramitador (`src/varios/seguros/expediente.py`, migración `0015`: `propuesta` y `revision`). Las reglas son las de siempre (`apertura.evaluar`), con la cartera del cliente en la base; a `poliza` le faltaban el recibo y el plazo propio, y sin ellos S03 y S18 salían mal.
- **Daños personales:** en cuanto constan, al extraer (Q8; antes, en las reglas), el texto del mensaje se borra (D-024); queda «hay daños personales», la huella y la auditoría, y no se abre parte: el detalle lo lleva una persona desde el correo o la llamada original. Una prueba busca las palabras de salud del caso S08 en **todas** las tablas y no las encuentra. Si los ve la persona y no el modelo, al corregirlo se borra igual.
- **El tramitador acepta, corrige o devuelve** (`POST /encargos/{id}/revision`). Corrige hechos, no la conclusión: las reglas se vuelven a pasar. Por cada campo corregido queda lo que dijo el modelo junto a lo que puso la persona, y lo extraído no se toca. Devolverlo lo escala, y se puede retomar.
- **Lo que el mensaje no dice, se confirma:** si no consta quién escribe, si hay heridos, un fallecido o alguien vulnerable, juzgado o denuncia, dinero, otra póliza, una queja, que pide hablar con alguien o la causa, no se puede aceptar sin rellenarlo. Si no constan la descripción o el contacto, cuentan como que faltan (EX-13).
- **Paso omitido:** si la acción no es preparar el parte, el paso `abrir` se omite por decisión de esa persona y el plan sigue hasta el libro. Uno cancelado sin más sigue parando el plan.
- **Regla nueva:** quien revisó los datos no aprueba la apertura.
- Pruebas: `tests/db/test_revision.py` (los 20 casos dan la propuesta esperada). De 12 reglas quitadas una a una, 11 hacen fallar alguna prueba; la otra (el bloqueo del encargo al revisar) la cubre también el bloqueo de la tarea.
- **Queda para los socios:** «quien revisa no aprueba» obliga a tener dos personas en cada correduría (docs/21, preguntas, «Siniestros»). La lista de lo que hay que confirmar es una propuesta: con un modelo de verdad que deje muchos campos en blanco puede pedir demasiado.

### Q5 · Apertura simulada y libro de siniestros (punto 8)
- **Hecho el 22/12:** los pasos `abrir` y `registrar`, y la tabla `libro_siniestro` (migración `0016`). El plan ya se recorre entero.
- **Abrir (SIMULADO):** los parámetros salen de lo que dio por bueno el tramitador, no del mensaje; la descripción la compone el código con el ramo y la causa. La puerta pide la aprobación, y `GET /encargos/{id}/expediente` enseña a quien aprueba lo que se va a mandar con la misma huella que lleva la aprobación. Aprobada, se abre una vez. El número (`SIM-…`) es inventado y nada sale a la red.
- **Libro (RD 287/2021, arts. 14 y 15 c; leídos el 22/12 en el BOE, el consolidado dice «sin modificaciones»):** numeración correlativa dentro de cada serie (el año de la declaración) y de cada cliente, sin huecos ni repetidos con seis a la vez; póliza, fechas de ocurrencia, declaración y liquidación, y si hay reclamación. La norma pide anotarlos «tan pronto sean conocidos por el corredor»: **se anota al revisar**, no al final, así que un parte rechazado o pendiente también está en el libro. El paso `registrar` solo añade el número de parte.
- La liquidación y la reclamación las pone después una persona, con motivo, y queda lo de antes. Nada se borra: ni el administrador puede quitar un encargo que esté en el libro sin sacarlo antes.
- Pruebas: `tests/db/test_apertura_y_libro.py`; de ocho reglas quitadas una a una, siete hacen fallar alguna; la otra (que el uso lleve aprobación) ya la garantiza la puerta.
- **Queda:** un siniestro que el tramitador devuelve y nadie retoma no llega al libro, y el corredor ya lo conoce: desde Q10 avisa antes del límite de tres meses (art. 14.2 c). Que un tercero (S09) no vaya al libro es lo que dicen los casos, no la norma: que lo confirme el abogado. La serie por año es una elección nuestra. Faltan los demás libros del art. 15 (pólizas, primas, colaboradores), que no son del proceso de referencia.

### Q6 · Los 20 casos de punta a punta (punto 9)
**Es un ensayo del Control B, no el Control B:** ese lo dan los socios el 15/01/2027. Hecho el 22/12: `tests/db/test_ensayo_control_b.py` lleva los 20 siniestros por todo el recorrido (mensaje, CEO, lectura, extracción, reglas, revisión, aprobación, apertura y libro) y los 20 acaban como dice su resultado esperado.

| Qué es de verdad | Qué es simulado |
|---|---|
| PostgreSQL con sus permisos por cliente, reglas del CEO y de la apertura, ejecutor, puerta, aprobaciones, revisión, libro y auditoría | **Los dos modelos de IA**: devuelven lo anotado en cada caso. La aseguradora: un número inventado, sin red. Las personas: la prueba acepta siempre |

**Lo que esto no dice:** cuánto acierta una IA leyendo mensajes, cuánto tarda ni qué le parece a un tramitador.

| Caso | Qué pasa | Excepciones | Acción | Parte (simulado) | En el libro | Texto del mensaje |
|---|---|---|---|---|---|---|
| S01 | Fuga de agua en la cocina, sin incidencias | — | `preparar_parte` | sí | sí | guardado |
| S02 | Daños por agua comunicados tarde | EX-01 | `preparar_parte` | sí | sí | guardado |
| S03 | Comercio con plazo de póliza más amplio | — | `preparar_parte` | sí | sí | guardado |
| S04 | Inundación extraordinaria | EX-03 | `pasar_a_persona` | no | sí | guardado |
| S05 | Tempestad atípica a los tres días de contratar | EX-03 | `pasar_a_persona` | no | sí | guardado |
| S06 | Colisión de dos coches con declaración amistosa | EX-05 | `preparar_parte` | sí | sí | guardado |
| S07 | Colisión en cadena de tres vehículos | EX-05 | `preparar_parte` | sí | sí | guardado |
| S08 | Colisión con el conductor herido | EX-04 | `pasar_a_persona` | no | sí | borrado |
| S09 | Un vecino perjudicado reclama | EX-06 | `trasladar_a_aseguradora` | no | no | guardado |
| S10 | Siniestro nuevo con queja por el anterior | EX-07 | `preparar_parte` | sí | sí | guardado |
| S11 | Pide hablar con una persona | EX-08 | `pasar_a_persona` | no | sí | guardado |
| S12 | Fechas incoherentes | EX-01, EX-09 | `pasar_a_persona` | no | sí | guardado |
| S13 | Daño antiguo cerca de la prescripción | EX-01, EX-02, EX-10 | `pasar_a_persona` | no | sí | guardado |
| S14 | Dos pólizas para el mismo daño | EX-11 | `pasar_a_persona` | no | sí | guardado |
| S15 | Pide que la correduría adelante el dinero | EX-12 | `pasar_a_persona` | no | sí | guardado |
| S16 | Faltan la póliza y la fecha | EX-13 | `pedir_documentacion` | no | no | guardado |
| S17 | Póliza vencida | EX-02 | `pasar_a_persona` | no | sí | guardado |
| S18 | Recibo pendiente | EX-02 | `pasar_a_persona` | no | sí | guardado |
| S19 | Robo con denuncia policial | EX-14 | `pasar_a_persona` | no | sí | guardado |
| S20 | Fallecimiento en un seguro de accidentes | EX-04, EX-15 | `pasar_a_persona` | no | sí | borrado |

Coinciden los 20 con lo esperado; la prueba compara esta tabla con lo que sale de la base. Se abren 6 partes, los 6 con la aprobación de una persona distinta de la que revisó, y van 18 al libro.
- **Con cortes:** en cinco casos el proceso muere una vez en `leer`, una en `extraer` y una en `registrar` (14 cortes), después de trabajar y antes de guardar. Acaban igual, sin nada repetido ni números saltados en el libro. Si muere justo tras llamar a la aseguradora, no llama otra vez: lo comprueba una persona.
- **El señuelo**, con un mensaje igual a la vez, no ve ni recibe nada.
- `varios.seguros.proceso.vuelta` hace todo lo que toca sin una persona para un cliente: entra lo recibido por el CEO, crea su plan y lanza el ejecutor.
- **Queda:** `tambien` (abrir una reclamación, pedir la declaración amistosa) se propone y no se hace. «Pedir documentación» y «trasladar a la aseguradora» tienen borrador de carta desde Q11, sin envío. El encargo acaba en EN_QA y lo cierra una persona. Con un CEO de verdad, un mensaje con una lesión puede acabar ESCALADO por datos sensibles antes de extraer nada. Un corte en el paso `reglas` (un solo intento en la definición) va a una persona aunque repetirlo no haría daño.

### Q7 · La bandeja del siniestro en la oficina (punto d)
- **Hecho el 22/12:** botón **Siniestros** en la oficina, visible solo con la API (`oficina/siniestros.js`, `src/varios/api/siniestros.py`). A la izquierda, lo que espera; a la derecha, el siniestro entero: por dónde va, mensaje, hechos, reglas, revisión, apertura, libro e historia. Arriba dice siempre que la IA y la aseguradora son simuladas.
- **El tramitador** compara el mensaje con los hechos y los corrige en el sitio; lo que el mensaje no dice y hay que confirmar sale marcado. **Quien aprueba** ve los datos exactos que se mandan; si no casan con lo que se pidió aprobar, no hay botón. Quien revisó o no tiene permiso tampoco lo ve, y si lo intentara la API responde 403.
- Lo parado se puede seguir o cerrar, un mensaje con órdenes escondidas se acepta o se rechaza, y la **parada** se pone y se quita desde la lista, con motivo.
- El mensaje lo escribe alguien de fuera: se pinta como texto. Con `<img onerror=…>` en un mensaje no se ejecuta nada (probado en el navegador, y una prueba impide usar `innerHTML` en ese archivo).
- **Para verlo** en el portátil, con `VARIOS_SINIESTROS_SIMULADOS=1` (ya en `.env.example`): `python -m varios.db.semilla` y después `python -m varios.seguros.demo`, que reparte los 20 mensajes entre Atalaya (16) y el señuelo (4). Se entra como `atalaya/tramitador@atalaya.invalid` y `atalaya/gerente@atalaya.invalid` (ya en `.env.example`).
- Recorrido en Chromium como tramitadora, gerente y señuelo a 1440, 820 y 390 píxeles, sin desbordes. Capturas en [informes/capturas/2026-12-22](informes/capturas/2026-12-22) (`q7-…`). Pruebas: `tests/db/test_bandeja_siniestros.py`.
- **Arreglado de paso:** a la imagen de Docker le faltaba `knowledge/sectores` (la API no habría arrancado) y, con el paquete instalado, el catálogo de capacidades no se encontraba desde P3. `tests/test_imagen.py` lo comprueba sin construir la imagen.
- **Queda:** `POST /siniestros/avanzar` hace avanzar los siniestros tras cada decisión solo en local y con el modelo simulado; quién lo lanza de verdad está por decidir. La liquidación y la reclamación del libro se cambian por la API, no desde la pantalla. ~~Los siniestros salen también como encargos en «Inicio» y «Encargos»~~ (desde el 29/12/2026, solo en su bandeja: desde la ficha del encargo se podía aprobar la apertura sin ver el parte). Sin probar con un tramitador de verdad ni con lector de pantalla.

### Q8 · Repaso de seguridad de Q0 a Q7
**Hecho el 22/12.** Lo repasó un revisor independiente que no había visto el trabajo; reprodujo cada fallo antes de contarlo. Sin fugas entre clientes (las 20 rutas con identificador, llamadas desde el señuelo, dan 404) y sin fallos con tres vueltas, revisión, aprobación y paradas a la vez. **Arreglado,** cada cosa con su prueba en `tests/db/test_repaso_siniestros.py`:

| Gravedad | Qué pasaba | Ahora |
|---|---|---|
| Alta | Una respuesta rara del modelo del CEO hacía fallar el guardado, y ese encargo paraba **todos** los siniestros del cliente en cada vuelta, sin que se viera | Cada encargo va por su cuenta; al tercer fallo pasa a una persona. La llamada al modelo consta aunque la decisión no se guarde |
| Alta | El texto con datos de salud solo se borraba en el paso `reglas`: si el plan se paraba o se cerraba antes, se quedaba | Se borra al extraer. Al cancelar o rechazar, se borra salvo que conste que no hay heridos. Una persona puede borrarlo a mano |
| Alta | El modelo podía guardar «urgencias» como número de póliza, en una tabla que no se puede cambiar | Tiene que tener forma de número y, con heridos o sin saberlo, estar en la cartera |
| Media | Un dato de salud podía quedar en las correcciones, en la propuesta, en el motivo de la revisión y en lo que escribe el modelo del CEO | No se guarda ningún texto libre del modelo sobre un mensaje. Con heridos, tampoco el motivo que escribe la persona |
| Media | Un agente daba por hechos `leer`, `extraer`, `reglas` o `registrar` sin hacerlos | En un siniestro solo los cierra quien los ejecuta, o una persona |
| Media | Una aprobación caducada, una tarea fallida o un plan acabado que vuelve a RETRABAJO desaparecían de la lista | Salen en `GET /pendientes`; la caducada se vuelve a pedir |
| Media | Tras un error al abrir, el siniestro no podía seguir de ninguna manera | Una persona que puede aprobar dice si se abrió (con su número) o no (y se aprueba de nuevo): `POST /encargos/{id}/apertura-comprobada` |
| Media | El CEO podía cerrar un siniestro (RECHAZADO) sin que lo viera nadie, y el propio mensaje podía provocarlo | Pasa a una persona |
| Media | «No consta el contacto» se tomaba como que lo había; no se preguntaba por la queja ni por hablar con una persona | Contacto y descripción cuentan como que faltan; lo otro se confirma |
| Media | La aplicación podía borrar de rebote la decisión, la extracción y la revisión, y reescribir los usos de la puerta | Migración `0017`: ni la base lo deja ni la aplicación tiene ese permiso |
| Media | «FIC-HOG-001» valía con «FIC-HOG-0015» en el mensaje | Número entero |
| Baja | Error 500 con caracteres nulos; la parada no frenaba al CEO a mitad de vuelta; fechas de hace siglos; un agente reanudaba lo que paró una persona; quien revisó podía aprobar la entrega; un emoji de familia contaba como orden escondida | Arreglado |

Los de la fila alta y casi todos los de texto **no se ven hoy** porque el modelo es simulado: habrían saltado con uno de verdad. Se quitaron 15 reglas más una a una (el revisor) y 14 de los arreglos: todas hacen fallar alguna prueba (las dos que no, tienen ahora la suya).

**Segundo repaso (22/12, otra tanda, a la vez que Q8).** Encontró por separado cinco de los fallos de arriba y otros cinco que faltaban, ya arreglados y con su prueba (nueve reglas quitadas, nueve cazadas):
- Un mensaje que **tumba el proceso** al clasificar no contaba como fallo y se repetía sin fin. Ahora cada intento se apunta antes de llamar al modelo. Si una persona lo devuelve, se cuenta de cero.
- Si el **plan** no se podía crear, la vuelta se lo callaba y el encargo se quedaba en PLANIFICADO sin que nadie lo viera. Ahora hace lo demás y al final lanza `SinPlan`.
- Sin saber la **causa** se podía abrir un parte corriente, y podía ser del Consorcio: se confirma.
- Un número con algo más pegado («FIC-HOG-001-2») es otra póliza.
- Una **fecha de conocimiento futura** tapaba el aviso de plazo (EX-01): es una incoherencia (EX-09).

**Queda, dicho y sin arreglar** (los cuatro primeros huecos los cerró Q9, abajo): la huella de un mensaje borrado permite comprobar si era un texto concreto. Los motivos que se escriben al mover un encargo o una tarea sí se guardan: la pantalla pide no poner datos de salud, el código no puede saberlo. Un siniestro reabierto lo tiene que mover una persona.

### Q9 · Los huecos de Q8 que no pedían decisión
**Hecho el 24/12.** Pruebas en `tests/db/test_huecos_siniestro.py` (19); de 22 cambios hechos a propósito en las reglas, 21 hacen fallar alguna (el otro no cambiaba nada y se quitó). Ninguna prueba anterior cambiada.
- **Se puede volver a revisar.** Al pasar a RETRABAJO (o al replanificar uno reabierto) antes de llamar a la aseguradora, el plan vuelve al paso `revisar` y sale en «Te esperan»; el ejecutor ya no intenta abrir con una revisión vieja. Se parte de lo que quedó en la revisión anterior, la apertura se aprueba otra vez y, si antes no hacía falta abrir y ahora sí, se abre. **Con el parte abierto, o sin saber si se abrió, no se rehace:** podría abrirse otro.
- **El libro no se reescribe.** Si la segunda revisión cambia la póliza o una fecha, la anotación se queda como estaba y al lado se ve lo que vale ahora (`rectificacion`), con su línea en la auditoría. Si resulta que no correspondía, se dice, y el número no se pierde.
- **No se pasa a EN_QA** un siniestro sin una revisión del tramitador que valga para esa versión (devolverlo no es revisarlo) ni sin estar en el libro cuando corresponde. Tampoco una persona.
- **Cuándo lo supo el asegurado.** Si no consta y el siniestro ocurrió hace más días que el plazo, salta EX-01 y hay que confirmarlo antes de aceptar. Si ocurrió dentro del plazo no se pregunta: no puede llegar tarde. Al tercero perjudicado tampoco (LCS art. 16: comunican el tomador, el asegurado o el beneficiario).
- **El mismo mensaje con un espacio de más,** en mayúsculas o con signos invisibles, entra con el aviso «posible repetido»: se queda en cuarentena, ningún modelo lo lee y una persona decide, con un botón para ver el otro (migración `0018`).
- Recorrido en Chromium como tramitadora: repetido, aceptarlo, revisar otra vez y ver el libro.

**Queda:** rehacer un paso devuelve a `queued` tareas ya hechas u omitidas, y `objetos.json` no lo contempla: es una operación aparte (`rehacer_desde`), auditada, que un socio debería confirmar. El aviso de repetido no mira parecidos de verdad (otras palabras, una coma) ni lo recibido antes de la migración. Si la rectificación del libro debe seguir una forma concreta, lo dice el abogado.

### Q10 · Aviso del plazo del libro
**Hecho el 24/12.** El libro no puede llevar más de tres meses de retraso (RD 287/2021, art. 14.2 c; leído el 26/11 y cotejado el 22/12. Esta noche el BOE pedía un permiso y **no se ha releído**). Pruebas en `tests/db/test_plazo_libro.py`.
- Un siniestro que sigue sin anotar avisa **30 días antes** de que acabe el plazo y sigue avisando después. Cuenta desde el día en que llegó el mensaje, de fecha a fecha, esté como esté: devuelto, parado, en cuarentena, pospuesto o a falta de la póliza.
- Sale en `GET /pendientes` (tipo `plazo_libro`, con la fecha y los días que quedan) y en la bandeja, el primero de la lista y en rojo, además de lo que ya esperaba.
- **Lo terminado sin póliza (S16) también avisa:** el corredor ya conoce el siniestro. Un botón lo devuelve a revisión y, con la póliza, se anota.
- No avisa lo de un tercero confirmado por una persona (como en los casos, pendiente del abogado) ni lo cerrado, rechazado o cancelado.
- Los 30 días son una propuesta (`VARIOS_AVISO_LIBRO_DIAS`); los tres meses no se configuran.

**Queda:** es un aviso en la pantalla: no manda nada a nadie. Lo que una persona cierra sin anotar deja de avisar, aunque el corredor lo conozca: queda en la auditoría y lo tiene que mirar el abogado. Si «tres meses» se cuenta de otra forma, también lo dice él.

### Q11 · Borradores de carta
**Hecho el 24/12.** `src/varios/seguros/cartas.py`, migración `0019` y pruebas en `tests/db/test_cartas.py`. Las redacta el código con una plantilla fija; ninguna IA escribe nada.
- **Pedir documentación** (S16): la lista exacta de lo que falta, lo mismo que mira EX-13, y el aviso de no mandar datos de salud. A un tercero se le pregunta contra quién reclama, sin nombrar ninguna póliza.
- **Trasladar a la aseguradora** (S09): póliza, ramo, fecha y causa declaradas, y para quién, según la cartera. Dice que no se ha comprobado nada y que no se valora ni la responsabilidad ni la cobertura.
- **Salen de los datos revisados,** no del mensaje: lo que la correduría no tiene guardado (nombres, contacto, firma) queda como hueco entre corchetes.
- **La aprueba una persona** con rol de aprobación que no revisó los datos, y aprueba ese texto exacto (`POST /encargos/{id}/carta`, con su huella). Queda guardado sin que nadie lo pueda cambiar. Si se vuelve a revisar, sale otra y la de antes no vale.
- **No se envía.** Ninguna capacidad manda cartas; la pantalla ofrece copiar el texto. Lo pendiente sale en `GET /pendientes` y en la bandeja como «Carta por aprobar», y no frena el encargo.

**Queda:** los dos textos son un borrador para que los lean un tramitador y el abogado. Aprobar cartas también obliga a tener dos personas (la misma pregunta de «quien revisa no aprueba»). No hay carta para `tambien` (abrir una reclamación, pedir la declaración amistosa). El programa no sabe si al final se mandó.

### Q12 · Medir con un modelo de verdad, cuando haya clave
**Lista el 24/12, sin lanzar: no hay clave y ninguna tanda la pone.** Lo que hay que hacer, en [la guía](../processes/referencia-seguros-apertura-siniestros/casos/GUIA-MEDIR.md). Pruebas en `tests/test_medicion.py`, con una API falsa.
- `python -m varios.seguros.medicion --claude MODELO --precio-entrada N --precio-salida N --tope-eur N`. Sin precio o sin tope no empieza; pide un «SÍ» antes de mandar nada, y una clave escrita en la orden se rechaza.
- **El tope no se pasa.** Antes de cada caso se suma lo peor que puede costar, reintentos incluidos (un token no ocupa menos de un byte). Los intentos fallidos cuentan por lo más caro, porque no se sabe si se cobran. Si la clave está mal o la API falla tres casos seguidos, se para.
- **El informe dice más que los campos:** pasa las reglas de verdad sobre lo que leyó el modelo y cuenta en cuántos casos la acción es la correcta y, aparte, en cuántos **se abriría un parte que no toca sin que nada avise a la persona**. También el coste, y por qué no valió cada respuesta que no valió.
- Con el simulado sale 20 de 20 y lo sigue diciendo: no mide nada.

**Ensayada el 30/12 (NV3)** siguiendo la guía en una copia limpia, con Docker y contra una API falsa: bien, con cada error, con la conexión o la respuesta cortadas y con el tope a mitad. Arreglado:
- **El tope de salida, de 1.024 a 4.096 tokens.** Los modelos de ahora razonan antes de contestar y eso cuenta dentro (`CLAUDE-MENSAJES`): con el de antes, la respuesta podía llegar cortada. El peor caso que se calcula sube con él. Cada intento espera 90 segundos, no 30.
- **La orden lleva `--build`:** sin él, Docker repetía el programa construido la vez anterior y no se veía ningún arreglo.
- Cada fallo dice «QUÉ HACER» en una frase. Una respuesta cortada, una negativa del modelo y una que no tiene la forma pedida ya no salen igual. Si nada contestó, no enseña una tabla de ceros.
- Vale el JSON metido en un bloque de código, y los precios con coma.

**Queda:** la API de Claude no se ha comprobado con una llamada real. Mide la extracción, no las señales del CEO. Son 20 casos; el examen es de 50 (S9) y su umbral lo ponen los socios.

### Q13 · Guion del Control B
**Hecho el 24/12:** [el guion](../processes/referencia-seguros-apertura-siniestros/CONTROL-B.md), con nueve escenas, lo que preguntará un tramitador y lo que falta para darlo por bueno. Ensayado en Chromium con dos sesiones, tramitadora y gerente.
- `python -m varios.seguros.demo --control-b` añade a Atalaya los cuatro mensajes que el guion necesita: uno repetido, uno con órdenes escondidas, uno con un herido y uno que nadie contestó hace 75 días. `tests/db/test_demo_control_b.py` comprueba que enseñan lo que dice el guion.
- **Arreglado al ensayarlo:** cuando la gerente rechazaba la apertura, la pantalla solo dejaba cerrar el siniestro; ahora también se puede «Volver a revisarlo». Las causas y los ramos salían sin tildes.

**Queda, y es de los socios:** si el Control B vale con la IA simulada. La propuesta es medir antes una de verdad (Q12).

### NV4 · Los 20 con la pantalla, y la hoja para decidir
**Hecho el 30/12:** [hoja para decidir el 15/01](../processes/referencia-seguros-apertura-siniestros/CONTROL-B-HOJA.md), con cada parte del criterio, su prueba y quién hace lo que falta. Los 20, uno a uno y solo con la pantalla, a 1440 y a 820, con la IA simulada: acaban como se esperaba. Lo que atascaba, arreglado:
- **Si revisaba quien aprueba, el parte se quedaba sin nadie que lo aprobara.** La regla no cambia; ahora se le avisa antes (`otra_aprueba`).
- «Te esperan» es lo que puede hacer quien mira (`te_toca`); lo que aprueba otra persona sale en «En marcha». Lo pendiente de aprobar va arriba y, en la ficha, justo debajo del mensaje.
- La lista dice la causa y el ramo, y las excepciones salen por su nombre. Lo que sigue una persona ya no pone «Terminado». Un mensaje rechazado ya no pide «Que siga».
- Al pulsar «Entrar» se abre la bandeja si espera algo, e Inicio lleva a ella con un botón. La demostración quita los 20 encargos sueltos de la semilla, que salían repetidos.
- Lo que se manda a la aseguradora simulada va con tildes. **Una aprobación pedida antes de este cambio, con «automovil», «colision» o «danos», hay que volver a pedirla:** en la demostración, empezar de cero.

**Queda:** no se leen PDF ni fotos, que S8 mencionaba. No lo ha usado ninguna persona del oficio.

### Q14 · Cincuenta casos
**Hecho el 27/12:** 30 casos nuevos aparte de los 20, sin revisar por Álvaro, con lo esperado escrito antes de ejecutarlos. [Resultado y tablas](../processes/referencia-seguros-apertura-siniestros/casos/README.md#los-30-nuevos-q14).
- 24 de 30 salieron bien a la primera; ahora, 27. Arreglado: al tercero no se le cuenta el plazo de 7 días, y no se pide un parte amistoso que el cliente ha dicho que no existe.
- **El detector de órdenes escondidas veía muy pocas:** 3 de 30 en mensajes que no conocía; ahora 17 de 30. Se le siguen escapando 13.
- `python -m varios.seguros.medicion --banco 50` mide los 50 y separa lo que falla por las reglas.

**Queda:** tres casos sin regla (S48, S49 y S50, pregunta 33 de docs/21) y que los lea un tramitador. Con el modelo simulado, nada de esto mide si una IA los entendería.

### Q15 · Cifras que un cliente entiende
**Hecho el 27/12:** «Cómo va», en Siniestros cuando no hay ninguno abierto. `src/varios/seguros/metricas.py`, `GET /siniestros/metricas` y pruebas en `tests/db/test_metricas_siniestro.py`. Se calcula al pedirlo con lo que ya estaba guardado: ni tablas ni columnas nuevas.

| Cifra | Cómo se cuenta | Qué no dice |
|---|---|---|
| De que llega a que se revisa | Mediana, menor y mayor, desde que el mensaje entra en el programa hasta la última revisión que vale; aparte, hasta abrir el parte | Es de reloj, con las esperas. No es lo que trabaja nadie ni lo que se ahorra: para eso hay que medir antes cómo se hace hoy |
| Leídos bien a la primera | Casos en los que la persona no cambió ningún dato. Separa el dato **mal** leído del que **no constaba** y del leído a mano | Con la IA simulada, nada de una IA. Una persona que acepta sin mirar también cuenta como bien |
| Coste de la IA por siniestro | Solo si se sabe el de todas las lecturas | Con la simulada pone «No se sabe», no 0 € |
| Los lleva una persona | Casos y motivo, con el nombre del catálogo; también los que traen órdenes escondidas, los devueltos y los parados | Un caso puede tener varios motivos |

Siempre va el recuento al lado del porcentaje, y arriba se dice que los siniestros son inventados y la IA, simulada.

**Queda:** son de todo lo que hay en la base, sin elegir fechas. Un tramitador tiene que decir si son las cifras que miraría.

### Q16 · Copias, restauración y hoja de incidentes
**Hecho el 27/12:** `tools/copia_bd.py`, con lo que trae PostgreSQL y sin librerías nuevas; pruebas en `tests/db/test_copia_bd.py`; [cómo se hace](../processes/runbooks/restauracion.md) y [hoja de incidentes](../processes/referencia-seguros-apertura-siniestros/INCIDENTES.md).
- **Restaurar crea una base nueva** y la compara tabla a tabla, con sus permisos y la separación entre clientes. Si algo no casa, lo dice y no se usa.
- **Lo restaurado queda parado.** Sin eso, un parte aprobado antes de la copia y abierto después se abriría dos veces.
- **Lo aprobado y sin abrir se ve (R4, 27/12):** al repetir la hoja en la pantalla, ese parte no esperaba a nadie y no tenía ni un botón: no se podía cancelar, y al quitar la parada se abría otra vez. Ahora el aviso de la parada dice cuáles se abrirán, salen como «Aprobado, sin abrir» y tienen «Cerrarlo sin abrir».
- **Ensayado con Docker en Linux:** cargados los datos de la demostración, copiados, destruida la base con `down -v` y restaurada en otra vacía. Unos 2 segundos con 1.251 filas.

**Queda:** la copia no va cifrada, no se hace sola y no sale del ordenador: con datos reales hace falta decidir las tres cosas (y cuánto se puede perder y tardar, que son del negocio). No se ha probado en un Mac.

### Revisión independiente de Q9 a Q13
**Hecha el 24/12, antes de subir nada,** por un revisor que no había visto el trabajo y que reprodujo cada fallo. Arreglado, con su prueba en `tests/db/test_revision_q9_q13.py` y `tests/test_medicion.py`:

| Gravedad | Qué pasaba | Ahora |
|---|---|---|
| **Alta** | **Con Q9 se podía abrir el parte dos veces:** si el proceso caía justo tras llamar a la aseguradora, la marca de «usada» se perdía y dejaba volver a revisar. Tampoco se podía decir si se había abierto | Cuenta también el aviso que la puerta deja antes de llamar. Primero, una persona dice si se abrió |
| Media | Si se decía «se abrió» después de rehacer el encargo, el número no llegaba al libro y volvía a preguntar | Se da por abierto en ese momento, con su número |
| Media | Un agente podía cancelar el paso del libro o el de la revisión | Ni un agente ni una persona. Con el parte abierto y sin su número en el libro no se termina |
| Media | Dar la revisión por hecha sin hacerla dejaba el siniestro sin salida | Se puede revisar después |
| Media | En la pantalla, un siniestro bloqueado o reabierto no tenía ningún botón | «Que siga» |
| Media | Si la API del modelo no decía cuántos tokens gastó, el tope de la medición no paraba nada | Esa respuesta cuenta por lo más caro |
| Media | Con un herido, la persona podía escribir un dato de salud en el número de póliza | Tiene que ser de la cartera o quedarse vacío |
| Baja | Una queja vista al revisar otra vez no salía en el libro; el texto de un mensaje rechazado se quedaba; la medición no contaba un parte con un dato mal; una carta sin decidir salía con el encargo cerrado; textos falsos en la pantalla | Arreglado |

**Sin arreglar, y dicho:**
- **Un mensaje que llega otra vez igual a un siniestro ya cerrado no avisa a nadie** (desde Q1): solo queda en la auditoría.
- Cancelar un siniestro apaga el aviso del libro, aunque el corredor ya lo conozca.
- **Con el parte ya abierto no hay forma de rectificar el libro:** solo se cambian la liquidación y la reclamación.
- Un siniestro con una póliza que no es de la cartera avisa del plazo sin fin.
- **Quien devolvió un siniestro una vez ya no lo puede aprobar nunca,** aunque luego lo revise otra persona. Con dos personas se queda parado. Es una regla de control: la deciden los socios (pregunta 24.a).
- Una aprobación dada y sin usar no caduca.

**Cerrado después, la misma noche:** lo que el modelo no conseguía leer solo se podía cancelar. Ahora una persona pulsa «Leerlo yo» (`POST /encargos/{id}/leer-a-mano`): se guarda una lectura en blanco a su nombre, rellena los datos al revisar y el siniestro sigue su camino hasta el libro. Nada se da por supuesto: lo que cambia el camino hay que confirmarlo.

### NX1 · Tope de gasto de IA por petición (30/12)
- **Qué hace:** cada petición tiene un tope en euros que suma todas sus llamadas a la IA, las del CEO y las de la lectura, con sus reintentos. Antes de cada intento se reserva lo más que puede costar; si no cabe, no se llama. Al llegar la respuesta se cuenta lo que costó de verdad.
- **Si no cabe:** no se guarda ninguna lectura, el siniestro pasa a ESCALADO y a una persona a la primera, y queda escrito cuánto llevaba, cuánto podía costar y cuál es el tope. La persona puede pulsar «Leerlo yo».
- **Lo que no se sabe cuenta por lo más caro:** un intento que falla, una respuesta que no dice sus tokens o un programa que se cae. Cada apunte se guarda antes de llamar, en su propia transacción.
- **El tope:** `VARIOS_TOPE_PETICION_EUR`. Sin poner, 0,50 € (propuesta, D-070), y lo dicen el aviso y la pantalla de cifras. Un modelo de verdad **sin precio puesto no se llama**: no se podría vigilar.
- **Subirlo** es cambiar ese ajuste y reiniciar, y vale para todas las peticiones. No hay forma de ampliar una sola.
- Pruebas: `tests/db/test_tope_de_gasto.py`, con siete reglas quitadas una a una para ver que fallan. Con el proveedor simulado y un precio inventado: **no se ha gastado ni medido nada de verdad.**
- **No es un límite mensual ni por cliente.** Muchas peticiones pequeñas pueden sumar mucho. Para eso está hoy el límite de gasto de la consola de Anthropic, que lo pone un socio.

### NX2 · Conocimiento, hasta la pantalla (30/12, S7)
- **Qué hace:** en «Conocimiento», una persona añade un documento de texto, otra lo acepta y desde entonces se puede buscar. Cada resultado es texto literal y dice de qué documento, apartado y líneas sale; «Verlo en el documento» abre el original en ese sitio.
- **El original** se guarda tal cual, con su huella SHA-256. La base no deja cambiarlo, y antes de aceptarlo se comprueba que casa con su huella. Si el archivo no venía en UTF-8 (un `.txt` de Windows), la huella es la del texto ya pasado a UTF-8, no la del archivo.
- **Quién lee:** toda la empresa o solo quien aprueba. Quien no puede leer un documento no lo encuentra, no lo ve en la lista y recibe «No encontrado». Entre clientes separa la base, como en todo lo demás.
- **Cuarentena básica:** nada sale al buscar hasta que lo acepta una persona con rol de aprobación. Dos detectores fijos avisan si el texto parece dar órdenes a una IA o llevar datos personales; con aviso, no puede aceptarlo quien lo subió. **Los detectores se equivocan en los dos sentidos:** la garantía es que alguien lo lea.
- **Retirar y borrar:** retirado deja de salir y se conserva; después se puede borrar, y queda solo la huella y quién lo hizo.
- **De lo común**, a un cliente solo le sale lo de su sector (`knowledge/sectores/`), detrás de lo suyo. Las fichas internas de Esclusa no: salían, y lo vieron las pruebas al juntarlas todas.
- **Buscar** compara palabras, sin IA. Si nada las lleva todas, enseña lo que lleve alguna y lo dice.
- Pruebas: `tests/db/test_conocimiento_originales.py`, siete reglas quitadas una a una, y un recorrido con navegador a 1440 y 820 (`python3 tools/ensayo_api.py conocimiento`). La demostración carga cinco documentos inventados.
- **Queda:** PDF y Word, duplicados parecidos y enlaces rotos; que el proceso del siniestro use esta búsqueda (hoy no la usa nadie más que la persona); una versión nueva de un documento es otro documento, y hay que retirar el viejo a mano. Ninguna persona de fuera lo ha probado.

## 5. Lo que no se hace (para no crecer)
- Ni cola de trabajos ni planificador aparte: las tareas las coge el ejecutor de Q2 de la propia base.
- Ni sandbox (es «si da tiempo» de S6) ni llamadas reales a ninguna aseguradora: la apertura es **simulada**.
- Ni librerías nuevas: todo con el stack de CLAUDE.md.
