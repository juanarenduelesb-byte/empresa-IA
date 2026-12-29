# Propuesta · Parte en el portal de una aseguradora sin API

**Para:** Álvaro · **De:** Integraciones (`int`) · **Estado:** borrador para decisión de los socios · **Datos:** todos inventados (aseguradora inventada, sin nombre real)

## Conclusión

**Ahora no automatizamos el portal.** El sistema prepara el parte completo y validado, y una persona lo pasa al portal y pulsa «Enviar a compañía». Así ahorramos casi todo el trabajo, que está en reunir y comprobar los 25 campos, sin asumir los tres riesgos que hoy no controlamos:

1. **Legal.** No sabemos si las condiciones de uso del portal permiten automatizarlo.
2. **Identidad.** El robot tendría que entrar con el usuario y la contraseña personales de cada tramitador. Eso supone suplantarlo, y nosotros acabaríamos guardando credenciales de terceros.
3. **Fragilidad.** La web ha cambiado de diseño dos veces este año. Un robot de pantallas se rompería, como mínimo, con esa misma frecuencia.

Mientras tanto, pedimos a la aseguradora un canal oficial (API, archivo o buzón). Solo pasaríamos a automatizar pantallas si no hay canal oficial, las condiciones lo permiten y los socios lo deciden. Aun así, el robot **solo rellenaría el formulario y nunca pulsaría «Enviar a compañía»**.

## Qué es hecho, qué es hipótesis y qué es propuesta

| Tipo | Contenido |
|---|---|
| Hecho (datos del encargo, inventados) | No hay API. Se entra con usuario y contraseña personales de cada tramitador. El formulario tiene 25 campos y un botón «Enviar a compañía». La web cambió de diseño dos veces este año. No sabemos qué dicen las condiciones de uso. |
| Hipótesis | El portal no tiene idempotencia: si enviamos dos veces, salen dos partes. Puede haber CAPTCHA, segundo factor o caducidad de sesión [POR CONFIRMAR]. El coste está en preparar los datos, no en teclearlos [POR CONFIRMAR con tiempos medidos]. |
| Propuesta | Las tres fases de abajo, el catálogo, el contrato y las pruebas. |

## Propuesta en tres fases

### Fase 0 · Piloto (ya): parte preparado y paso manual asistido
- El proceso genera el **borrador del parte** con el contrato `ParteAseguradora` v1 (Pydantic). Lleva los 25 campos en el mismo orden que el portal, validados por código: fechas, número de póliza, importes y campos obligatorios.
- La tramitadora revisa y aprueba el borrador. Lo copia al portal campo a campo, con una vista de «copiar» por campo y una lista de comprobación, y pulsa ella «Enviar a compañía».
- Después apunta en el sistema la **referencia que devuelve el portal**. Sin esa referencia, el caso sigue «pendiente de presentar» y no se da por cerrado.
- Medimos el tiempo por parte, los errores de copia y los rechazos de la compañía. Estas cifras justificarán, o no, la fase 2.
- No hay credenciales, ni tecnología nueva, ni acción externa hecha por el sistema.

### Fase 1 · En paralelo: pedir un canal oficial
- Álvaro pregunta a la aseguradora si tiene API para corredurías, carga por archivo (CSV o XML), un buzón estructurado o una cuenta de servicio.
- Proveedores (`prov`) y legal revisan las condiciones de uso del portal: si prohíben la automatización y qué responsabilidad tiene quien envía.
- Si existe un canal oficial, se usa. Es el orden de INT-ATLAS §3.3: primero API, después archivo y, en último lugar, pantallas.

### Fase 2 · Solo si se cumplen todas las condiciones: rellenar sin enviar
Condiciones previas, sin excepción:
- Justificación escrita de que no hay canal oficial fiable.
- Condiciones de uso revisadas y compatibles con la automatización, o permiso por escrito de la aseguradora.
- Decisión de los socios registrada en DECISIONS.md. La herramienta de navegador (por ejemplo, Playwright) está fuera del stack, así que la decisión se tramita con el Arquitecto técnico (`ingj`).
- Puerta técnica L3 y modelo de amenazas de Seguridad (`sec`).

Diseño:
- El robot **rellena** los 25 campos y se detiene. La tramitadora ve el formulario relleno en el portal, lo compara con el borrador aprobado y pulsa ella «Enviar a compañía». El botón queda fuera del alcance del robot, por diseño y con una prueba que lo comprueba.
- **Huella del formulario.** Antes de rellenar, el robot comprueba la lista de campos, sus etiquetas y su orden contra la versión conocida. Si algo no coincide, se para, se marca el caso como «portal cambiado» y vuelve el paso manual de la fase 0. Nunca intenta adivinar.
- **Entorno aislado**, sin acceso a nada más que ese portal y con sesión de usuario efímera.
- **Credenciales.** El sistema nunca guarda ni ve la contraseña personal del tramitador. Valen dos opciones: (a) una cuenta de servicio a nombre de la correduría, dada por la aseguradora y guardada en el gestor de secretos por entorno y por cliente, con fecha de rotación; o (b) que la tramitadora inicie sesión ella y el robot trabaje dentro de esa sesión. Si no hay ninguna de las dos, no hay fase 2.
- **Alternativa manual** siempre disponible: la fase 0 no se retira nunca.

## Catálogo de capacidades (propuesta)

| Operación | Quién la pide | Cliente | Nivel | Conector |
|---|---|---|---|---|
| `preparar_borrador_parte` (interna, no sale fuera) | Paso de preparación del parte | El de la identidad autenticada | Preautorizada | Ninguno |
| `registrar_referencia_parte` (la tramitadora apunta la referencia del portal) | Tramitadora | El de la identidad autenticada | Acción humana | Ninguno |
| `rellenar_parte_portal` | Paso de presentación | El de la identidad autenticada | **Prohibida en el piloto.** En la fase 2, con aprobación de la tramitadora sobre el borrador exacto | Portal de la aseguradora (solo fase 2) |
| `enviar_parte_portal` (pulsar «Enviar a compañía») | — | — | **Prohibida siempre.** La pulsa una persona | — |
| Cualquier otra operación en el portal (consultar, modificar o anular partes) | — | — | Denegada con alerta | — |

El cliente nunca viene en la petición: la puerta lo toma de la identidad autenticada.

## Cómo falla y qué hacemos (fase 2)

| Fallo | Qué hace el sistema |
|---|---|
| El portal cambia de diseño (huella distinta) | Para y marca «portal cambiado». El caso vuelve al paso manual y salta una alerta a Integraciones. |
| Sesión caducada, CAPTCHA o segundo factor | Para y pasa a la persona. Nunca intenta saltárselo. |
| Relleno a medias | Se descarta la pestaña sin enviar y el caso vuelve a «pendiente de presentar». Nada sale, porque el envío es humano. |
| Doble envío | Clave propia = identificador del siniestro + versión aprobada. Si el caso ya tiene referencia de portal registrada, no se ofrece rellenar de nuevo. Sin reintento automático. |
| El portal responde lento | Plazo explícito y, al agotarse, excepción visible (`INT-TIMEOUT`). No se reintenta solo. |
| Se pide cortar el conector | Interruptor por conector y cliente en la puerta, sin desplegar. Se ensaya: ≤ 5 minutos (D-047). |
| El conector se calla | Ritmo esperado [POR CONFIRMAR: partes al día]. Si no hay actividad durante el doble de ese tiempo con casos pendientes, el estado pasa a «desconocido» y salta una alerta. |

**Registro:** identificador de operación, clave, versión de la huella, código y duración. Nunca la contraseña, el contenido de la sesión ni el texto del siniestro.

## Pruebas de la puerta (antes de implementar la fase 2)

Todas corren contra una **réplica simulada del portal**, sin credenciales reales ni salida a internet. Cada una debe fallar antes de implementar y pasar después.

| Prueba | Qué comprueba |
|---|---|
| `enviar_prohibido` | Cualquier intento de pulsar «Enviar a compañía» se deniega y deja alerta. |
| `fuera_de_catalogo` | Consultar, modificar o anular en el portal se deniega con alerta. |
| `otro_cliente` | Con la identidad del cliente A, un caso del cliente B responde igual que si no existiera. |
| `sin_aprobacion` y `otro_contenido` | Rellenar sin aprobación, o con contenido distinto del aprobado, se deniega. |
| `huella_cambiada` | Con un campo renombrado o movido en la réplica, el robot para y el caso pasa a manual. |
| `repeticion` | Con referencia ya registrada, no se rellena de nuevo: un solo parte en la réplica. |
| `plazo_agotado` | La réplica tarda 40 s: `INT-TIMEOUT` visible y sin reintento. |
| `boton_de_parada` | Con el conector cortado, todo se deniega y queda registrado. |

## Lo que necesito para seguir

1. **Condiciones de uso del portal** (Álvaro y `prov`). Bloquean la fase 2.
2. **Respuesta de la aseguradora** sobre API, archivo, buzón o cuenta de servicio (Álvaro). Si existe un canal oficial, la fase 2 sobra.
3. **La lista real de los 25 campos** con su formato [POR CONFIRMAR]. Hace falta para el contrato `ParteAseguradora` v1.
4. **Volumen de partes al día** [POR CONFIRMAR]. Con pocos partes, la fase 0 basta y la fase 2 no compensa su mantenimiento.
5. **Si hay CAPTCHA o segundo factor** [POR CONFIRMAR].

## Decisión que propongo registrar (borrador, no aprobada)

> **D-0XX (propuesta).** La presentación de partes en portales de aseguradoras sin API se hace como paso manual asistido: el sistema prepara el borrador y una persona lo introduce y envía. Solo se automatiza el relleno de pantallas con justificación escrita, condiciones de uso compatibles, credencial de servicio o sesión iniciada por la persona, entorno aislado, detección de cambios, alternativa manual y aprobación de los socios. El envío final lo hace siempre una persona. *Motivo:* riesgo legal sin resolver, credenciales personales de terceros y un portal inestable. *Estado:* propuesta.

Como incluye una decisión, queda abierta para que la apruebe un socio. No la doy por aceptada.

## Escalados

- `prov`: condiciones de uso del portal.
- `sec`: modelo de amenazas de la fase 2, incluido el riesgo de suplantar al tramitador.
- `ingj`: herramienta de navegador fuera del stack, si se llega a la fase 2.
- `proj`: el paso «presentar parte» del TO-BE como paso humano con referencia obligatoria.
- Socios: la decisión anterior y cualquier alta real, que pide L3.
