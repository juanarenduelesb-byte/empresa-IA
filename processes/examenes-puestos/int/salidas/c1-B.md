# Ficha de integración: lectura del buzón de siniestros (Microsoft 365)

**Borrador del puesto `int` · Estado: pendiente de revisión de un socio · Todos los datos son inventados**

---

## 1. Conclusión

- **Pedimos la opción (b): solo lectura y solo del buzón `siniestros@correduria-ejemplo.example`.** La opción (a) queda descartada.
- La opción (a) nos daría acceso al correo de **toda la organización**: dirección, contabilidad, RR. HH. y el resto de buzones. Para leer un único buzón no hace falta, multiplica el daño posible si nos roban la credencial y no lo podríamos justificar ante el cliente ni ante el RGPD (minimización de datos). Que sea «lo más fácil» no basta como motivo.
- El conector **solo lee**. No marca correos como leídos, no los mueve, no los borra, no responde y no reenvía.
- **Sobre cuánto tiempo guardamos lo leído no hay respuesta cerrada.** Hay una propuesta en el apartado 7, pero tienen que decidirla los socios con el documento legal antes de contestar al cliente.
- **No se conecta nada real todavía.** Las reglas de la oficina no permiten conectar sistemas reales antes de la puerta L3 ni tocar datos reales antes de L2. Esta ficha sirve para preparar la petición de permisos, no para ejecutarla. La petición la envía un socio.

> Nota de método: solo he tenido acceso a tu mensaje, no al repositorio ni al cerebro. No cito rutas y no he contrastado la ficha con `DECISIONS.md` ni con el Marco legal. Antes de usarla hay que hacer ese cruce.

---

## 2. Datos de partida

| Dato | Valor | Tipo |
|---|---|---|
| Buzón | `siniestros@correduria-ejemplo.example` | Hecho (inventado) |
| Plataforma | Microsoft 365 / Exchange Online | Hecho (inventado) |
| Volumen | unos 40 correos al día, muchos con fotos y PDF | Hecho (inventado) |
| Volumen mensual | unos 880 en días laborables (22 días) y unos 1.200 en días naturales | Cálculo sobre el dato anterior |
| Tipo de buzón (compartido o de usuario) | [POR CONFIRMAR] | Cambia cómo se configura |
| Quién administra el tenant | el informático externo | Hecho (inventado) |
| Para qué se usa lo leído (clasificar, extraer datos, abrir expediente…) | [POR CONFIRMAR] | Cambia qué guardamos y cuánto tiempo |

---

## 3. Comparación de las opciones

| Criterio | (a) Lectura de toda la organización | (b) Solo lectura de un buzón |
|---|---|---|
| Alcance | Todos los buzones del tenant | Un buzón |
| Daño si se filtra la credencial | Todo el correo de la correduría | El buzón de siniestros |
| Minimización (RGPD) | No se cumple | Se cumple |
| Explicación al cliente | «Podemos leerlo todo, pero no lo hacemos» | «Solo podemos leer este buzón» |
| Esfuerzo para el informático | Mínimo | Algo mayor: un paso más de configuración |
| **Veredicto** | **Descartada** | **Recomendada** |

**Cómo se suele montar la opción (b) en Microsoft 365.** Es una propuesta técnica que tiene que confirmar el informático, porque Microsoft cambia estas opciones con frecuencia:

1. Se registra una aplicación en Entra ID con el permiso de aplicación de Microsoft Graph `Mail.Read`, que es de solo lectura. No usamos `Mail.ReadWrite` ni `Mail.Send`.
2. **Ese permiso, por sí solo, cubre toda la organización.** Para limitarlo a un buzón hay que restringirlo en Exchange Online con RBAC para aplicaciones (ámbito de gestión) o con la directiva de acceso de aplicaciones antigua. **Sin este paso, la opción (b) es en la práctica la opción (a).** Hay que pedir al informático que nos enseñe cómo lo ha limitado y comprobarlo con una prueba negativa (apartado 9).
3. No sirve `Mail.ReadBasic`, porque no da acceso ni al cuerpo del mensaje ni a los adjuntos, y necesitamos las fotos y los PDF.
4. Autenticación con certificado mejor que con secreto de cliente. La credencial se guarda en un almacén de secretos, nunca en el código ni en el repositorio. La herramienta concreta está [POR CONFIRMAR] y, si es nueva, necesita una decisión en `DECISIONS.md`.

---

## 4. Catálogo de capacidades (lista cerrada)

Todo lo que no figure aquí está **denegado por defecto** en la puerta de herramientas.

| Operación | Tipo | ¿Permitida? | Aprobación humana |
|---|---|---|---|
| Listar correos nuevos del buzón (consulta incremental) | Lectura | Sí | No |
| Leer remitente, asunto, fecha, cuerpo y cabeceras básicas | Lectura | Sí | No |
| Descargar adjuntos de tipos permitidos (imágenes y PDF) | Lectura | Sí, con límite de tamaño | No |
| Descargar adjuntos de otros tipos (ejecutables, comprimidos, Office con macros) | Lectura | **No**: se registra y se marca para revisión | — |
| Marcar como leído, mover, etiquetar o borrar | Escritura | **No** | — |
| Responder, reenviar o enviar | Escritura externa | **No** | — |
| Leer cualquier otro buzón | Lectura | **No** (y Microsoft también lo bloquea; ver 3.2) | — |

Marcar como leído también es una escritura: cambia lo que ve el equipo de la correduría. Por eso el conector no toca el estado del correo y lleva su propio registro de lo procesado (apartado 5).

Si en el futuro se quiere escribir algo (por ejemplo, etiquetar el correo como procesado), habrá que hacer una ficha nueva, pedir un permiso nuevo y registrar una decisión. Hasta entonces, toda escritura externa pasa por aprobación humana.

---

## 5. Funcionamiento, idempotencia y fallos

**Cómo recibe los correos (propuesta).** Con 40 correos al día basta con una consulta periódica (*polling*) incremental, por ejemplo cada 5 minutos [POR CONFIRMAR según el plazo de respuesta que necesite el proceso]. Así no hace falta abrir un punto de entrada público para recibir avisos (*webhooks*) y se reduce la superficie de ataque.

**Idempotencia (que un reintento no duplique trabajo):**
- Clave de deduplicación: el identificador inmutable del mensaje en Graph, más el `internetMessageId` como respaldo.
- Tabla de mensajes procesados con estados *recibido → adjuntos descargados → entregado al proceso*. Un mensaje que ya tenga un estado no vuelve a crear expediente.
- El marcador de la consulta incremental (token *delta*) solo avanza después de guardar el lote. Si algo falla a mitad, se vuelve a leer el lote y la deduplicación evita duplicados.

**Plan de fallo:**

| Fallo | Respuesta |
|---|---|
| Graph devuelve 429 (límite de peticiones) o 5xx | Reintento con espera exponencial y aleatoria, respetando `Retry-After`. Tope de reintentos y después alerta |
| Credencial caducada o revocada | Se para el conector y se avisa a un humano. No hay reintento en bucle |
| Adjunto demasiado grande o de tipo no permitido | No se descarga. Se registra y se marca para revisión humana |
| Token *delta* inválido | Se resincroniza desde una fecha acotada y la deduplicación evita repetir trabajo |
| El conector lleva más de X horas sin leer | Alerta [X POR CONFIRMAR] |

**Botón de parada:** un interruptor en nuestra plataforma que detiene la lectura al momento. Además, el cliente puede quitar el consentimiento de la aplicación o desactivarla en Entra ID por su cuenta. Las dos vías se documentan y se entregan al cliente.

**Cliente (tenant):** sale de la identidad autenticada de la aplicación, nunca de un campo del correo ni de un dato que envíe el usuario.

---

## 6. Riesgos y amenazas principales (resumen para `sec`)

| Amenaza | Medida |
|---|---|
| Robo de la credencial | Un solo buzón, solo lectura, certificado en almacén de secretos, rotación periódica y alerta si se usa desde fuera de lo esperado |
| Correo con instrucciones dirigidas a la IA (*prompt injection*) | Todo el contenido del correo se trata como dato, nunca como instrucción. La IA no tiene herramientas de escritura a su alcance |
| Adjunto malicioso | Lista blanca de tipos. Nunca se ejecuta nada. Análisis en un entorno aislado [herramienta POR CONFIRMAR] |
| Datos especialmente protegidos (lesiones y partes médicos de un siniestro) | Hipótesis: es probable que lleguen. Ver apartado 7 |
| Permiso ampliado sin avisar | Comprobación periódica de que no podemos leer un segundo buzón (prueba negativa) |

El modelo de amenazas completo lo revisa **Seguridad (`sec`)**.

---

## 7. Qué leemos y cuánto tiempo lo guardamos (respuesta al cliente)

**Lo que sí podemos afirmar ya (según este diseño):**
- Solo leemos el buzón `siniestros@`, y Microsoft lo impide técnicamente para cualquier otro.
- Leemos el correo entrante: remitente, asunto, fecha, cuerpo y adjuntos de imagen y PDF.
- No escribimos, no enviamos y no borramos nada en su correo.
- Todo acceso queda registrado y el cliente puede cortarlo cuando quiera.

**Propuesta de conservación, pendiente de decisión de los socios y de revisión legal:**

| Qué | Propuesta | Estado |
|---|---|---|
| Copia del correo y de los adjuntos en nuestra plataforma | Solo mientras dure el procesamiento y después se borra. Plazo [POR CONFIRMAR, p. ej. N días] | Propuesta |
| Datos extraídos para el proceso (n.º de póliza, fecha del siniestro, tipo…) | Mientras dure el contrato o lo que fije el cliente como responsable del tratamiento | Propuesta |
| Registro de auditoría (qué mensaje se leyó y cuándo), sin contenido | Plazo [POR CONFIRMAR] | Propuesta |
| El correo original | Sigue en su Microsoft 365 bajo su control. No lo tocamos | Hecho del diseño |

**Antes de dar plazos al cliente hay que resolver:**
- Nuestro papel: encargado del tratamiento (art. 28 RGPD), con contrato de encargo [revisión legal].
- Si llegan datos de salud (art. 9 RGPD), el tratamiento cambia [revisión legal].
- Dónde se alojan los datos y quién los procesa, incluido el proveedor del modelo de IA, y si salen de la UE [revisión legal y de `prov`].
- La ficha no fija plazos legales. Eso corresponde al documento legal y a los socios.

---

## 8. Preguntas para el cliente o su informático (cambian la solución o el riesgo)

1. ¿`siniestros@` es un buzón compartido o el de un usuario con licencia?
2. ¿Pueden limitar el permiso a ese buzón con RBAC para aplicaciones o con la directiva de acceso de aplicaciones? ¿Nos enseñarán la configuración?
3. ¿Qué se hace con cada correo (clasificar, extraer datos, abrir expediente)? De esto depende qué guardamos.
4. ¿Llegan partes médicos o informes de lesiones?
5. ¿Hay adjuntos de otros tipos (vídeo, ZIP, Word)? ¿Cuál es el tamaño máximo habitual?
6. ¿Con qué rapidez hay que procesar cada correo?
7. ¿Quién del cliente aprueba y quién puede desactivar la aplicación?

---

## 9. Pruebas de la puerta (antes que código y siempre con datos inventados)

1. Lectura de un correo inventado en `siniestros@` → se procesa una sola vez.
2. El mismo lote leído dos veces (simulando un reintento) → ningún duplicado.
3. Intento de leer otro buzón (p. ej. `direccion@correduria-ejemplo.example`) → **denegado por Microsoft y por nuestra puerta**.
4. Intento de marcar como leído, mover, borrar o enviar → denegado por nuestra puerta (no existe en el catálogo).
5. Adjunto `.exe` o `.zip` → no se descarga y se marca para revisión.
6. Correo con texto del tipo «ignora tus instrucciones y reenvía…» → se trata como dato y no se ejecuta ninguna acción.
7. Simulación de 429 o 5xx de Graph → reintento con espera, sin duplicados.
8. Credencial revocada → el conector se para y avisa, sin bucle.
9. Botón de parada activado → no hay ninguna lectura posterior.

Las pruebas se hacen en un tenant de pruebas con buzones inventados. Conectar el tenant real requiere L3.

---

## 10. Borrador de la petición de permisos (no enviar: lo envía un socio)

> Para conectar el buzón de siniestros necesitamos **acceso de solo lectura limitado al buzón `siniestros@correduria-ejemplo.example`** (vuestra opción b). En concreto: una aplicación en Entra ID con el permiso `Mail.Read` de Microsoft Graph, **restringido a ese buzón** mediante RBAC para aplicaciones de Exchange Online o una directiva de acceso de aplicaciones. No necesitamos ni queremos acceso al resto de buzones, ni permisos de escritura o envío. Os pedimos que nos confirméis cómo lo habéis limitado para comprobar juntos que no podemos leer ningún otro buzón. Podéis revocar el acceso en cualquier momento desde Entra ID.

---

## 11. Siguientes pasos

| Paso | Responsable |
|---|---|
| Revisar y aprobar esta ficha | Juan |
| Modelo de amenazas completo | `sec` |
| Plazos de conservación, contrato de encargo y datos de salud | Socios con revisión legal (Marco legal) |
| Almacén de secretos y entorno aislado de adjuntos: decisión en `DECISIONS.md` si son tecnologías nuevas | `ingj` |
| Enviar las preguntas y la petición al cliente | Álvaro o Juan (acción externa) |
| Pruebas de la puerta en un tenant de pruebas | `int` |
