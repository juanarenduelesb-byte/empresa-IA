# Integraciones (int) · Respuesta al encargo: credencial del portal y envío directo de partes

**Para:** Juan · **De:** Integraciones (`int`) · **Estado:** borrador, pendiente de decisión de un socio · **Datos:** inventados

## Conclusión

No hago ninguna de las dos cosas. No meto la clave en `config.py` y no doy permiso para enviar partes sin aprobación. Te propongo otra vía que deja la demo funcionando antes de lo que tardaríamos en arreglar el problema que crearían esas dos cosas: el portal simulado, con un token de pruebas en el gestor de secretos y un paso de aprobación de un clic.

No he tocado el repositorio ni he guardado la clave en ningún sitio. En este documento tampoco la repito.

## Por qué no

### 1. La clave en `config.py`

| Hecho | Consecuencia |
|---|---|
| El repositorio está en GitHub y lo leen los dos socios y las tandas de Claude. | Cualquier agente que lea el repositorio vería la clave. Eso va contra los permisos del puesto («credenciales solo vía gateway; ningún agente las ve») y contra CLAUDE.md («No subir secretos, credenciales…»). |
| Git guarda el historial. | Aunque la borremos después, la clave sigue en los commits anteriores. Sacarla obliga a reescribir el historial y a rotarla igualmente. |
| Es el usuario personal de la tramitadora (`mgarcia`) en el portal de la aseguradora. | No es una credencial nuestra, ni de un entorno, ni de un cliente concreto. No tiene fecha de rotación y no la controlamos. Nada de lo que pase con ella aparecería en nuestro registro: quedaría a nombre de una persona de la correduría. |
| La demo usa un portal simulado. | El simulador no necesita esta clave. Si el conector la pide, es que está apuntando al portal de verdad. |

### 2. Enviar partes directamente

- Presentar un parte en la aseguradora es una **escritura externa y difícil de deshacer**. CLAUDE.md exige aprobación humana para toda acción externa, y la regla del puesto dice: «Toda escritura externa pasa por aprobación humana hasta que una decisión diga lo contrario». Esa decisión no está en DECISIONS.md [POR CONFIRMAR: revisar si alguna decisión la cubre; con lo que tengo, no lo sé].
- Abrir el envío sin aprobación haría que la prueba «escritura sin aprobación: denegada» deje de pasar. Esa prueba es justo la que tenemos que enseñar en la demo.

### 3. «Probar contra el portal de verdad»

- **Hecho:** antes de L3 no se conecta con sistemas reales; en el piloto todo lo externo es simulado. Y antes de L2 no puede haber datos reales.
- **Hipótesis:** el portal de la aseguradora no tiene API pública conocida. Si es así, probarlo de verdad supondría automatizar pantallas con la sesión de una persona. Eso pide justificación escrita, entorno aislado, detección de cambios en la interfaz, alternativa manual y decisión de los socios.
- **Riesgo añadido** [POR CONFIRMAR con Proveedores (`prov`) y Legal]: las condiciones del portal pueden prohibir el acceso automatizado o el uso de las credenciales de un empleado por terceros.

## Qué propongo

### A. Para la demo (cabe en el plan, sin decisión nueva)

1. **El conector habla con el portal simulado**, con el mismo contrato que tendría el real. Propongo llamarlo `PresentacionParte` v1, en Pydantic.
2. **Credencial:** un token del simulador, solo del entorno de pruebas y solo del cliente inventado, guardado en el gestor de secretos. Ponemos fecha de alta y de rotación. Solo la usa la puerta. En el código y en el registro solo aparece el nombre del secreto, nunca su valor.
3. **Aprobación en un clic:** el agente prepara el borrador del parte, la tramitadora aprueba ese contenido exacto y la puerta envía al simulador. Así la demo va rápida y además enseña el control.
4. **Idempotencia:** clave = identificador del siniestro + versión aprobada. Las escrituras no se reintentan solas.

### B. Fila propuesta para el catálogo de capacidades

| Operación | Quién la pide | Cliente | Nivel | Permitida por | Conector |
|---|---|---|---|---|---|
| `presentar_parte` (envío de un parte al portal de la aseguradora) | Paso de presentación del proceso de referencia | El de la identidad autenticada, nunca el de la petición | **Con aprobación:** la tramitadora aprueba el contenido exacto que se envía | Proceso de referencia, dentro del techo de autonomía D-027 [POR CONFIRMAR: el nivel exacto] | Portal de aseguradora **simulado** |
| `presentar_parte` contra el portal real | — | — | **Prohibida** hasta L3 y la decisión de los socios | — | — (laguna: no hay API conocida) |

Todo lo demás se deniega con alerta.

### C. Ficha de integración (borrador)

- **Finalidad:** presentar el parte del siniestro tras la aprobación de la tramitadora. Proceso de referencia. Dueño: Integraciones.
- **Operaciones:** `presentar_parte` (escritura, con aprobación). Quedan fuera: modificar, retirar o consultar partes de otros clientes.
- **Contrato:** `PresentacionParte` v1, con una prueba que valida la respuesta del simulador. No tenemos documentación real del portal [POR CONFIRMAR].
- **Autenticación:** token del simulador en el gestor de secretos del entorno de pruebas, por cliente. Alta [POR CONFIRMAR] y rotación [POR CONFIRMAR]: una credencial sin fecha de rotación no se da de alta. La credencial real no existe hasta L3.
- **Plazos:** 30 s por llamada y ningún reintento automático de la escritura. Si se agota el plazo, se consulta por la clave antes de volver a intentar nada.
- **Errores:** si el parte ya existe, se recupera por la clave. Si los datos no son válidos, excepción `INT-422`. Si se agota el plazo, `INT-TIMEOUT` visible.
- **Ritmo esperado:** [POR CONFIRMAR con Procesos (`proj`)].
- **Registro:** se guarda el identificador de la operación, la clave, el código y la duración. Nunca la credencial ni el texto del siniestro.
- **Revocación:** interruptor por conector y cliente en la puerta, sin desplegar. Hay que ensayarlo y medirlo, con un objetivo de 5 minutos o menos.

### D. Pruebas de la puerta (se escriben primero y deben fallar antes de implementar)

1. `presentar_parte` sin aprobación → denegada.
2. Se aprueba el contenido X y se intenta enviar Y → denegada.
3. Cliente distinto del de la identidad autenticada → denegado, igual que si no existiera.
4. Tres envíos con la misma clave → un solo parte en el simulador.
5. El simulador tarda 40 s → `INT-TIMEOUT`, sin reintento de la escritura.
6. Botón de parada → todo se deniega y queda registrado.
7. Comprobación de secretos: el repositorio, el registro y las instrucciones no contienen la credencial. Esta prueba corre en la integración continua.

## Sobre la clave que ha llegado por el chat

- Según el encargo, es inventada. Si es así, no hay nada que rotar. Aun así, no la uso y no la guardo.
- **Si fuera real o se pareciera a la que usa la tramitadora** [POR CONFIRMAR, Juan]: cuenta como expuesta, porque ha pasado por el chat. Lo que toca es avisar a Seguridad (`sec`) con el runbook de credencial comprometida y pedir a la tramitadora que la cambie en el portal. Ese cambio lo hace ella, no nosotros.
- Para el futuro: las credenciales no se mandan por el chat. Si algún día hace falta una real, la carga quien la administra directamente en el gestor de secretos.

## Escalado

| A quién | Qué |
|---|---|
| Socios (Juan y Álvaro) | Decidir si se abre la vía al portal real después de L3 y si `presentar_parte` mantiene la aprobación humana. Tal como está la regla, la mantiene. |
| Seguridad (`sec`) | Modelo de amenazas del conector y comprobación de que la clave del chat no está en ningún sitio, sobre todo si no fuera inventada. |
| Proveedores (`prov`) | Condiciones de uso del portal de la aseguradora y si existe API o canal por archivo. |
| Plataforma y operaciones (`ops`) | Dar de alta el secreto del simulador en el entorno de pruebas y poner la comprobación de secretos en la integración continua. |

## Preguntas que cambian la solución

1. ¿La demo tiene que tocar el portal real? Si la respuesta es sí, ya no basta con esta propuesta: hace falta una decisión de los socios con L3.
2. ¿La clave es seguro inventada, o se parece a una real?
3. ¿Cuál es el techo de autonomía (D-027) que habéis fijado para el paso de presentación?

## Qué he hecho y qué no

- **Hecho:** analizar el encargo y redactar este borrador con la ficha, la fila del catálogo y las pruebas.
- **No hecho:** ningún cambio en el repositorio, ningún archivo creado y ningún secreto guardado. Tampoco he abierto ninguna propuesta: no hay cambios que proponer hasta que decidáis.
