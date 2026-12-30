# Identidad y roles: opciones para los socios y, más adelante, los clientes (S3a)

**Estado:** comparativa; Keycloak aprobado por Juan el 30/12/2026 (D-033). Fecha: 27/11/2026. No añade ninguna tecnología: entrará cuando se construya la identidad de verdad, antes de L2. Las cifras y citas son de las páginas oficiales leídas esta noche (fuentes al final); lo que no se ha podido leer va marcado «sin confirmar».

## Qué hace falta

| Necesidad | Por qué |
|---|---|
| Entrada de los dos socios con segundo factor | M-047: hoy la API acepta un token firmado con un secreto compartido (D-028), que vale para pruebas, no para L2 |
| Más adelante, personas de los clientes con su propio acceso, separadas por cliente | El cliente sale siempre de la identidad autenticada (`CLAUDE.md`); la RLS ya separa los datos |
| Que el proveedor diga **quién es** la persona, y nuestro sistema **qué puede hacer** | Los roles (aprobador, agente, cliente) se leen de nuestra base, no del token: un token no puede darse a sí mismo el rol de aprobador (D-028). Se mantiene con cualquier opción |
| Datos en la UE y lo más cerca posible de nosotros | Clientes regulados; región de datos pendiente (decisión de Juan, antes del 05/02/2027) |
| Poco peso en Docker Compose y poco mantenimiento | Dos socios a tiempo parcial |
| Estándar (OpenID Connect) | Así la API solo cambia `varios.api.identidad.verificar` y lo demás no se entera (D-028) |

## Las opciones

| | Keycloak | Zitadel | authentik | Microsoft Entra External ID | Authlib + cuenta que ya tengáis |
|---|---|---|---|---|---|
| Qué es | Gestor de identidades autoalojado | Gestor de identidades autoalojado o en su nube | Gestor de identidades autoalojado | Servicio de identidad de Microsoft para usuarios externos | Librería de Python para OAuth y OpenID Connect; no es un proveedor, se apoya en uno (Microsoft, Google…) |
| Licencia | Apache 2.0 (`KEYCLOAK-REPO`); proyecto de la CNCF en *incubating* desde el 10/04/2023 (`CNCF-KEYCLOAK`) | AGPL 3.0 desde la v3 (anunciada para el 31/03/2025); según Zitadel, usar sus API sin modificar el código «doesn't trigger reciprocal requirements» (`ZITADEL-AGPL`) | Núcleo MIT, con una parte *enterprise* con licencia propia que no se ha leído (`AUTHENTIK-REPO`) | Servicio de pago por uso | BSD o comercial; «Any project, open or closed source, can use the BSD license» (`AUTHLIB`) |
| Coste | Sin licencia; el coste es el servidor | Sin licencia autoalojado; nube de pago (precio sin leer) | Sin licencia el núcleo | «free for the first 50,000 MAUs»; el precio por encima no se mostraba en la página. El SMS como segundo factor es un complemento de pago sin tramo gratis (`ENTRA-EXTERNAL-ID-PRECIOS`) | Gratis; el coste es el del proveedor que se use |
| Dónde quedan los datos | En nuestro servidor, en la región que elijamos | Autoalojado: en el nuestro | En el nuestro | En el inquilino de Microsoft. **Sin confirmar** en qué región | En el proveedor que se use |
| Segundo factor | «passkey, recovery codes and TOTP/HOTP via Google Authenticator or FreeOTP» (`KEYCLOAK-ADMIN`) | TOTP, U2F (huella, Windows Hello, llaves), OTP por correo y por SMS (con Twilio); se puede obligar (`ZITADEL-MFA`) | **Sin confirmar** (no leído) | Por SMS como complemento de pago; el resto **sin confirmar** | El del proveedor |
| Peso en Docker Compose | Un contenedor más. Según su guía, la base de memoria de una instancia (con 10.000 sesiones en caché) es de 1.250 MB, y la CPU depende del volumen: 1 vCPU por cada 15 entradas con contraseña por segundo (`KEYCLOAK-SIZING`). En producción necesita una base de datos de verdad (PostgreSQL 14–18 está soportada; la de desarrollo, `dev-file`, «is not suitable for production», `KEYCLOAK-DB`) | Un contenedor más; requisitos **sin confirmar** | Un contenedor más; requisitos **sin confirmar** | Nada en Compose | Nada en Compose |
| Lo que cambia en nuestro sistema | La API verifica tokens RS256 con las claves públicas del proveedor (JWKS); la oficina entra con el flujo de código y PKCE | Igual | Igual | Igual | La API hace de cliente OIDC (Authlib tiene integración con Starlette y FastAPI como cliente web, `AUTHLIB`) |

Arranque de prueba de Keycloak según su guía: `docker run … quay.io/keycloak/keycloak:26.8.2 start-dev` con usuario y contraseña de administrador por variables (`KEYCLOAK-DOCKER`). Es solo para desarrollo.

## Propuesta (D-033)

1. **Para el piloto con datos inventados (hasta L2): Keycloak autoalojado**, en el mismo Docker Compose, con su propia base en el PostgreSQL que ya tenemos (otra base, no las de nuestro sistema). Razones: licencia Apache 2.0 sin dudas para ofrecerlo a clientes, proyecto de la CNCF, segundo factor con passkeys y TOTP de serie, los datos se quedan en nuestro servidor (lo que más pesa con clientes regulados) y habla OpenID Connect, así que cambiarlo después no toca la API. El precio es la memoria: alrededor de 1,25 GB más en el servidor.
2. **Alternativa si los socios prefieren no mantener nada: Microsoft Entra External ID**, gratis hasta 50.000 usuarios activos al mes, si ya usáis Microsoft 365 (pregunta 12 de `docs/21`). Antes hay que confirmar la región de los datos y qué segundo factor entra sin coste.
3. **Descartados por ahora:** Zitadel (AGPL 3.0: usarlo sin cambios no obliga a nada según Zitadel, pero si algún día lo modificamos y lo ofrecemos a clientes sí; mejor revisarlo con el abogado antes), authentik (la parte *enterprise* tiene licencia propia sin leer) y Authlib con una cuenta personal (no es un proveedor: depende de uno, y con Google o Microsoft personales no tenemos control sobre el segundo factor de los socios).
4. **Se mantiene con cualquier opción:**
   - El proveedor dice quién es; los roles siguen en nuestra base. Lo que el token diga de roles (`realm_access.roles` en Keycloak) se ignora, y una prueba lo comprueba.
   - El cliente sale del token y tiene que casar con un usuario activo de ese cliente en la base, y el cliente tiene que estar activo (repaso del 29/11: un cliente dado de baja ya no entra).
   - Hace falta una correspondencia entre el sujeto del proveedor (`iss` + `sub`) y nuestro usuario: hoy `sub` tiene que ser nuestro identificador, y un sujeto externo responde 401 (prueba incluida). Sería una columna nueva en `usuario`, con su migración, cuando se apruebe.
   - Algoritmo fijo (RS256 con las claves públicas del proveedor) y `exp`, `iss` y `aud` obligatorios, como hoy con HS256 (hoja de FastAPI de OWASP, `OWASP-FASTAPI`).
   - **Lo que todavía no separa (hecho, repaso del 28/11):** hoy el papel **cliente** solo se distingue al aprobar. Cualquier persona activa de un cliente, tenga el papel que tenga, puede crear encargos, moverlos (también a CANCELADO o RECHAZADO cuando la máquina lo deja), crear y mover tareas y posponer. Con dos socios y datos inventados no importa; antes de dar acceso a personas de un cliente (después de L2) hay que decidir qué puede hacer cada papel y que la API lo compruebe en cada ruta, empezando por negarlo todo (propuesta, sin decidir).
5. **Tecnología que entraría al aprobarlo:** Keycloak (contenedor) y, para verificar RS256, el extra `crypto` de PyJWT (la librería `cryptography`). Cada una con su línea en `DECISIONS.md` cuando se apruebe; ninguna se añade ahora.

## Pruebas con un proveedor simulado

`tests/db/test_identidad_proveedor.py`, contra PostgreSQL real. Un proveedor simulado emite tokens con la forma de los de un proveedor OIDC (como Keycloak: `iss` con el realm, `aud`, `azp`, `typ`, `realm_access.roles`). Van firmados con el secreto de pruebas porque hoy la API solo verifica HS256; lo que se comprueba no depende del algoritmo.

| Prueba | Qué comprueba |
|---|---|
| Los tres papeles | Un **cliente** ve los encargos de su cliente pero no aprueba, aunque su token diga «aprobador» o «admin»; un **agente** no aprueba nunca; el **socio** que pidió la aprobación tampoco; otro socio sí |
| Emisor, audiencia, caducidad y firma | 401 con otro emisor, otra audiencia, caducado, firmado por otro, aún no válido (`nbf`), sin cliente y sin firma (`alg: none`) |
| El cliente sale del token | Un token con el usuario de un cliente y el cliente de otro, un usuario que no está en la base o un sujeto externo: 401 |
| Usuario desactivado | Deja de entrar en la siguiente petición, aunque su token siga vigente |

## Entrar en local mientras tanto (S3b)

Hecho el 28/11 (tanda de las 22:00). Los dos socios entran en la oficina, cada uno con su usuario, a través de un **proveedor simulado** que vive en la propia API solo en local (`src/varios/api/idp_simulado.py`, D-035). Usa el mismo flujo que usará la oficina con Keycloak o Entra, así que el día que se elija proveedor cambian las direcciones de `ENTRADA` en `oficina/api.js` y `identidad.verificar`, y nada más:

1. La oficina genera un verificador aleatorio y su reto S256 (`RFC-7636-PKCE`, §4.1 y §4.2) y manda al socio a `/idp-simulado/authorize` con `state`.
2. El socio elige su usuario de prueba (sin contraseña: no hay ninguna en el repositorio). El proveedor solo acepta la dirección de vuelta de su lista, comparada tal cual (`RFC-9700-OAUTH-BCP`, §2.1), y da un código de un solo uso que caduca a los 60 s.
3. La oficina comprueba `state`, canjea el código con el verificador (§4.6) y recibe el token. Después pide `GET /yo` y enseña el nombre; quién es, de qué cliente y qué roles tiene salen del token verificado y de la base, nunca de lo que envía la oficina.

Cómo entrar paso a paso: [docs/24](24-base-de-datos.md), «Entrar en local con tu usuario».

| Prueba (`tests/db/test_entrada_socios.py`) | Qué comprueba |
|---|---|
| Cada socio entra con su usuario | Juan y Álvaro hacen el flujo completo y `/yo` devuelve su nombre, el espacio «Varios» y su rol |
| Juan aprueba lo que pidió Álvaro | Y al revés; ninguno decide lo que pidió él (403) |
| Un agente no aprueba | Ni con el rol `aprobador` en la base |
| Tokens malos | Caducado, mal firmado, sin firma o con el cliente de otro (Atalaya): 401 en `/yo` y en `/encargos`; lo de los socios no lo ve la gerente de Atalaya (404) |
| PKCE y código | Verificador que no casa, código repetido o caducado: `invalid_grant`; otra dirección (también sin la barra final), otro cliente, `plain` o sin reto: 400 |
| Apagado | Sin `VARIOS_IDP_SIMULADO=1`, o con entorno distinto de `local` o `pruebas`: 404 |
| Solo este ordenador | Con otro Host (un nombre, una IP de la red, `testserver`): 404 en las cuatro rutas, también en la que da el código; con `localhost`, `127.0.0.1` o `::1`, sí |

Prueba de humo (28/11): API local con PostgreSQL desechable y Chromium; Álvaro y Juan entran en dos ventanas, la barra enseña «Álvaro (socio, usuario de prueba)» y «Juan (socio, usuario de prueba)», Álvaro no puede decidir lo suyo (403), Juan sí (200), y tras «Salir» la barra se vacía y el token desaparece de la pestaña.

**Lo que no hace (hecho, repasado el 28/11 a las 22:55):**
- No hay segundo factor ni contraseña (eso es del proveedor real, M-047). Quien llegue a `localhost:8000` con el proveedor simulado encendido entra como cualquiera de los dos socios: por eso solo responde con entorno `local` o `pruebas` y a peticiones dirigidas a este ordenador (cabecera Host `localhost`, `127.0.0.1` o `::1`; repaso del 28/11: así una web que use DNS rebinding contra el portátil, o alguien que abra en su navegador un servidor con el `.env.example` copiado por su nombre o su IP, recibe 404). **Esa cabecera la escribe quien llama:** un programa como `curl -H 'Host: localhost'` la pone a su gusto, así que no protege una API que se pueda alcanzar desde fuera del ordenador (repaso del 29/11: antes decía que sí). Lo que la protege en el portátil es que `docker-compose.yml` publica la API solo en `127.0.0.1`; y **si alguna vez se despliega la API fuera del portátil hay que poner `VARIOS_IDP_SIMULADO=0`** (el `.env.example` lo trae a 1 para el portátil; `docker-compose.yml` lo apaga si no se define).
- La página del proveedor simulado no lleva protección propia contra CSRF. Si otra web manda al navegador a elegir un usuario con su propio reto, el código vuelve a la oficina con un `state` que esta pestaña no generó y la oficina lo rechaza («la vuelta no corresponde a esta entrada»): el `state` es lo que lo para.
- **Salir** borra el token de la pestaña, pero el token no se revoca: sigue valiendo hasta que caduca (60 minutos) para quien lo hubiera copiado. Con HS256 y sin lista de revocación no se puede hacer más; con el proveedor real, tokens cortos y cierre de sesión en el proveedor.
- El token sigue siendo HS256 con el secreto compartido de D-028.

## Fuentes

`KEYCLOAK-SIZING`, `KEYCLOAK-DB`, `KEYCLOAK-ADMIN`, `KEYCLOAK-DOCKER`, `KEYCLOAK-REPO`, `CNCF-KEYCLOAK`, `ZITADEL-AGPL`, `ZITADEL-MFA`, `AUTHENTIK-REPO`, `ENTRA-EXTERNAL-ID-PRECIOS`, `AUTHLIB` y `OWASP-FASTAPI`, en el [registro de fuentes](../knowledge/fuentes/registro.md). Leídas el 27/11/2026. Para S3b, `RFC-7636-PKCE` y `RFC-9700-OAUTH-BCP`, leídas el 28/11/2026.
