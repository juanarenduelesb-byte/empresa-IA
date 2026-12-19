# Proceso de referencia: estado y plan hasta el Control B

Estado a 19/12/2026 (P0, tanda referencia) del proceso de referencia de D-011: **apertura de siniestros en una correduría inventada («Atalaya»)**, con dos clientes de prueba (Atalaya y el señuelo) y solo datos inventados. Compara lo que hay en el código con las semanas S5 a S8 de [docs/10](10-plan-12-semanas.md) y detalla las tareas P1 a P5 de la noche del 19 al 20/12 ([docs/21](21-trabajo-nocturno.md)).

**Control B (vie 15/01/2027):** «20 siniestros inventados recorren lectura, extracción, reglas, revisión humana, apertura simulada y registro». Hoy **ninguno** lo recorre: las piezas existen sueltas y no hay nada que las encadene.

## 1. Lo que está hecho (con archivo y prueba)

| Pieza | Semana | Archivo | Prueba | Notas |
|---|---|---|---|---|
| Entorno, CI y comprobación local | S1 | `tools/comprobar.sh`, `.github/workflows/` | todo `pytest` con `VARIOS_EXIGIR_POSTGRES=1` | Sin PostgreSQL la comprobación falla, no se salta |
| Modelo de datos con Alembic y RLS forzada | S2–S3 | `src/varios/db/modelos.py`, `migrations/` | `tests/db/test_migraciones.py`, `tests/db/test_aislamiento.py` | Tablas `plan`, `ejecucion_modelo` y `uso_herramienta` **creadas pero sin ningún código que las use** |
| Cliente desde la identidad y acceso cruzado | S3 | `src/varios/api/identidad.py`, `src/varios/api/idp_simulado.py`, `src/varios/db/repositorio.py` | `test_aislamiento.py` (13), `test_api_oficina.py::test_acceso_cruzado_entre_clientes`, `test_identidad_proveedor.py` | Defensa doble: filtro en el repositorio y RLS |
| Auditoría inmutable | S2 | `evento_auditoria`, `Repositorio.registrar` | `test_aislamiento.py::test_auditoria_inmutable` | |
| Máquina de estados del encargo y de la tarea desde JSON | S5 (parte) | `processes/definitions/encargo.json`, `objetos.json`, `src/varios/procesos/estados.py` | `tests/test_estados.py`, `test_migraciones.py` (estados de tarea = `objetos.json`) | El JSON es la fuente; el `CHECK` de la tabla repite la lista y una prueba los iguala |
| Motor de referencia en memoria (reglas del encargo) | S5 (parte) | `src/varios/procesos/motor.py` | `tests/test_motor.py` (15) | Es la especificación; **el camino de la base de datos repite sus reglas a mano** en `repositorio.py` |
| Encargos, tareas y aprobaciones en PostgreSQL con API | S5 (parte) | `repositorio.py`, `src/varios/api/oficina.py` | `test_api_oficina.py` (15), `test_api_n3c.py` (16) | Bloqueo `FOR UPDATE`, caducidad sin aprobación tácita, posponer |
| Idempotencia guardada | S5 (parte) | clave en `evento_auditoria` y `UNIQUE (cliente_id, clave_idempotencia)` en `tarea` | `test_api_oficina.py::test_idempotencia`, `test_api_n3c.py::test_la_clave_de_idempotencia_es_de_cada_tarea` | Una tarea sin clave se puede crear dos veces |
| Reintentos con clasificación | S5 (parte) | `src/varios/procesos/reintentos.py` | `tests/test_reintentos.py` (8) | **En memoria**: `RegistroIdempotencia` no se guarda y `tarea.intentos` no lo escribe nadie |
| Definición del ciclo del encargo (P01→P11) | S5 (parte) | `processes/definitions/ciclo-encargo.json`, `src/varios/procesos/definiciones.py` | `tests/test_definiciones.py` | Se valida, pero **nada crea tareas a partir de ella** (no hay «plan → tareas») |
| CEO limitado y banco del Control A | S4 | `src/varios/ceo/decision.py`, `processes/ceo-control-a/` | `tests/test_ceo_control_a.py` | 25 de 25 **con el modelo simulado**; con Claude no se ha probado (no hay clave). El Control A pedía la decisión «guardada» ([docs/10](10-plan-12-semanas.md)) y **no se guarda en la base de datos**: el Control A está a medias |
| Adaptador de modelos | S4 | `src/varios/modelos/adaptador.py` | `tests/test_adaptador_modelos.py` | No escribe en `ejecucion_modelo` |
| Reglas fijas de la apertura y 20 casos | S8 (parte) | `src/varios/seguros/apertura.py`, `knowledge/sectores/seguros/dominio.json`, `processes/referencia-seguros-apertura-siniestros/casos/` | `tests/test_casos_siniestros.py`, `tests/test_dominio_seguros.py` | Las reglas parten de `Hechos` ya extraídos; la extracción con IA no existe |
| Conocimiento con permisos y citas | S7 (parte) | `ficha_conocimiento`, `Repositorio.buscar_conocimiento`, `src/varios/db/carga_conocimiento.py` | `tests/db/test_conocimiento.py`, `test_carga_conocimiento.py` | Tabla `documento` con huella y cuarentena, sin código de ingesta |

## 2. Lo que falta para el Control B

Por orden de dependencia. Lo marcado **(esta noche)** son P1 a P4.

0. **Cerrar el Control A.** Guardar la decisión del CEO (ficha, clasificación, decisión y motivo) en la base de datos, ligada al encargo y con auditoría. Pequeño; encaja en S8, cuando el encargo del siniestro entre por el CEO.
1. **Motor persistente (S5).** Una sola fuente de las reglas para memoria y base de datos; crear las tareas a partir de una definición con clave determinista; prueba de reinicio. **(P1)**
2. **Reintentos guardados (S5).** Intentos, último error y próxima ejecución en la tarea; límite que acaba en una persona. **(P2)**
3. **Puerta de herramientas (S6).** Catálogo de capacidades, lista cerrada por cliente y por tarea, todo uso en `uso_herramienta`. **(P3)**
4. **Aprobación que pausa y reanuda, y parada (S6).** Ligada a la tarea y a los parámetros exactos; parada por cliente. **(P4)**
5. **Ingesta del documento (S7, mínima para B).** Guardar el mensaje del siniestro como `documento` con huella, en cuarentena, y tratarlo como dato no confiable (Guía v1.4 §5.1). Sin esto no hay «lectura».
6. **Definición del proceso de referencia (S8).** Hoy solo existe el ciclo genérico P01→P11. Falta `processes/definitions/apertura-siniestro.json` con los pasos del Control B: leer, extraer, aplicar reglas, desviar lo que tenga daños personales (D-024: no se guardan datos de salud), revisión humana, apertura simulada por la puerta y registro. P1 la crea con los pasos y sus tipos; S8 le pone el trabajo de verdad.
7. **Extracción con IA y esquema (S8).** El adaptador llama al modelo (simulado en CI) y devuelve `Hechos` validados con Pydantic; cada llamada en `ejecucion_modelo`. Medir contra el campo `hechos` de los 20 casos.
8. **Apertura simulada y registro (S8).** Una capacidad `aseguradora.abrir_parte` **simulada** (devuelve un número inventado, nunca sale a la red) que solo se ejecuta tras la aprobación, y el registro del siniestro (libro-registro, RD 287/2021 art. 14) en la base.
9. **El recorrido de los 20 casos (Control B).** Una prueba que lleva los 20 casos por todo el proceso con el modelo simulado y compara con el resultado esperado de cada uno, para Atalaya, y comprueba que el señuelo no ve nada.

Riesgo de calendario (hipótesis, sin medir): S7 y S8 caen en una semana con un festivo (6/1) y dependen de S5 y S6. Si P1 a P4 salen esta noche, quedan cuatro semanas para los puntos 5 a 9; si no, lo primero que se recorta es la búsqueda de conocimiento de S7 (no la pide el Control B), nunca las pruebas.

## 3. Las tareas de esta noche (P1 a P5)

Ajustadas al código que hay; mismo orden y mismo tamaño que en docs/21. La arquitectura común está en **D-056 (propuesta)**.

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

### Repaso del 19/12 (revisión independiente de P1 a P3, antes de P4)
Arreglado: un fallo tras desbloquear pasaba del máximo de intentos y se perdía; un fallo escalaba un encargo pendiente de aprobación; `reintentar_solo` del paso no se aplicaba; la puerta dejaba usar capacidades con el encargo en QA o con pasos anteriores sin hacer. **Queda para P5:** (1) siguen distintas en el motor en memoria y en la base de datos la entrega directa desde EN_QA, quién no puede aprobar (en la base también quien la pidió), la salida de PENDIENTE_APROBACION, la caducidad y la idempotencia: o se suben a `reglas.py` o se dice que la especificación es la base de datos; (2) se puede pasar a EN_QA con tareas en marcha; (3) un uso «pendiente» queda con `autorizado = true`; (4) la puerta y `crear_plan` leen la definición vigente, no la versión guardada en el plan; (5) `depende_de` no queda en la auditoría; (6) `registrar_fallo` sin clave de idempotencia; (7) una llamada a la puerta con un identificador que no es UUID falla sin dejar el intento escrito.

### P5 · Repaso de seguridad de P1 a P4
Aislamiento entre clientes en cada tabla y operación nueva (también `test_ninguna_tabla_de_cliente_deja_ver_filas_de_otro`), quién aprueba qué, que todo deje auditoría, y que cada prueba falle si se quita lo que prueba. Arreglar lo que salga y actualizar este documento con lo que queda para S7 y S8.

## 4. Lo que no se hace (para no crecer)
- Ni cola de trabajos ni planificador: `proxima_ejecucion` se guarda y una prueba la lee; quién la ejecuta lo decide S8.
- Ni sandbox (es «si da tiempo» de S6) ni llamadas reales a ninguna aseguradora: la apertura es **simulada**.
- Ni librerías nuevas: todo con el stack de CLAUDE.md.
