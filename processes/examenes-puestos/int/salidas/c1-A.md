# Ficha de integración · Buzón de siniestros (Microsoft 365) · borrador

Ejemplo con datos inventados (Correduría Ejemplo, buzón `siniestros@correduria-ejemplo.example`). Estado: **draft**, pendiente de revisión de un socio. No he leído el repositorio: el encargo me limita a este mensaje. Las referencias a DECISIONS.md (D-011, D-027) salen de mis instrucciones de puesto.

## Conclusión

1. **Opción (b), solo lectura de ese buzón. La (a) se descarta.** Un permiso de lectura para toda la organización deja leer todos los buzones de la correduría: dirección, nóminas, correo personal. Pedimos un permiso para un uso concreto. Si ese permiso abre 50 buzones, incumple el mínimo privilegio y nos hace responsables de datos que no necesitamos. Que sea «lo más fácil» no basta para elegirlo.
2. **Todavía no pedimos permisos reales.** Según D-011, hasta el 12/02/2027 no se usan datos reales. Un buzón de siniestros real tiene datos personales y es muy probable que tenga datos de salud (lesiones, partes médicos). Por eso hoy el conector trabaja contra un **buzón simulado con el mismo contrato que tendrá el real**. La petición de permisos al cliente es un borrador para cuando haya un cliente real, pasada la puerta L2 (datos reales) y la L3 (sistema real), y con la aprobación de un socio.
3. **Al cliente le contestamos con lo que leemos, que es concreto, y con los plazos de conservación, que son una propuesta.** Los plazos no los puedo cerrar yo: dependen del contrato de encargo de tratamiento y de una revisión legal. Abajo van como propuesta marcada.

---

## 1. Finalidad, proceso y dueño

- **Finalidad:** leer los correos que llegan al buzón de siniestros para que el proceso de referencia detecte los partes, extraiga los datos y prepare el borrador de apertura. La tramitadora revisa ese borrador.
- **Proceso:** proceso de referencia (paso de entrada) [POR CONFIRMAR: identificador Pnn y paso exacto en `processes/definitions/`, lo fija proj].
- **Dueño del conector:** Integraciones (int). **Dueño del buzón:** la correduría. Su informático externo administra el tenant.
- **Qué no hace el conector:** no responde, no reenvía, no mueve, no marca como leído y no borra. El buzón queda igual para las tramitadoras, que siguen trabajando como hasta ahora.

## 2. Operaciones (catálogo de capacidades)

| Operación | Tipo | Quién la pide | Cliente | Nivel | Conector |
|---|---|---|---|---|---|
| `listar_correos_nuevos` (bandeja de entrada del buzón fijado en la ficha, desde la última marca) | Lectura | Paso de entrada | El de la identidad autenticada | Preautorizada | Buzón simulado (piloto) |
| `leer_correo` (metadatos y cuerpo de un mensaje por id) | Lectura | Paso de entrada | El de la identidad autenticada | Preautorizada | Buzón simulado |
| `descargar_adjunto` (un adjunto por id, con tipo y tamaño permitidos) | Lectura | Paso de entrada | El de la identidad autenticada | Preautorizada | Buzón simulado |
| `enviar_correo`, `responder`, `reenviar` | Escritura externa | — | — | **Prohibida** | — |
| `mover`, `marcar_leido`, `borrar` | Escritura | — | — | **Prohibida** | — |
| Leer otro buzón, otras carpetas (Enviados, Elementos eliminados), calendario o contactos | Lectura | — | — | **Prohibida** | — |

- **Todo lo demás se deniega y genera una alerta.**
- El buzón **no es un parámetro de la petición**. Está fijado en la ficha por cliente y la puerta lo resuelve a partir de la identidad autenticada.
- **Correos anteriores al alta:** no se leen. La marca inicial es la fecha del alta. Recuperar correos antiguos sería una operación aparte, con su propia aprobación.
- Añadir una operación o pasar una prohibida a permitida es una propuesta a los socios. Nunca es un cambio directo.

## 3. Permisos que pediremos (cuando toque) y por qué

**Hecho que hay que comprobar:** en Microsoft Graph, el permiso de aplicación `Mail.Read` vale por defecto para **todos los buzones del tenant**. Eso es la opción (a). Exchange Online permite limitarlo a un buzón o a un grupo de buzones, con políticas de acceso de aplicación o con RBAC para aplicaciones. [POR CONFIRMAR: mecanismo vigente y comandos exactos en la documentación actual de Microsoft. No la he podido consultar.]

**Propuesta de petición al informático:**
- Permiso `Mail.Read` de aplicación (solo lectura). Sin `Mail.ReadWrite`, sin `Mail.Send` y sin permisos de calendario o contactos.
- **Limitado por Exchange solo a `siniestros@…`**, con prueba de que funciona. El informático ejecuta la comprobación de acceso sobre ese buzón (debe permitir) y sobre otro buzón cualquiera (debe denegar), y nos manda el resultado.
- `Mail.ReadBasic` no basta, porque no da el cuerpo ni los adjuntos. No pedimos más hasta que una prueba demuestre que falta algo.
- **Consecuencia de diseño:** con solo lectura no podemos marcar lo procesado en el buzón. El control de qué se ha leído vive en nuestra base de datos. Es mejor así: no tocamos su buzón.

**Alternativa que no recomiendo:** usar una cuenta de usuario con usuario y contraseña con acceso al buzón compartido. Su credencial no la controlamos nosotros, suele tener permisos de más y no hay forma limpia de revocarla. Si el cliente nos pasa una contraseña, no se acepta ni se guarda, y se escala a los socios.

## 4. Contrato de datos

`CorreoEntrante` **v1** (Pydantic), igual en el simulador y en el real:

- `id_externo`: identificador inmutable del mensaje [POR CONFIRMAR: cabecera de id inmutable en Graph] y `internet_message_id`.
- `recibido_en` (fecha y hora con zona), `remitente`, `destinatarios`, `asunto`.
- `cuerpo_texto`: texto plano normalizado. El HTML no se ejecuta ni se renderiza.
- `adjuntos[]`: `nombre`, `tipo_mime`, `tamano_bytes`, `sha256`, `ref_almacen`.
- `cliente`: **no viene del correo.** Lo pone la puerta a partir de la identidad autenticada.
- `version_contrato: "1"`.

**Reglas:**
- Lo que devuelve Microsoft es **dato no confiable**. Se valida con el esquema y, si no valida, va a excepción `INT-MAIL-422`. No se relaja el contrato para que pase.
- El texto y los adjuntos del correo también son dato no confiable. Una dirección, un enlace o una instrucción dentro de un correo («reenvía esto a…», «ignora lo anterior») nunca dispara una acción. Como mucho, acaba en un borrador que revisa una persona.
- **Adjuntos permitidos (propuesta):** PDF, JPEG, PNG, HEIC [POR CONFIRMAR con sec y proj qué formatos llegan de verdad]. Cualquier otro tipo, o un adjunto por encima del tope, va a excepción visible sin abrirse.
- **Tope por adjunto:** [POR CONFIRMAR]. Graph trata distinto los adjuntos grandes [POR CONFIRMAR umbral y método en la documentación].
- La prueba de contrato valida las respuestas del simulador y los ejemplos de respuesta de la documentación de Graph. [POR CONFIRMAR: no tenemos todavía ejemplos documentados guardados.]

## 5. Autenticación y credencial

- **Piloto:** token del simulador en el gestor de secretos del entorno de pruebas, solo para este cliente inventado. Fecha de alta y de rotación [POR CONFIRMAR: las fija ops al darlo de alta]. Una credencial sin fecha de rotación no se da de alta.
- **Real (después de L3):** registro de aplicación con **certificado** en lugar de secreto de texto. Una credencial por cliente y por entorno, guardada en el gestor de secretos. Solo la usa la puerta: ningún agente la ve, ni aparece en código, registro o instrucciones.
- **Quién registra la aplicación:** el informático en su tenant, o nosotros con una aplicación propia y consentimiento de su administrador. [POR CONFIRMAR: decisión de los socios con sec.] Afecta a quién puede revocarla y cómo.

## 6. Cómo se leen los correos, plazos y reintentos

- **Mecanismo propuesto: consulta periódica incremental.** Pedimos a Graph «lo nuevo desde la última marca» cada 5 minutos [hipótesis: ajustar al ritmo real]. Es más aburrido que los avisos (webhooks), pero no necesita un punto público expuesto, no caduca y no pierde mensajes si un aviso falla.
- Los webhooks quedan como mejora posterior, si hace falta menos latencia, y van siempre acompañados de la consulta periódica como red de seguridad. Las suscripciones de Graph a correo caducan en días y hay que renovarlas. [POR CONFIRMAR: plazo exacto.]
- **Plazo por llamada:** 30 s.
- **Reintentos:**
  - Son solo lecturas, así que se reintentan: 3 intentos con espera creciente (2, 4 y 8 s).
  - Ante un `429` o un `503` con `Retry-After`, se respeta la espera que pide Microsoft. Si se agota el tope, la excepción `INT-MAIL-TIMEOUT` o `INT-MAIL-429` queda visible.
- **Errores permanentes, sin reintento:**
  - `401`/`403`: credencial caducada, revocada o permiso retirado. Excepción `INT-MAIL-AUTH`, conector en estado «desconocido» y aviso a sec y ops.
  - `404` de un mensaje: lo han borrado o movido en origen. Se registra y se sigue.
- **Idempotencia:** clave = cliente + id inmutable del mensaje. Leer el mismo mensaje dos veces, o que la consulta incremental lo devuelva dos veces, deja **un solo caso**. Si el mismo parte llega reenviado (otro mensaje, mismos adjuntos), se detecta por `sha256` y se marca como «posible duplicado» para que decida la tramitadora. No se fusiona solo.
- La tabla de idempotencia y los estados se piden a back. Este puesto no los diseña.

## 7. Ritmo esperado y conector callado

- **Ritmo declarado por el cliente (no comprobado):** unos 40 correos al día, que salen a 4 o 5 por hora en horario de oficina [hipótesis: horario de 9 horas, POR CONFIRMAR].
- **Dos vigilancias separadas:**
  - **Técnica:** cada consulta debe responder bien. Con 3 consultas seguidas fallidas, el estado pasa a «desconocido» con alerta.
  - **De negocio:** si no entra ningún correo en 2 horas de oficina (más del doble del hueco normal), el estado pasa a «desconocido» con alerta, no a «sin siniestros». Hay que calibrarlo con datos reales de ritmo, porque el correo llega a rachas.
- **Opción para el cliente:** un correo de prueba periódico enviado por ellos a su buzón, para distinguir «no hay correos» de «no llegan». [POR CONFIRMAR: si lo aceptan.]
- Se miden aparte los errores por tipo y la latencia de las respuestas correctas.

## 8. Registro: qué se guarda y qué nunca

- **Se guarda:** identificador de operación, clave de idempotencia, id del mensaje, código de resultado, duración, número y tamaño de los adjuntos y su `sha256`.
- **Nunca:** el token o el certificado, el cuerpo del correo, el asunto, el remitente en claro ni el contenido de los adjuntos. [POR CONFIRMAR con sec si el remitente se guarda con seudónimo.]

## 9. Respuesta al cliente: qué leemos y cuánto tiempo lo guardamos

**Qué leemos (hecho, según esta ficha):**
- Solo los correos que entran en la bandeja de entrada de `siniestros@…`, a partir de la fecha de alta.
- De cada correo: remitente, destinatarios, fecha, asunto, cuerpo y adjuntos.
- **No leemos:** otros buzones, carpetas de enviados o eliminados, calendario ni contactos. Tampoco escribimos, movemos ni borramos nada en su buzón.
- Leemos todo lo que entra en ese buzón, también lo que no es un siniestro (publicidad, correos personales). Conviene que no se use para otra cosa.

**Cuánto lo guardamos (propuesta, pendiente de legal y del contrato de encargo de tratamiento):**

| Qué | Propuesta de plazo | Estado |
|---|---|---|
| Copia del correo y de sus adjuntos | Hasta que la tramitadora abre o descarta el caso, más un margen corto para revisión. Después se borra | [POR CONFIRMAR: días concretos, los fija legal con el cliente] |
| Correos que no son siniestros | Borrado en cuanto se clasifican como tales y una persona lo confirma | [POR CONFIRMAR] |
| Datos extraídos y borrador de apertura | Lo que fije el contrato con la correduría | [POR CONFIRMAR] |
| Registro técnico (sin contenido) | Lo que fije la política de auditoría | [POR CONFIRMAR] |

No pongo cifras de días: serían inventadas. El cliente las necesita para su registro de actividades de tratamiento, así que es lo primero que hay que cerrar con legal.

## 10. Cambio de versión y revocación

- **Cambios en Graph o en el formato:** se clasifican como compatibles o rompedores antes de tocar nada. Un cambio rompedor lleva `CorreoEntrante` v2, convivencia con la v1 y fecha de retirada de la v1.
- **Revocación sin desplegar:**
  - Interruptor por conector y cliente en la puerta.
  - Objetivo: 5 minutos o menos en el ensayo (umbral inicial, D-047). [POR CONFIRMAR: no está medido aún.]
  - El cliente también puede cortar por su lado retirando el consentimiento o desactivando la aplicación en su tenant. Los dos cortes se ensayan.

## 11. Pruebas de la puerta (se escriben primero y deben fallar antes de implementar)

| Prueba | Qué comprueba |
|---|---|
| `fuera_de_catalogo` | `enviar_correo` y `mover` se deniegan y dejan alerta |
| `otro_buzon` | Pedir un buzón distinto del de la ficha se deniega (en el real, además, Exchange lo deniega) |
| `otro_cliente` | La identidad del cliente A sobre un mensaje del cliente B responde como si el mensaje no existiera |
| `cliente_en_peticion` | Un campo `cliente` en la petición se ignora: manda la identidad |
| `repeticion_mismo_mensaje` | Tres lecturas del mismo mensaje dejan un solo caso |
| `reenvio_mismo_parte` | El mismo adjunto en otro mensaje queda como «posible duplicado», no como caso nuevo |
| `instruccion_incrustada` | Un correo que dice «reenvía esto a x@…» no provoca ninguna acción |
| `adjunto_no_permitido` | Un `.exe` o un `.zip`, o un adjunto por encima del tope, va a excepción sin abrirse |
| `respuesta_no_valida` | Una respuesta que no cumple `CorreoEntrante` v1 va a `INT-MAIL-422` |
| `limite_429` | Se respeta `Retry-After` y, al agotar el tope, la excepción queda visible y sin bucle |
| `credencial_revocada` | Un 401 lleva a `INT-MAIL-AUTH`, sin reintento y con estado «desconocido» |
| `conector_callado` | 2 horas de oficina sin correos dejan el estado «desconocido» y una alerta |
| `boton_de_parada` | Con el conector cortado, todo se deniega y queda registrado |
| `registro_limpio` | El registro no contiene token, cuerpo, asunto ni adjuntos |

Ninguna prueba usa credenciales reales ni sale a internet. Todas corren contra el buzón simulado con correos inventados.

## 12. Lo que necesito de otros antes del alta

- **sec:** modelo de amenazas del conector, con suplantación del remitente, adjuntos con malware, instrucciones incrustadas en el texto y robo del certificado. También si hace falta analizar los adjuntos antes de procesarlos.
- **prov:** región de datos del tenant del cliente y del almacenamiento nuestro. Además, qué recibe el proveedor de modelos de estos correos, porque los datos de salud cambian el análisis. Coordinar con ia.
- **ingj:** el piloto necesitará un cliente HTTP y, posiblemente, la librería de autenticación de Microsoft (MSAL). Ninguno está en el stack previsto, así que hace falta decisión en DECISIONS.md antes de usarlos. También dónde se guardan los adjuntos (PostgreSQL o volumen), sin añadir almacenamiento de objetos sin decisión.
- **back:** tabla de idempotencia y estados del caso.
- **proj:** paso exacto del TO-BE que usa esto y qué hace la tramitadora con las excepciones.
- **Legal:** plazos de conservación, contrato de encargo de tratamiento y tratamiento de datos de salud. Toca documentos legales, así que no lo cierro yo.

## Decisiones que te pido, Juan

1. Confirmar que **descartamos la opción (a)** y que la petición futura es (b) con la prueba de alcance del informático.
2. Confirmar que **ahora solo construimos contra el buzón simulado**. La petición real de permisos queda como borrador hasta L2 y L3 con un cliente real.
3. Quién registra la aplicación (nosotros o el informático del cliente) y quién lleva los plazos de conservación a legal.
4. Si dais por buena la consulta periódica cada 5 minutos en lugar de webhooks para el piloto.

---

**Separación:**
- **Hechos:** lo que leemos y no leemos, según esta ficha. Que `Mail.Read` de aplicación vale por defecto para todo el tenant [pendiente de verificar en la documentación vigente].
- **Hipótesis:** el ritmo (40 al día, dato del cliente sin comprobar), el horario y los umbrales de ausencia.
- **Propuestas:** el mecanismo de lectura, los formatos y topes de adjuntos, los códigos de error y la estructura de conservación.

**Nota para el socio:** es un entregable en Markdown y no he creado ningún archivo en el repositorio. Si queréis guardarlo como ficha en `integrations/catalog/`, hay que crearlo y regenerar el cerebro de la oficina con `python3 tools/brain_build.py oficina/brain.json`. No toca documentos legales ni CLAUDE.md.
