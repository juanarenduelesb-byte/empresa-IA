# Partes duplicados en el portal simulado: arreglo y qué hacer con los duplicados

**Puesto:** Backend (`back`) · **Para:** Juan · **Estado:** borrador para revisar. No he tocado código ni datos.

## Resumen

1. **Por qué se duplican.** Un tiempo agotado no significa que el parte haya fallado. Significa que no sabemos si se creó. Hoy el sistema lo trata como un fallo y deja volver a crear. El portal no admite clave de idempotencia, así que esa protección tiene que estar en nuestra base.
2. **El arreglo.** Antes de crear un parte, consultamos siempre el portal por la referencia del expediente. La base guarda una sola operación «registrar parte» por expediente, y solo una petición a la vez puede usarla. Un tiempo agotado deja la operación en estado `incierto`, no en `fallido`. Desde `incierto` solo se puede consultar, nunca crear a ciegas. No hace falta ningún paquete ni servicio nuevo.
3. **Los duplicados que ya hay.** No borro nada. Propongo un inventario en modo simulación sobre todos los expedientes de la demo, no solo los dos que conocemos. Después decides tú una de dos opciones: recargar la semilla inventada (lo que recomiendo, porque es una demo) o anular los duplicados en el portal simulado dejando rastro en la auditoría.

**Aviso:** solo tenía tu mensaje. No he visto el repositorio, así que no he podido ejecutar nada. Los nombres de tablas, rutas y funciones de abajo son una propuesta y hay que ajustarlos a `src/varios/` y a `docs/24-base-de-datos.md`. Ninguna prueba se ha ejecutado todavía. Tampoco he abierto la propuesta de cambio: se abrirá cuando el código y las pruebas existan y pasen (D-012).

---

## 1. Hechos, hipótesis y propuesta

| Tipo | Contenido |
|---|---|
| **Hecho** (registro inventado de la demo) | Hubo 3 llamadas con tiempo agotado a los 30 s. En 2 de ellas el portal sí había creado el parte, y el segundo clic creó otro: PS-1043/PS-1044 y PS-1051/PS-1052. |
| **Hecho** | El portal simulado no admite clave de idempotencia, pero permite consultar los partes por referencia de expediente. |
| **Hecho** | Hoy el botón llama al portal directamente desde la petición web. No hay cola ni registro de intentos. |
| **Hipótesis** | La tercera llamada con tiempo agotado no creó el parte, o lo creó y nadie volvió a pulsar. Hay que comprobarlo; no lo doy por resuelto. |
| **Hipótesis** | Puede haber más duplicados sin tiempo agotado en el registro, por ejemplo por un doble clic rápido. Hoy nada lo impide. |
| **Hipótesis** | Enviamos la referencia de expediente en la llamada de creación. Si no la enviamos, la consulta no encuentra nada y todo el arreglo falla. Es lo primero que hay que verificar. |
| **[POR CONFIRMAR]** | ¿Un parte creado aparece al instante en la consulta del portal, o tarda? Pregunta a Integraciones (`int`). |
| **[POR CONFIRMAR]** | ¿Puede un expediente tener legítimamente más de un parte? Pregunta al Arquitecto de procesos (`proj`). Mientras tanto, el diseño supone uno por expediente. |

## 2. Por qué pasa (la causa, no el síntoma)

```
Tramitador ──clic──▶ API ──POST──▶ Portal
                         ◀── (30 s sin respuesta) ── el portal SÍ crea PS-1043
           ◀── error ──
Tramitador ──clic──▶ API ──POST──▶ Portal crea PS-1044   ← duplicado
```

Fallan tres cosas a la vez:
- **Un resultado incierto se trata como un fallo.** Cuando se agota el tiempo, el parte puede existir o no. Hoy se reintenta como si seguro no existiera.
- **Nada recuerda el primer intento.** No hay una fila en la base que diga «ya se pidió un parte para este expediente».
- **Nada impide dos envíos simultáneos.** Dos clics o dos pestañas lanzan dos llamadas.

Desactivar el botón en la pantalla ayuda, pero es una sola barrera y además está en la presentación. La de verdad tiene que estar en la base.

## 3. El arreglo

### 3.1 Modelo de datos: tabla nueva `operacion_externa`

Es una tabla de negocio: lleva cliente, RLS forzada, doble clave y auditoría, igual que el resto. La hago genérica, con un campo `tipo`, porque las otras llamadas externas necesitarán lo mismo (P22). De momento solo admite `registrar_parte`.

| Columna | Tipo | Nota |
|---|---|---|
| `cliente_id` | uuid, no nulo | Parte de la clave. RLS forzada con el cliente fijado en cada transacción, con el mismo mecanismo que el resto de tablas. |
| `id` | uuid | La clave primaria es (`cliente_id`, `id`). |
| `tipo` | texto, CHECK en (`registrar_parte`) | Se amplía con una migración cuando haga falta. |
| `expediente_id` | uuid, no nulo | FK (`cliente_id`, `expediente_id`) → `expediente` (`cliente_id`, `id`). No puede apuntar a otro cliente (D-038). |
| `clave` | texto, no nulo | `registrar_parte:{expediente_id}`. Se fija en el servidor, no la manda quien llama. **UNIQUE (`cliente_id`, `clave`)**. |
| `estado` | texto, CHECK en (`pendiente`, `enviando`, `incierto`, `confirmado`, `excepcion`) | Ver 3.2. |
| `intentos` | entero ≥ 0 | |
| `bloqueado_hasta` | timestamptz, nulo | Reserva temporal. Mientras dura, nadie más envía. |
| `referencia_externa` | texto, nulo | El número del parte (PS-…), solo cuando está `confirmado`. |
| `ultimo_error_codigo` | texto, nulo | Solo un código, como `TIEMPO_AGOTADO` o `VALIDACION_PORTAL`. Nunca el texto del parte ni la respuesta entera. |
| `aprobado_por` | uuid | El tramitador que pulsó. Es la aprobación humana de la acción externa. |
| `creado_en`, `creado_por`, `actualizado_en` | | Auditoría de la fila. Además, cada intento deja un evento en `evento_auditoria`. |

- **Datos personales:** no guardamos ninguno. Solo la referencia, el número de parte y códigos.
- **Retención:** la del expediente, [POR CONFIRMAR] con Legal (`leg`).
- **Índices:** el UNIQUE (`cliente_id`, `clave`) ya sirve para la búsqueda que hace la ruta. No añado más hasta que una consulta los pida.
- **Migración:** un solo paso, porque es una tabla nueva y no toca datos existentes. La bajada borra la tabla y su política. No hay cuadre, porque no copia datos.

### 3.2 Estados de la operación

```
pendiente ──reserva──▶ enviando ──respuesta OK──────────────▶ confirmado
                          │──tiempo agotado / 5xx / corte──▶ incierto ──(siguiente intento: CONSULTA primero)──▶ enviando
                          │──error de validación (4xx)─────▶ excepcion
                          └──la consulta encuentra 2 o más──▶ excepcion (DUPLICADO_EN_PORTAL)
```

- Solo hay dos salidas sin vuelta: `confirmado` y `excepcion`. La excepción la resuelve una persona.
- **Regla central:** antes de cada envío, también el primero, se consulta el portal por la referencia del expediente.
  - Si devuelve 1 parte, la operación pasa a `confirmado` sin crear nada.
  - Si devuelve 2 o más, pasa a `excepcion`.
  - Solo si devuelve 0 se crea.

  Consultar también la primera vez cubre los expedientes antiguos que ya tienen parte y no tienen fila en esta tabla. Así no hace falta rellenar nada a mano, y además saca a la luz los duplicados que ya existen.
- Todo error sin una respuesta clara (tiempo agotado, 5xx, conexión cortada) va a `incierto`. Solo un rechazo explícito del portal va a `excepcion`. Los reintentos usan `src/varios/procesos/reintentos.py` solo para lo transitorio y con tope. **Un tiempo agotado no se reintenta creando: se reintenta consultando.**
- **Estados del expediente:** no invento ninguno. El expediente solo avanza al estado que diga la definición, por ejemplo «parte registrado», cuando la operación llega a `confirmado`. Mientras está `incierto`, el expediente sigue donde estaba y la duda vive solo en la operación. Si el proceso quiere un estado visible del tipo «pendiente de confirmar con la aseguradora», lo decide el Arquitecto de procesos (`proj`, ver escalado).

### 3.3 Cómo se evita el envío doble (concurrencia)

La llamada al portal nunca se hace con una transacción abierta.

```python
# Esbozo. Los nombres hay que ajustarlos a src/varios/. Nada de SQL concatenado.

RESERVA = timedelta(seconds=45)  # tiempo de espera del portal (30 s) + margen; [POR CONFIRMAR] con int

def registrar_parte(ctx: Identidad, expediente_id: UUID) -> ResultadoParte:
    # Transacción 1: reservar. El cliente sale de ctx (la identidad), nunca de la petición.
    with transaccion(ctx.cliente_id) as tx:
        expediente = tx.expedientes.obtener(expediente_id)        # con RLS: el de otro cliente no aparece
        if expediente is None:
            raise ErrorApi(404, "EXPEDIENTE_NO_ENCONTRADO")
        tx.ejecutar(
            "INSERT INTO operacion_externa (cliente_id, id, tipo, expediente_id, clave, estado, intentos, aprobado_por, creado_por) "
            "VALUES (:cliente, :id, 'registrar_parte', :exp, :clave, 'pendiente', 0, :usuario, :usuario) "
            "ON CONFLICT (cliente_id, clave) DO NOTHING",
            {...},
        )
        op = tx.uno("SELECT ... FROM operacion_externa WHERE cliente_id = :cliente AND clave = :clave FOR UPDATE", {...})
        if op.estado == "confirmado":
            return ResultadoParte.ya_registrado(op.referencia_externa)            # 200, sin llamar al portal
        if op.estado == "excepcion":
            raise ErrorApi(409, "PARTE_EN_EXCEPCION")
        if op.estado == "enviando" and op.bloqueado_hasta > ahora():
            raise ErrorApi(409, "PARTE_EN_CURSO")
        tx.ejecutar("UPDATE operacion_externa SET estado='enviando', intentos=intentos+1, "
                    "bloqueado_hasta=now() + :reserva WHERE cliente_id=:cliente AND id=:id", {...})
        tx.auditar("parte.envio_reservado", op.id, correlacion=ctx.correlacion)

    # Fuera de la transacción: primero consultar, siempre.
    partes = portal.consultar_por_referencia(expediente.referencia)
    if len(partes) == 1:
        return cerrar(op, "confirmado", partes[0].numero)
    if len(partes) > 1:
        return cerrar(op, "excepcion", codigo="DUPLICADO_EN_PORTAL")      # visible para una persona
    try:
        numero = portal.registrar(datos_parte(expediente), referencia=expediente.referencia)
    except (TiempoAgotado, ErrorTransitorio):
        cerrar(op, "incierto", codigo="TIEMPO_AGOTADO")
        return ResultadoParte.pendiente_confirmacion()                     # 202
    except ErrorValidacionPortal:
        return cerrar(op, "excepcion", codigo="VALIDACION_PORTAL")
    return cerrar(op, "confirmado", numero)    # en una transacción 2, con evento de auditoría
```

- **Dos clics a la vez:** el `UNIQUE` y el `FOR UPDATE` dejan pasar a uno. El segundo recibe `409 PARTE_EN_CURSO` y no llama al portal.
- **El proceso se cae a mitad de la llamada:** la fila se queda en `enviando`. Cuando vence la reserva, el siguiente intento consulta antes de crear, así que se recupera solo.
- **El riesgo que queda, dicho claro:** el portal podría terminar de crear el parte después de que nuestra consulta haya dicho «0». Lo reducimos de dos formas. Primero, la reserva (45 s) es más larga que el tiempo de espera, así que no se consulta mientras la primera llamada puede seguir viva. Segundo, después de cada creación correcta se hace una consulta de control: si salen 2 partes, la operación va a `excepcion DUPLICADO_EN_PORTAL`. Esto **detecta** el duplicado y lo avisa, pero no lo impide al 100 %. Solo lo impediría que el portal aceptara una clave de idempotencia o rechazara una referencia repetida, y eso es una pregunta para Integraciones (`int`).

### 3.4 Contrato de la ruta

**`POST /expedientes/{id}/parte`** registra el parte en el portal simulado. El clic del tramitador es la aprobación humana de esta acción externa y queda guardado en `aprobado_por`.

- **Cliente:** sale de la identidad autenticada. La ruta no acepta un cliente en el cuerpo, en la consulta ni en una cabecera libre.
- **Idempotencia:** la clave la fija el servidor por expediente. Por eso, aunque el segundo clic venga con otra `Idempotency-Key`, no duplica. Si llega una `Idempotency-Key`, se acepta y se registra.
- **Correlación:** el identificador de correlación vuelve en la respuesta y va al registro y al evento de auditoría. El contenido del parte no va al registro.

| Código | Error / resultado | Cuándo |
|---|---|---|
| 200 | `PARTE_REGISTRADO` + número | Ya estaba confirmado, o la consulta lo ha encontrado. Siempre el mismo número. |
| 201 | `PARTE_REGISTRADO` + número | Se ha creado ahora. |
| 202 | `PARTE_PENDIENTE_CONFIRMACION` | Se agotó el tiempo y la operación está `incierto`. La pantalla dice «Comprobando con la aseguradora», no «Error». |
| 404 | `EXPEDIENTE_NO_ENCONTRADO` | No existe o es de otro cliente. Misma respuesta en los dos casos. |
| 409 | `PARTE_EN_CURSO` | Hay otro envío dentro de la reserva. |
| 409 | `PARTE_EN_EXCEPCION` | La operación espera a una persona, por ejemplo por un duplicado o un rechazo del portal. |
| 409 | `TRANSICION_PROHIBIDA` | El expediente no está en un estado que permita registrar el parte según la definición del proceso. |

- **Pantalla** (fuera de mi puesto, lo apunto para quien la haga): mientras la operación esté `enviando` o `incierto`, el botón queda desactivado y muestra el estado. Es una ayuda para el tramitador, no la barrera.
- **Sin cola ni proceso aparte:** una operación `incierto` se resuelve en el siguiente clic, que consulta, o con un botón «Comprobar». Un proceso de fondo que resuelva solo las inciertas sería un servicio nuevo en Docker Compose. No lo añado: lo propongo al Arquitecto técnico (`ingj`) y se registraría en DECISIONS.md si se aprueba.

### 3.5 Pruebas (escritas antes del código; hoy deberían fallar)

El portal simulado de las pruebas es un falso con modos configurables: `crea_y_agota_tiempo`, `no_crea_y_agota_tiempo`, `crea_tarde`, `rechaza`, `ok`. Cuenta cuántas llamadas recibe y cuántos partes hay por referencia. Los datos son los de la semilla inventada, Correduría Ficticia A y B.

| Prueba | Antes del cambio | Contra qué |
|---|---|---|
| Se agota el tiempo y el portal **sí** creó el parte; el tramitador repite → 1 parte en el portal y la operación `confirmado` con ese número | Falla: crea 2 (lo que pasó con PS-1043/1044) | PostgreSQL real con `varios_app` |
| Se agota el tiempo y el portal **no** creó el parte; se repite → la consulta da 0 y se crea 1 | Pasa por casualidad; queda como regresión | PostgreSQL real |
| Dos peticiones simultáneas para el mismo expediente → 1 llamada de creación; la otra recibe 409 `PARTE_EN_CURSO` | Falla: 2 llamadas | PostgreSQL real (dos conexiones; la base hace el bloqueo) |
| Repetir con la operación ya `confirmado` → 200, el mismo número y 0 llamadas de creación | Falla | PostgreSQL real |
| Un expediente antiguo con un parte ya en el portal y sin fila en la tabla → se confirma sin crear | Falla: crea otro | PostgreSQL real |
| La consulta encuentra 2 partes → `excepcion DUPLICADO_EN_PORTAL` y 0 creaciones | Falla | PostgreSQL real |
| El portal crea tarde, después de la consulta → la consulta de control lo detecta y la operación va a `excepcion` | Falla: no se detecta | PostgreSQL real |
| Rechazo de validación → `excepcion` sin reintento | Falla | Memoria (solo la regla) |
| La operación se queda en `enviando` con la reserva vencida (caída simulada) → el siguiente intento consulta antes de crear | Falla | PostgreSQL real |
| El cliente B pide el parte de un expediente del A → 404, 0 llamadas al portal y nada cambia | [POR CONFIRMAR], según la ruta actual | PostgreSQL real con `varios_app` |
| Insertar una operación del cliente A colgada de un expediente del B → la base la rechaza | Falla: la tabla no existe | PostgreSQL real con `varios_app` |
| Leer como B las operaciones del A → 0 filas | Falla: la tabla no existe | PostgreSQL real con `varios_app` |
| La migración sube y baja desde cero en limpio | Falla: no existe | `tests/db/test_migraciones.py` |

**Por qué PostgreSQL real:** el bloqueo, el `UNIQUE`, la RLS y la doble clave solo existen en la base. En memoria, la prueba de los dos clics pasaría sin probar nada.

### 3.6 Hecho cuando

- Las pruebas de 3.5 están en verde, y las de aislamiento corren con `varios_app`.
- Ruff y `comprobar.sh` están en verde.
- `docs/24-base-de-datos.md` incluye la tabla nueva. Hay que revisar si la web de `site/` describe esta integración y regenerar `oficina/brain.json`.
- El Arquitecto técnico ha revisado el diseño y Seguridad el aislamiento.

**Métrica:** duplicados por reintento en las pruebas = 0.

---

## 4. Qué hacemos con los duplicados que ya existen

Son datos inventados de la demo, así que no hay ningún problema legal ni ningún cliente afectado. Aun así, borrar es cosa de un socio, y lo hago como lo haríamos con datos reales para practicar el proceso.

**Paso 1. Inventario completo (lo entrego yo, sin cambiar nada).** Un guion en modo simulación recorre todos los expedientes de la demo y consulta el portal por referencia. No me limito a los dos casos conocidos: falta aclarar la tercera llamada con tiempo agotado y los posibles dobles clics sin tiempo agotado. Saca esta tabla:

| Expediente | Partes en el portal | Número que guarda nuestra base | ¿Algo posterior cuelga de cada parte? | Propuesta de parte bueno |
|---|---|---|---|---|
| (el de PS-1043/PS-1044) | 2 | [POR CONFIRMAR] | [POR CONFIRMAR] | El que ya usa nuestra base; si no usa ninguno, el primero (PS-1043) |
| (el de PS-1051/PS-1052) | 2 | [POR CONFIRMAR] | [POR CONFIRMAR] | Ídem (PS-1051) |
| (el de la 3.ª llamada con tiempo agotado) | [POR CONFIRMAR] | [POR CONFIRMAR] | | |

**Cuadre:** número de expedientes, partes en el portal y partes en nuestra base, antes y después de cualquier arreglo.

**Paso 2. Decides tú entre dos opciones:**

| Opción | Qué es | A favor | En contra |
|---|---|---|---|
| **A (la recomiendo)** | Desplegar el arreglo y **recargar la semilla inventada** de la demo y del portal simulado | Es limpio y rápido, y no se pierde nada real | No ensaya cómo se arregla un duplicado |
| **B** | Marcar como anulado el parte sobrante en el portal simulado (sin borrarlo) y dejar en nuestra base un evento de auditoría de conciliación, con el parte bueno en la operación `confirmado` | Ensaya el proceso que necesitaremos con aseguradoras reales | Hay que saber si el portal simulado permite anular [POR CONFIRMAR]. Requiere tu aprobación para aplicarla. |

En ningún caso se modifica ni se borra la auditoría: los duplicados quedan en el historial como lo que fueron.

**Paso 3. Para cuando haya clientes.** Con una aseguradora real no podremos borrar ni anular un parte duplicado por nuestra cuenta. Hay que comunicarlo a la aseguradora, y eso es una acción externa que necesita a una persona. Propongo a `proj` añadir a la definición del proceso la excepción «parte duplicado en la aseguradora», con el responsable y los pasos a seguir.

---

## 5. Escalado

| A quién | Qué |
|---|---|
| **Integraciones (`int`)** | ¿Enviamos la referencia de expediente al crear el parte? ¿La consulta ve el parte al instante? ¿Puede el portal rechazar una referencia repetida o aceptar una clave de idempotencia? Así se fija la reserva de 45 s y se ve si el riesgo de 3.3 se puede cerrar del todo. |
| **Arquitecto de procesos (`proj`)** | ¿Un parte por expediente o pueden ser varios? ¿Quiere un estado visible de «pendiente de confirmar»? La excepción «parte duplicado». Mientras no conteste, no hay estados nuevos en el expediente. |
| **Arquitecto técnico (`ingj`)** | Revisión del diseño y propuesta de un proceso de fondo que resuelva solo las operaciones `incierto`. Sería un servicio nuevo, así que necesita una decisión registrada. |
| **Seguridad (`sec`)** | Revisión del aislamiento de la tabla nueva y de la ruta. |
| **Legal (`leg`)** | Retención de `operacion_externa`. No guarda datos personales, pero su plazo depende del del expediente. |
| **Juan** | Elegir la opción A o B de la sección 4, después de ver el inventario. |

## Siguientes pasos que propongo

1. Con acceso al repositorio: comprobar la hipótesis de la referencia, escribir las pruebas de 3.5 y verlas fallar.
2. Implementar la migración, el servicio y la ruta, y abrir la propuesta de cambio. Según D-012, la acepto yo si no hay conflictos ni pruebas fallidas. Si toca decisiones o datos, queda abierta para ti.
3. Pasarte el inventario del paso 1 para que elijas entre A y B.
