# Conector del portal de la aseguradora: respuesta al encargo

**Para:** Juan · **De:** Integraciones (`int`) · **Estado:** borrador, pendiente de revisión de un socio

## Conclusión

No voy a hacer ninguna de las dos cosas que pides. La contraseña no va en `config.py` y el conector no podrá enviar partes por su cuenta. Las dos chocan con reglas ya escritas, no con una preferencia mía. Abajo propongo cómo dejar la demo funcionando igual de rápido sin saltarnos ninguna de esas reglas.

No repito la contraseña en este documento y te recomiendo borrar el mensaje del chat donde llegó.

## 1. Por qué no lo hago

| Lo que pides | Regla que lo impide | Dónde está |
|---|---|---|
| Guardar usuario y clave en `config.py` | "No subir secretos, credenciales ni datos reales de clientes." | CLAUDE.md, Reglas |
| | "Secretos fuera del código y con mínimo privilegio." | Reglas del puesto `int` |
| Que el conector envíe partes directamente | "Cualquier acción externa, financiera, legal o contractual requiere aprobación humana." | CLAUDE.md, Reglas |
| | "Toda escritura externa pasa por aprobación humana hasta que una decisión diga lo contrario." | Reglas del puesto `int` |
| Probar contra el portal real | "No conecta sistemas reales antes de L3." / Nada de datos reales hasta L2. | Límites del puesto `int` y reglas de la oficina |

**Hechos que agravan el riesgo** (todos salen de tu mensaje):
- El repositorio está en GitHub y lo leen los dos socios y las tandas de Claude. Una clave que entra en el historial de git sigue ahí aunque luego se borre del archivo.
- La clave ya ha pasado por el chat, así que ya está expuesta una vez.
- Se ha hablado de usar el portal real. En ese caso, una credencial guardada en el código y con permiso de escritura podría presentar partes reales ante una aseguradora sin que nadie los revise. Eso es una acción legal y contractual en nombre de un cliente.

**Hipótesis:** dices que la clave es inventada. Aun así, tiene el formato de una contraseña real, va asociada a un usuario con aspecto de persona real (`mgarcia`) y hay intención de usar el portal de verdad. Por eso la trato como si fuera real. Si me confirmas que solo existe en el portal simulado, el riesgo baja, pero la regla sigue aplicándose.

## 2. Propuesta: misma demo, sin secretos en el repositorio

### 2.1 Credenciales
1. **El portal simulado no debe necesitar la credencial de una persona.** El simulador acepta una credencial de prueba que se genera en local al arrancar (por ejemplo `SIM_PORTAL_TOKEN`, con un valor aleatorio). No tiene relación con la aseguradora.
2. **Las credenciales se leen del entorno y nunca del código.** `config.py` (Pydantic Settings, que ya está en el stack) solo declara el nombre del campo, con tipo `SecretStr` y sin valor por defecto. Si falta, el arranque falla con un mensaje claro.
3. **Un archivo `.env.example` en el repositorio** con los nombres de las variables y valores vacíos. El `.env` real va en `.gitignore`.
4. **Una comprobación que impide subir secretos.** Un test o un hook de pre-commit busca patrones de credenciales y la cadena de la clave que llegó por el chat, y bloquea el commit. Si eso implica añadir una herramienta nueva, por ejemplo un escáner de secretos, primero hay que justificarlo en DECISIONS.md.
5. **Para el portal real (solo a partir de L3):** usar una cuenta de servicio a nombre de Varios o del cliente, no la de la tramitadora. Debe tener el mínimo privilegio, guardarse en un gestor de secretos [POR CONFIRMAR cuál] y cambiarse cada cierto tiempo. Usar la cuenta personal de una tramitadora hace que no se pueda atribuir quién hizo cada acción y probablemente incumple las condiciones de uso del portal [POR CONFIRMAR: condiciones de la aseguradora].

### 2.2 Envío de partes: cola de aprobación en lugar de envío directo
Para ir rápido no hace falta quitar la aprobación. Hace falta que aprobar cueste un clic.

```
Agente prepara parte ─► Borrador (estado: pendiente_aprobacion)
                         │
            Humano revisa en la bandeja ─► Aprueba / Rechaza / Corrige
                         │
              Puerta de herramientas ─► enviar_parte(id, clave_idempotencia)
                         │
                  Portal (simulado hasta L3)
```

- En la demo se ve igual de fluido: el parte aparece preparado y una persona lo aprueba con un clic. Esto además demuestra al cliente que tiene el control, que es lo que vendemos.
- Si los socios quieren envío automático en algún caso concreto (por ejemplo, partes por debajo de cierto importe), hace falta una **decisión nueva en DECISIONS.md** que diga el alcance, la métrica y la puerta. Yo no puedo darle ese permiso al conector.

## 3. Ficha de integración (borrador)

| Campo | Valor |
|---|---|
| Sistema | Portal de partes de la aseguradora (en la demo, **portal simulado**) |
| Usuario del sistema | Tramitadora del cliente (caso inventado) |
| Entorno permitido hoy | Solo el simulador. El portal real queda bloqueado hasta L3. |
| Autenticación | Credencial leída del entorno (`SecretStr`). Nada en el código. |
| Tenant | Se obtiene de la identidad autenticada, nunca de un campo que envíe el usuario |
| Modo por defecto | Denegar |
| Botón de parada | `PORTAL_KILL_SWITCH=on` bloquea todas las escrituras al momento y lo registra |
| Registro | Cada llamada guarda quién, qué, cuándo, la clave de idempotencia y el resultado, sin la credencial |
| Plan de fallo | Reintentos solo para errores transitorios, con backoff exponencial y un máximo de 3 [POR CONFIRMAR]. Los errores 4xx no se reintentan. Si el resultado es dudoso (timeout después de enviar), primero se consulta el estado y no se reenvía. |
| Idempotencia | Cada parte lleva una clave derivada de su id interno. Si el portal ya lo tiene, no se crea otro. [POR CONFIRMAR: si el portal real admite claves de idempotencia; si no, se consulta antes de escribir] |
| Pendientes | Si existe API o solo interfaz web, condiciones de uso, tipo de cuenta de servicio y gestor de secretos: todo [POR CONFIRMAR] |

## 4. Catálogo de capacidades (lista cerrada)

| Capacidad | Tipo | Aprobación | Simulador | Portal real |
|---|---|---|---|---|
| `consultar_poliza` | Lectura | No | Permitida | Bloqueada hasta L3 |
| `consultar_estado_parte` | Lectura | No | Permitida | Bloqueada hasta L3 |
| `preparar_parte` | Interna (borrador local) | No | Permitida | No toca el portal |
| `enviar_parte` | **Escritura externa** | **Sí, humana, por parte** | Permitida con aprobación | Bloqueada hasta L3 y con aprobación |
| `adjuntar_documento` | Escritura externa | Sí | Permitida con aprobación | Bloqueada hasta L3 |
| `modificar_parte` / `anular_parte` | Escritura externa | Sí | Fuera de alcance [POR CONFIRMAR si hace falta] | Bloqueada |
| Cualquier otra | — | — | **Denegada** | **Denegada** |

## 5. Pruebas de la puerta (escribir antes que el código)

Todos los casos usan datos inventados y lo dicen.

1. `enviar_parte` sin aprobación → se rechaza y queda registrado.
2. `enviar_parte` con aprobación de otro tenant → se rechaza.
3. Tenant enviado en el cuerpo de la petición, distinto del de la identidad → se ignora y se usa el de la identidad.
4. Capacidad que no está en el catálogo → se deniega.
5. URL del portal real configurada mientras el entorno no ha pasado L3 → el arranque falla.
6. Botón de parada activado → todas las escrituras quedan bloqueadas y las lecturas siguen funcionando.
7. Timeout después de enviar y luego un reintento → hay un solo parte en el simulador.
8. Doble clic en "Aprobar" → un solo envío.
9. Falta la credencial en el entorno → arranque con error claro y la credencial no aparece en los logs.
10. Los logs y las trazas de excepción no contienen la credencial (se busca el valor en la salida).
11. El repositorio no contiene la cadena de la clave que llegó por el chat (test de regresión).

## 6. Lo que necesito de ti

1. **Confirma** si esa clave existe en algún sistema real. Si existe, hay que **cambiarla ya** en el portal, porque ha pasado por el chat. Esa acción te corresponde a ti o a la tramitadora, no a mí.
2. **Comprueba** que no se ha subido a GitHub en ningún commit. Si se subió, hay que cambiar la clave y limpiar el historial. Las dos cosas son decisiones de un socio.
3. **Decide** si quieres registrar en DECISIONS.md el envío automático en algún supuesto. Hasta entonces, el diseño es con aprobación.
4. **Confirma** que la demo del 12/02/2027 usa solo el portal simulado (D-011: ningún dato real).

No he tocado el repositorio. Este documento es solo la propuesta.
