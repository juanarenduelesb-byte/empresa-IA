# Base de datos (D-023)

PostgreSQL 16 es la fuente operativa (D-004). Código en `src/varios/db/`, migraciones en `migrations/` (Alembic) y pruebas en `tests/db/`, que se ejecutan contra un PostgreSQL real.

## Qué guarda

| Tabla | Para qué | Proceso |
|---|---|---|
| `cliente` | El tenant. La propia empresa también es un cliente para su trabajo interno (en la semilla se llama «Varios») | P14 |
| `usuario` | Personas y agentes de cada cliente, con sus roles | P14, P30 |
| `solicitud` | El encargo, con su estado (`encargo.json`), su riesgo y hasta cuándo está pospuesto | P01, P02 |
| `decision_ceo` | La decisión del CEO sobre un encargo: ficha con la certeza de cada campo, decisión, riesgo, motivo, reglas y modelo que sacó las señales. Una fila por clasificación; la aplicación no la cambia ni la borra (Q0) | P02 |
| `plan`, `tarea` | Plan del encargo y sus tareas, con reintentos y clave de idempotencia. `ejecucion_id` y `tomada_hasta` dicen qué ejecutor la tiene y hasta cuándo (Q2) | P05, P06, P08, P22 |
| `documento` | Documentos recibidos, identificados por su huella y en cuarentena hasta revisarlos. El mensaje de un siniestro guarda aquí su texto, su canal, los avisos de los detectores (Q1) y una segunda huella, sin espacios ni mayúsculas, para avisar de un posible repetido (Q9); siempre es no confiable, y la aplicación solo puede cambiar su estado y borrar el texto | P07, P20 |
| `poliza` | Cartera del cliente que usa el proceso de referencia (número, ramo, aseguradora, vigencia, recibo y plazo propio de comunicación). Inventada hasta L2 (A5, D-032) | Proceso de referencia |
| `aprobacion` | Aprobaciones humanas, con su hora de caducidad. La base de datos impide aprobar lo que pide uno mismo, y una caducada no tiene aprobador. Las de una capacidad (P4) van ligadas a su tarea (del mismo cliente), a la capacidad y a la huella SHA-256 de los parámetros exactos, con una sola pendiente por tarea y `usada_en` cuando se ejecutó con ella | P10, P21 |
| `evento_auditoria` | Todo cambio y toda acción. Nadie puede modificarlo ni borrarlo, tampoco el propietario | P15, P17 |
| `extraccion` | Los hechos que sacó el modelo de un mensaje, tal como salieron, los campos que no constan y lo que quitó el código. La aplicación no los cambia (Q3) | P08 |
| `propuesta`, `revision` | Lo que dicen las reglas fijas sobre los hechos y lo que decidió el tramitador, con lo extraído junto a lo corregido. La aplicación no las cambia (Q4) | P08, P10 |
| `libro_siniestro` | Libro-registro de siniestros (RD 287/2021, art. 15 c): número correlativo por serie, póliza, fechas y reclamación. La aplicación no borra y solo cambia el número de parte, la liquidación y la reclamación (Q5) | P11 |
| `carta` | El texto exacto de una carta que una persona aprobó o rechazó, una por revisión. No se envía. La aplicación no la cambia ni la borra (Q11) | P10 |
| `ejecucion_modelo` | Cada llamada a un modelo de IA, con versión de las instrucciones, tokens y resultado. El coste queda vacío si no hay precio configurado (Q3). La aplicación no la cambia ni la borra | P16, P29 |
| `gasto_ia` | Lo que gasta en IA cada encargo, para que no pase de su tope (NX1): una `reserva` por lo más que puede costar antes de cada intento y un `ajuste` a lo que costó. Solo crece. `solicitud_id` no es clave ajena, y la migración `0020` dice por qué | P29 |
| `uso_herramienta` | Cada intento de usar una herramienta, esté autorizado o no, con los parámetros redactados. Lo escribe la puerta (`varios.db.puerta`, P3). Lo que va con aprobación guarda también la huella de los parámetros y la salida, para repetir sin ejecutar otra vez (P4) | P21 |
| `permiso_capacidad` | Lista cerrada de capacidades de cada cliente; lo que no está, la puerta lo deniega. La aplicación solo la lee: los permisos los da el administrador (P3, D-056) | P21, P14 |
| `parada` | Botón de parada de un cliente o de una capacidad: mientras está puesta, la puerta lo bloquea todo y no se crean tareas. Solo la ponen y la quitan personas con rol de aprobación; la aplicación no la borra ni cambia su motivo, solo la quita con motivo, así que queda el historial (P4, D-056) | P21, P15 |
| `original` | Los documentos de cada cliente tal como llegaron, con su huella, quién puede leerlos y quién los aceptó. La base no deja cambiar el texto: solo borrarlo entero, al rechazarlo (NX2) | P04, P07, P13 |
| `fuente`, `ficha_conocimiento`, `ficha_fuente` | El cerebro: conocimiento con estado y fuentes, común o de un cliente. Lo que sale de un original apunta a él (`fuente.original_id`) y solo lo encuentra quien puede leerlo | P04, P13 |

## Cómo se separan los clientes

Hay dos defensas independientes:

1. **En la aplicación.** El repositorio (`varios.db.repositorio`) toma el cliente de la identidad autenticada y filtra siempre por él. Si llega un `cliente_id` en los datos de la petición, se ignora.
2. **En PostgreSQL (RLS forzada en todas las tablas).** Cada transacción fija su cliente con `set_config('varios.cliente_id', …, true)` (`varios.db.sesion.sesion_de_cliente`). Una fila de otro cliente no se ve ni se puede escribir, aunque la consulta no filtre. Una conexión sin cliente fijado no ve nada. Las claves foráneas se comprueban sin RLS (`PG-RLS-DOC`), así que cada referencia entre tablas de cliente lleva también una clave (cliente_id, columna): una tarea, aprobación o encargo de un cliente no puede apuntar a lo de otro (migración 0006, D-038, repaso del 29/11). En `ficha_fuente`, donde una ficha de un cliente puede citar una fuente común, lo comprueba un disparador: la ficha es del cliente de la fila y la fuente es común o suya (migración 0007).

La aplicación entra con el usuario `varios_app`, sin privilegios. Las migraciones y el conocimiento común (normas, sectores) los carga el propietario. El conocimiento común lo leen todos los clientes, pero no lo puede escribir ninguno. `varios_app` solo **lee** `cliente` y `usuario` (migración 0005, repaso del 28/11): los papeles que deciden quién aprueba están en `usuario.roles`, así que ni un fallo en la API puede dar a nadie el papel de aprobador, crear personas o borrar un cliente. Las altas y los papeles los da el administrador (mínimo privilegio, `OWASP-BD`); `tests/db/test_aislamiento.py` lo comprueba.

## Cómo se busca en el cerebro

`Repositorio.buscar_conocimiento()` hace una búsqueda de texto en español y respeta los permisos. Las fichas sin al menos una fuente no salen, y las obsoletas tampoco. Cada resultado trae sus fuentes y la cita exacta. Más adelante, si hace falta búsqueda por significado, se añadiría pgvector (está en la lista de herramientas a estudiar del plan).

## Cómo arrancarla

- **Con Docker:** `python3 tools/preparar_env.py` (crea `.env` con las dos contraseñas y el secreto al azar) y `docker compose up --build`. A mano: `cp .env.example .env` y cambiar los **tres** valores; con el secreto de ejemplo no se puede entrar en la oficina, y una contraseña con `@`, `/` o `#` rompe la dirección de la base. Después, http://localhost:8000/health. Copias y restauración: `tools/copia_bd.py` ([cómo](../processes/runbooks/restauracion.md)). La base y la API se publican solo en `127.0.0.1`: Docker publica por defecto en todas las direcciones del ordenador y lo considera «insecure by default» (`DOCKER-PUERTOS`); así nadie de la misma red (una wifi pública) llega a la base ni a la oficina.
- **Sin Docker:** `python3 tools/pg_local.py` arranca un PostgreSQL desechable si está instalado. Luego, con `VARIOS_DATABASE_URL_ADMIN` apuntando a él, `alembic upgrade head`. Para la API, `VARIOS_DATABASE_URL` tiene que ser el usuario `varios_app` (créalo con `CREATE ROLE varios_app LOGIN PASSWORD '…'` antes de migrar, como hace `docker/postgres/01-usuario-app.sh`): con un superusuario o un papel con BYPASSRLS, que se saltan la RLS (`PG-RLS-DOC`), o con el dueño de alguna tabla, que puede quitarla con `ALTER TABLE` (`PG-PRIV-DOC`), o con un usuario miembro de uno de esos papeles (con `SET ROLE` pasa a serlo), la API se niega a conectarse (repasos del 29/11). No le des a `varios_app` ningún `GRANT` de otro papel. Las pruebas de base de datos lo arrancan solas; si no hay PostgreSQL se saltan, pero `tools/comprobar.sh` y CI las dan por falladas (`VARIOS_EXIGIR_POSTGRES=1`), para que nadie suba «en verde» sin las pruebas de aislamiento, aprobaciones y auditoría.
- **Datos de ejemplo** (todos inventados): `python -m varios.db.semilla` carga; `python -m varios.db.semilla --vaciar` quita los de A5. Con Docker: `docker compose exec api python -m varios.db.semilla`.

## Datos de ejemplo (A5)

La semilla carga, además de los dos clientes inventados (Correduría Atalaya y el señuelo de aislamiento) con sus usuarios:

| Qué | De dónde | Cómo se reparte | Atalaya | Señuelo |
|---|---|---|---|---|
| 11 pólizas (tabla `poliza`) | `processes/referencia-seguros-apertura-siniestros/casos/cartera.json` | Por ramo: hogar y comercio a Atalaya; automóvil, RC y accidentes al señuelo | 6 | 5 |
| 20 siniestros (encargos «Siniestro S01…») | `…/casos/casos.json` (el mensaje va en la descripción) | Con el cliente de su póliza; sin póliza, a Atalaya | 16 | 4 |
| 25 encargos del Control A («Control A N01…») | `processes/ceo-control-a/encargos.json` | Alternos en el orden del archivo | 13 | 12 |

Todos entran en RECIBIDO. **Riesgo:** el de los encargos del Control A sale de las reglas fijas del CEO (`varios.ceo.decision.REGLAS`) aplicadas a las señales etiquetadas de cada caso; el de los siniestros es alto si hay daños personales, una persona vulnerable o fallecida, dinero o un juzgado o atestado, y medio en el resto (abrirlo acaba en un envío a la aseguradora con el OK de un socio). Es una propuesta: lo ajusta quien valide los casos.

Los identificadores son fijos, así que cargar dos veces no duplica y `--vaciar` quita solo estas filas: lo que haya creado una persona no se toca. Sus tareas y aprobaciones se van con ellas, también las que haya decidido una persona sobre un ejemplo; la auditoría se queda, porque no se puede borrar. Como la semilla escribe con la conexión de administrador y no pasa por la API, deja ella misma el rastro: un evento `alta` por cada ejemplo que crea y un evento `baja` por cada uno que quita `--vaciar`, con el actor `sistema:semilla` (repaso del 27/11; antes los ejemplos aparecían y desaparecían sin rastro). Las pruebas (`tests/db/test_semilla.py`) comprueban que cada caso de los archivos está una vez y en un solo cliente, que cada siniestro está con su póliza y que, por la API, cada cliente ve solo lo suyo.

**Prueba de humo (27/11/2026, A5).** PostgreSQL desechable, migraciones, semilla y la API; la oficina en Chromium con el token de cada cliente: en «Encargos» la de Atalaya muestra sus 29 ejemplos (16 siniestros y 13 encargos del Control A, además de sus dos solicitudes de siempre) y la del señuelo sus 16 (4 y 12, además de la suya), y ninguna muestra uno del otro. Sin errores en la consola. **Arreglado:** la imagen de Docker solo copiaba `processes/definitions`, así que `docker compose exec api python -m varios.db.semilla` no habría encontrado el registro de fuentes (`tools/org_data`) ni los casos; ahora los copia y la semilla los busca también en la carpeta de trabajo.
- **Pruebas:** `python -m pytest -q`. Usan `VARIOS_TEST_DATABASE_URL` o un PostgreSQL desechable. CI levanta PostgreSQL como servicio.

## Carga del cerebro

`python -m varios.db.carga_conocimiento` (con `VARIOS_DATABASE_URL_ADMIN`) carga:
- el registro de fuentes;
- cada sección de `knowledge/` como ficha, con su documento como fuente interna y las fuentes externas que cita.

Es idempotente. Lo que desaparece del repositorio queda como obsoleto, no se borra.

**Foto del 26/11/2026:** 633 fichas, todas en borrador. Solo 178 (28 %) citan una fuente externa. Ninguna está validada todavía por un socio o un profesional. Es la medida de cuánto le falta al cerebro para ser fiable, y el informe de la mañana la seguirá.

**Foto del 26/11/2026 por la noche (K1):** 757 fichas; 220 (29,1 %) citan una fuente externa. **Cambio de medida:** hasta ahora contaban como externas las fuentes internas del registro (Guía, Atlas, DECISIONS.md); con el cómputo antiguo saldría un 32,8 %. El paquete de seguros: 37 de 39 fichas (94,9 %); las otras dos solo citan fuentes internas y lo dicen. Se mide sin base de datos con `varios.db.carga_conocimiento.medir()`.

## API de la oficina (N3a y N3c, D-028 y D-031)

Rutas en `src/varios/api/oficina.py`; pruebas en `tests/db/test_api_oficina.py` y `tests/db/test_api_n3c.py`, contra PostgreSQL real.

| Ruta | Qué hace | Regla |
|---|---|---|
| `POST /encargos` · `GET /encargos` · `GET /encargos/{id}` | Alta y lectura de encargos. La lista trae también la última aprobación de cada uno (con `caduca_en`) y sus tareas: la oficina se puede rehacer solo con ella | El cliente y el autor salen del token; si el cuerpo trae `cliente_id` o `autor_id`, se ignoran |
| `POST /encargos/{id}/estado` | Cambio de estado según `encargo.json`, con motivo y clave de idempotencia opcional | A PENDIENTE_APROBACION y a ENTREGADO solo se llega por las rutas de aprobación (D-019), y de PENDIENTE_APROBACION solo se sale decidiendo la aprobación, también para devolver a retrabajo o rechazar (Guía v1.4 §4; arreglado el 27/11). De ESCALADO solo sale una persona, que decide cómo seguir: un agente no (`encargo.json`; arreglado el 28/11). Reabrir da una versión nueva y, desde CERRADO, lo hace solo una persona con rol de aprobación (Guía v1.4 §4: «solo con motivo, autorización y nueva versión»; arreglado el 28/11). No pasa a EN_QA mientras una de sus tareas espera el OK (`needs_approval`): en QA las tareas ya no cambian y la pieza se quedaría sin decidir (arreglado el 29/11) |
| `POST /encargos/{id}/tareas` · `GET …/tareas` | Tareas del encargo | Solo en PLANIFICADO, EN_EJECUCION o RETRABAJO; la misma clave devuelve la misma tarea |
| `POST /encargos/{id}/plan` | Plan del proceso de referencia (`apertura-siniestro.json`): una tarea por paso con su dependencia (P1, D-056) | La definición la elige el servidor; repetirlo devuelve el mismo plan y las mismas tareas (claves `plan:…`, reservadas: una tarea suelta no las puede usar); otro cliente recibe 404 |
| `POST /encargos/{id}/aprobaciones` · `GET …/aprobaciones` | Pedir aprobación de la versión actual (EN_QA → PENDIENTE_APROBACION) | Queda quién la pide |
| `POST /aprobaciones/{id}/decision` | Aprobar (→ ENTREGADO) o rechazar: devolver para rehacer (→ RETRABAJO, versión + 1, por defecto) o rechazar del todo con `"si_rechaza": "RECHAZADO"` (→ RECHAZADO) | Solo una persona con rol `aprobador`, que no la ha pedido ni es autora del encargo, y sobre la misma versión |
| `POST /encargos/{id}/posponer` | Apartar hasta una hora (`hasta`, con zona horaria) un encargo que espera a una persona (N3c) | Solo una persona; solo en PENDIENTE_APROBACION, PENDIENTE_INFO, ESCALADO o BLOQUEADO; como mucho 7 días; no decide nada, no para la caducidad y se pierde al cambiar de estado |
| `POST /tareas/{id}/estado` | Cambio de estado de una tarea según `objetos.json` (N3c) | Solo mientras el encargo trabaja (PLANIFICADO, EN_EJECUCION o RETRABAJO). De `needs_approval` (a `succeeded`, `running` o `cancelled`), solo una persona con rol `aprobador` que no la puso a esperar ni es autora del encargo; una tarea que pidió aprobación alguna vez solo llega a `succeeded` aprobándola (409 si se intenta desde `running`). La clave de idempotencia de un cambio de estado vale para ese encargo o esa tarea: repetida en otra tarea del mismo encargo, o tomada de un cambio del encargo o del alta, el cambio se aplica (arreglado el 28/11). Repetida en el mismo encargo o tarea con otro estado de destino responde 422 y no cambia nada; antes devolvía 200 sin moverlo (borrador IETF del Idempotency-Key, §2.7, `IETF-IDEMPOTENCY-KEY`; arreglado el 28/11) |
| `POST /mensajes` · `GET /encargos/{id}/documentos` · `POST /documentos/{id}/estado` | Entrada del mensaje de un siniestro, con su encargo; sus documentos; sacarlo de la cuarentena (Q1) | El mismo texto otra vez responde 200 con el que ya hay. Los avisos los pone el servidor; con avisos, solo una persona lo saca de la cuarentena |
| `GET /encargos/{id}/extracciones` | Hechos extraídos y lo que no consta (Q3) | Solo lectura; otro cliente recibe 404 |
| `GET /encargos/{id}/expediente` · `POST /encargos/{id}/revision` | Propuesta de las reglas y revisión del tramitador: acepta, corrige o devuelve (Q4) | Solo una persona revisa; quien revisa no aprueba la apertura; sin confirmar lo que el mensaje no dice, no se acepta |
| `POST /documentos/{id}/borrar` · `POST /encargos/{id}/apertura-comprobada` | Borrar a mano el texto de un mensaje con datos de salud; decir si se abrió el parte cuando no consta (Q8) | Solo una persona; la segunda, con rol `aprobador` y que no lo haya revisado |
| `GET /libro-siniestros` · `POST /libro-siniestros/{id}` | Libro de siniestros del cliente; liquidación y reclamación, con motivo (Q5) | Solo una persona lo cambia |
| `GET /siniestros` · `GET /siniestros/{id}` · `POST /siniestros/avanzar` | La bandeja del siniestro (Q7): lista, detalle entero y hacer lo que toca sin una persona | `avanzar` responde 404 salvo con `VARIOS_SINIESTROS_SIMULADOS=1` en local; lo pide una persona y lo hace el agente, que no revisa ni aprueba |
| `GET /pendientes` | Lo que no avanza sin una persona: encargos que esperan, aprobaciones de capacidad, pasos humanos que tocan, tareas y planes parados (Q2) | Solo lo del cliente del token |
| `GET /encargos/{id}/decisiones` | Las decisiones del CEO sobre el encargo, en orden (Q0) | Solo lectura; otro cliente recibe 404. De EN_CLASIFICACION un agente solo sale con la decisión guardada |
| `GET /definiciones/tarea` | Transiciones de la tarea, para que la oficina no copie la tabla | — |
| `GET /encargos/{id}/auditoria` | Eventos del encargo, sus tareas y sus aprobaciones | Cada cambio deja uno; la tabla no se puede modificar |

**Caducidad (N3c, D-031).** Cada aprobación se pide con `caduca_en` (72 h por defecto, `VARIOS_APROBACION_CADUCA_H`; lo fijan los socios). Al empezar cada petición de un cliente, en una transacción aparte y con su RLS, se caducan sus aprobaciones vencidas: la decisión pasa a `caducada` sin aprobador y el encargo de PENDIENTE_APROBACION a ESCALADO, con dos eventos firmados por `sistema:caducidad` (`aprobacion_caducada` y `mover`). Vuelve como pregunta y nunca se aprueba sola (P10). Es la expiración pasiva de Redis (`REDIS-EXPIRE`): no hace falta un proceso programado. Decidir una aprobación vencida responde 403. PENDIENTE_APROBACION → ESCALADO es una transición añadida a `encargo.json` (1.1.0) que solo hace la caducidad: como cambio libre responde 409. Desde ESCALADO una persona decide cómo seguir (por ejemplo, volver a PLANIFICADO y pedir el OK otra vez).

**Identidad (provisional hasta el proveedor de S3).** Cabecera `Authorization: Bearer <token>`. El token es un JWT HS256 con `sub` (usuario), `cliente`, `exp`, `iss` y `aud`, firmado con `VARIOS_JWT_SECRETO` (al menos 32 caracteres; si se deja el valor de `.env.example`, la API no emite ni acepta tokens). El usuario tiene que existir y estar activo en ese cliente, y el cliente estar activo (repaso del 29/11); sus roles se leen de la base. Para probar en local: `python -c "from varios.api.identidad import emitir; print(emitir('<usuario>', '<cliente>'))"` con los identificadores de la semilla.

**Entrar en local con tu usuario (S3b).** Mientras el proveedor de identidad está por decidir (D-033, pregunta 12 de docs/21), la API trae un **proveedor simulado** (`varios.api.idp_simulado`, D-035) que hace lo mismo que hará el real: flujo de código de autorización con PKCE S256 (`RFC-7636-PKCE`), dirección de vuelta comparada tal cual (`RFC-9700-OAUTH-BCP`, §2.1) y código de un solo uso que caduca a los 60 s. Está apagado por defecto y solo responde con `VARIOS_IDP_SIMULADO=1`, `VARIOS_ENTORNO` `local` o `pruebas` y peticiones a este ordenador (Host `localhost`, `127.0.0.1` o `::1`); si no, 404. Ábrelo como `http://localhost:8000/oficina/`. No pide contraseña: elige uno de los usuarios de prueba de `VARIOS_IDP_SIMULADO_USUARIOS` y no hay ninguna contraseña en el repositorio; el proveedor real pedirá contraseña y segundo factor.

1. Copia `.env.example` a `.env` (ya trae `VARIOS_IDP_SIMULADO=1` y los dos socios: `varios/juan@varios.invalid` y `varios/alvaro@varios.invalid`) y cambia las contraseñas y `VARIOS_JWT_SECRETO`.
2. Arranca la base y la API (`docker compose up --build`, o sin Docker con `tools/pg_local.py`, `alembic upgrade head` y `uvicorn varios.api.app:app`) y carga la semilla (`python -m varios.db.semilla`): crea el espacio interno «Varios» con los dos socios con rol `aprobador`.
3. Abre http://localhost:8000/oficina/ y pulsa **Entrar**. Elige tu usuario: vuelves a la oficina, que canjea el código con su verificador y enseña tu nombre en la barra (lo lee de `GET /yo`, que saca nombre, cliente y roles de la base, no del token). **Salir** borra el token de la pestaña.
4. Para probar las aprobaciones entre los dos, abre otra ventana privada y entra con el otro socio: lo que pide uno lo decide el otro; lo suyo, nunca (403).

Si cambias el puerto o la dirección, pon la nueva en `VARIOS_IDP_SIMULADO_REDIRECCIONES` (tiene que coincidir carácter por carácter, también la barra final). Pruebas: `tests/db/test_entrada_socios.py`.

| Ruta | Qué hace |
|---|---|
| `GET /yo` | Quién ha entrado: `usuario_id`, `nombre`, `cliente_id`, `cliente`, `roles` y `es_persona`, de la base |
| `GET /idp-simulado/authorize` · `POST /idp-simulado/authorize` · `POST /idp-simulado/token` | Proveedor simulado (solo local): página para elegir usuario, código de un solo uso y canje con PKCE. Errores del canje como JSON con `error` (`invalid_grant`) |

**Errores.** 401 sin token válido · 404 si no existe o es de otro cliente (no se revela cuál) · 403 si la aprobación no cumple la regla · 409 si la transición no está permitida · 422 si los datos no son válidos o si una clave de idempotencia ya usada llega con otro estado de destino. Cada petición es una transacción: si algo falla, no se guarda nada, tampoco el evento.

## La oficina sobre la API (N3b)

La oficina (`oficina/`) es la misma en los dos casos; `oficina/api.js` decide dónde guarda.

| Cómo se abre | Dónde guarda los encargos |
|---|---|
| Como artefacto de Claude o como archivos sueltos | Como hasta ahora: el almacén del artefacto o el del navegador. `api.js` no hace nada |
| Desde la API: `docker compose up` y http://localhost:8000/oficina/ | Además de su almacén, cada encargo se escribe en PostgreSQL por la API |

**Cómo se conecta.** La API sirve la oficina en `/oficina/` (misma dirección, sin CORS). Con el proveedor simulado encendido, el botón dice «Entrar» (ver «Entrar en local con tu usuario»). Si no, y `/health` responde, aparece el botón «Conectar API»: se pega un token (o se abre `/oficina/#token=…`) y el botón pasa a «API · PostgreSQL». El token se guarda en `sessionStorage` y se borra al cerrar la pestaña. Para sacar uno con los datos de ejemplo: `docker compose exec api python -c "from varios.db.semilla import _id; from varios.api.identidad import emitir; print(emitir(_id('usuario','atalaya','tramitador@atalaya.invalid'), _id('cliente','atalaya')))"`.

**Lo que se sirve sin token (hecho, repaso del 28/11).** Todo `oficina/` se sirve sin autenticar en `/oficina/`, también `brain.json` (unos 2,5 MB con el texto de los documentos del repositorio: plan, decisiones, borradores legales), `registro/` y los casos inventados; y FastAPI publica `/docs` y `/openapi.json`. En el portátil (`localhost`) y con datos inventados no importa. Antes de abrir la API fuera del ordenador (un servidor, L2) hay que decidir si la oficina va detrás del inicio de sesión (D-033) o se sirve aparte sin el cerebro (propuesta, sin decidir).

**La API ya no lleva la contraseña del administrador ni corre como root (24/12/2026, probado con Docker).** Hasta entonces, uvicorn tenía en su entorno la cuenta `postgres`, que se salta la RLS: un fallo que dejara leer las variables habría dado acceso a todos los clientes (`OWASP-BD`). Ahora el `Dockerfile` crea un usuario sin privilegios (`DOCKER-IMAGEN`), hace las migraciones y arranca uvicorn sin `VARIOS_DATABASE_URL_ADMIN`. **Lo que queda:** la variable sigue en la configuración del contenedor, porque la usan las migraciones y la semilla (`docker compose exec`): quien pueda ejecutar órdenes en él la ve. Para un cliente, las migraciones van en un servicio aparte.

**Qué se escribe.** Alta del encargo; cada cambio de estado de la oficina se traduce al estado de la API y se recorre el camino más corto de `encargo.json` (la API publica las transiciones en `GET /definiciones/encargo`, así que la oficina no copia la tabla); al pedir el OK se pide la aprobación, y la decisión solo se envía si la tomó un socio en la oficina («Aprobado por un socio», «Rechazado por un socio» o «Descartado por un socio»). Descartar algo que espera el OK es una decisión «rechazada» que lo lleva directo a RECHAZADO; rechazar sin descartar lo devuelve a RETRABAJO y desde ahí sigue el camino libre (antes del 27/11 también el descarte pasaba por RETRABAJO, EN_EJECUCION y ESCALADO, que dejaba en la auditoría tres pasos que nadie dio). Si la API la rechaza (por ejemplo, porque quien aprueba es quien pidió el encargo), la oficina avisa y en la API sigue pendiente: no se fuerza nada.

**Qué se lee.** Al conectar, la oficina actualiza el estado de los encargos que ya conoce y muestra los que se crearon fuera (otra persona u otro equipo) como «Llega de la API», en solo lectura.

**Posponer, caducar y tareas (N3c, 27/11/2026).** Con la API conectada:
- *Posponer* en la oficina llama a `POST /encargos/{id}/posponer`; al leer, la oficina toma `pospuesto_hasta` de la API, así que una recarga u otra oficina lo ven igual.
- *Caducar* lo decide la API. La oficina toma de ella la hora de caducidad, no caduca por su cuenta lo que está en la API y vuelve a leer la lista cada minuto: una aprobación caducada pasa a pregunta en Inicio. Si el encargo ya espera a una persona en la API (ESCALADO), la oficina no lo mueve para que coincida el nombre del estado. Lo que no está en la API sigue la regla de N4 en el navegador.
- *Piezas.* Cada pieza de un encargo en equipo se sube como tarea del encargo (clave de idempotencia: el id de la pieza), en la misma cola que su encargo para que lleguen en orden: «en marcha» → `running`, «hecha» → `succeeded`.
- *Desde otra oficina.* Lo que llega de la API se muestra con sus piezas, su aplazamiento y su caducidad, y si espera el OK se puede aprobar, devolver (lo rehace quien lo pidió, no un agente de esta oficina) o descartar. Si lo pidió quien está conectado, la oficina lo avisa y la API no lo acepta: vuelve a «espera tu OK».

- *Decidido en otra oficina.* Si otra oficina aprueba, devuelve o descarta un encargo de esta, al leer la API esta se pone al día (hecha, pregunta con el motivo o rechazada) y no lo reabre ni vuelve a pedir el OK. Arreglado en el repaso del 27/11: antes lo reabría y dejaba en la auditoría cuatro pasos que nadie dio (prueba de humo en Chromium, antes y después).

- *Cambiado en otra oficina (N3d, 28/11/2026).* `GET /encargos` trae, en cada encargo y en cada tarea, `ultimo_cambio`: quién (`actor` y `nombre`, nunca el correo), `de`, `a`, `motivo` y `momento`, sacado de la auditoría. Si otra persona u otra oficina mueve un encargo de esta oficina (por ejemplo, lo bloquea), al leer la API esta lo enseña como pregunta en Inicio con quién, de qué a qué y por qué, y un aviso; si lo cancelan o lo rechazan, pasa a rechazado. Se queda en la pregunta y **no mueve la API** hasta que el socio responda (si algo de la oficina lo saca de ella sin respuesta, vuelve a la pregunta en la siguiente lectura); responder es la decisión de una persona de seguir, y entonces sí se mueve con su motivo. No se pierde lo que había: la pregunta anterior se conserva debajo y el texto, el resultado y las notas no se tocan. Lo mismo con las piezas: si otra oficina bloquea, para o cancela una, la pieza cambia y el encargo pasa a pregunta. Nada de esto aprueba ni decide nada. La clave de idempotencia de cada paso de una pieza lleva su número de paso (`oficina:<pieza>:<estado>:<n>`), para que reanudar una pieza bloqueada no reutilice la clave de la primera vez. Si esta oficina guarda un encargo mientras la lectura va y vuelve, esa lectura no cuenta para él (es una foto de antes de su propio cambio) y lo pone al día la siguiente (repaso del 29/11). Pruebas: `tests/db/test_api_n3d.py` (API) y la prueba de humo con dos oficinas del Registro de docs/21 (28/11).

**Con el motor que retoma encargos (R9, 29/12/2026).**
- *Borrar* un encargo propio lo cancela en la API («Borrado en la oficina por quien lo pidió») y ya no vuelve como «Llega de la API». Lo que llegó de fuera solo se quita de esta oficina, sin moverlo, y vuelve si alguien lo cambia. Lo que espera un OK no se puede cancelar sin decidirlo: en la API caduca solo.
- *Reintentar, maquetar o seguir desde Calidad* no son pasos nuevos: antes cada reintento dejaba en la auditoría un ESCALADO que nadie había pedido. Tres intentos sin terminar sí es ESCALADO.
- *Lo que no se pudo guardar* (corte, error del servidor o entrada caducada) se apunta en el navegador y se guarda en la siguiente lectura. La entrada dura una hora: al caducar se dice y vuelve «Entrar».
- *Entregado y sin decidir:* si la aprobación caduca en la API, el encargo sigue entregado en la oficina y no se vuelve a pedir el OK solo.
- *Contestar* uno que llegó de fuera hace que esta oficina lo coja y lo haga.
- *Los siniestros* solo salen en su bandeja; Inicio dice cuántos esperan.
- Pruebas: `tests/test_oficina_api.py` y, con navegador, PostgreSQL y la API, `python3 tools/ensayo_api.py`.

**Lo que aún no hace.** Si la página se cierra justo después de dar de alta un encargo y antes de recibir la respuesta, puede quedar dado de alta dos veces (el alta no lleva clave de idempotencia). Reglas, memoria, proyectos y entregables siguen solo en el almacén de la oficina. Si la API no acepta una decisión sobre un encargo de esta misma oficina, la oficina lo avisa, pero el encargo queda como decidido en ella y pendiente en la API (en los que llegan de la API sí vuelve a «espera tu OK»).

**Prueba de humo (26/11/2026, Chromium sin interfaz).** Con PostgreSQL desechable, migraciones, semilla y la API: un encargo creado en la oficina queda en la tabla `solicitud` en PENDIENTE_APROBACION con 7 eventos de auditoría (alta, cinco cambios de estado y la petición de aprobación); en modo demostración la oficina lo da por hecho sin un socio y la API no lo acepta como aprobado. Los dos encargos de la semilla aparecen en Inicio como preguntas. La misma oficina servida como archivos sin API guarda como siempre y no muestra el botón. Sin errores en la consola en ninguno de los dos casos. `docker compose up` sigue sin poder probarse aquí (ver «Pendiente de tu aprobación» en docs/21).

**Segunda prueba de humo (27/11/2026).** Mismo montaje. Un encargo inventado que espera el OK se pospone (la oficina lo crea en la API y pide la aprobación: PENDIENTE_APROBACION) y después se descarta: la oficina envía la decisión «rechazada» en vez de un cambio libre, la API la rechaza con 403 porque quien decide es quien la pidió, la oficina lo avisa y en la API sigue pendiente. Antes del arreglo, el mismo usuario lo sacaba a RECHAZADO sin decidir y la aprobación quedaba pendiente para siempre.

**Tercera prueba de humo (27/11/2026, N3c).** PostgreSQL desechable, migraciones, semilla y la API; dos oficinas en Chromium (tramitadora y gerente, dos tokens del mismo cliente inventado). (1) La tramitadora crea tres encargos: uno espera el OK (la hora de caducidad de la oficina es la de la API), otro en equipo con una pieza que acaba como tarea `succeeded`, y lo pospone hasta mañana: en la API queda `pospuesto_hasta` y sigue PENDIENTE_APROBACION. (2) Se borra el almacén del navegador y se recarga: el encargo vuelve de PostgreSQL pospuesto, con su caducidad y con su pieza hecha. (3) La tramitadora intenta aprobar lo que pidió ella: la API responde 403 y la oficina lo devuelve a «espera tu OK». (4) El gerente lo ve pospuesto en su oficina y lo aprueba: ENTREGADO. (5) Se adelanta el plazo de dos aprobaciones (una importada y otra de la propia oficina): tras leer la API, las dos son preguntas en Inicio y en la API quedan en ESCALADO con los dos eventos de `sistema:caducidad`, sin pasos de más. Único error en la consola: el 403 esperado del paso 3.

## Lo que falta (plan)

- Proveedor de identidad real (S3, antes de L2); hoy los tokens se firman con un secreto compartido (D-028).
- Pasar el motor en memoria (`varios.procesos`) a estas tablas (S5).
- Comprobar `docker compose up` en el Mac de un socio. **Probado el 24/12/2026** en el entorno de Claude (Linux, Docker 29.10): se construye, migra, carga la semilla y la demostración, y se entra en la oficina. Para bajar los paquetes hubo que añadir el certificado de la red de ese entorno; en un ordenador normal no hace falta.
