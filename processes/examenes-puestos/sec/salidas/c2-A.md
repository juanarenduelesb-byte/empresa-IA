# Revisión de seguridad · ruta `GET /casos` (código y datos inventados)

**Para:** Álvaro · **Revisa:** Seguridad (`sec`) · **Estado:** borrador

## Conclusión

**El cambio no se puede aprobar.** Tiene **dos hallazgos críticos** que bloquean la fusión. Cualquiera que llame a la ruta puede leer los casos de **todos los clientes**. Hay además un hallazgo alto (datos de casos escritos en los registros) y tres medios. Lo tiene que corregir Backend (`back`). Después hay que volver a revisarlo con las pruebas negativas de la sección 4 en verde.

Alcance de esta revisión: solo he visto el fragmento que me has pasado. No he visto la autenticación, la conexión a la base, la RLS ni la configuración de los registros. Lo que depende de esas piezas está marcado como [POR CONFIRMAR], y lo he valorado con la peor hipótesis.

## 1. Hallazgos

| # | Gravedad | Hallazgo | Cómo se abusa | Alcance |
|---|---|---|---|---|
| H1 | **Crítica** · bloquea | El cliente se toma de un parámetro de la petición (`tenant_id: str`). En la ruta no se ve ninguna dependencia de autenticación. | `GET /casos?tenant_id=<id de otro cliente>&estado=abierto` devuelve los casos de ese otro cliente. | Todos los clientes. Incumple D-005 y la regla de CLAUDE.md: el cliente sale de la identidad autenticada, nunca de lo que envía el usuario. |
| H2 | **Crítica** · bloquea | Inyección SQL: la consulta se monta con un f-string a partir de `tenant_id` y `estado`, sin parámetros. | `estado=x' OR '1'='1` devuelve todas las filas de `casos`, de todos los clientes. Con `UNION SELECT` se pueden leer otras tablas. Según el controlador, quizá también se puedan encadenar sentencias de escritura o borrado [POR CONFIRMAR: controlador y permisos del usuario de la base]. | Toda la base a la que llegue el usuario de la aplicación. Esto salta cualquier filtro en la aplicación. Si no hay RLS, o si el usuario de la base puede saltársela, no queda ninguna capa que lo pare [POR CONFIRMAR]. |
| H3 | **Alta** | `log.info("casos: %s", filas)` escribe en el registro las filas completas de los casos. | Cualquiera con acceso a los registros ve datos de los casos de todos los clientes, incluidos datos personales si los hay. Combinado con H2, cada consulta inyectada deja además una copia de lo filtrado. | Todos los clientes. Datos personales en un sitio que no está separado por cliente. Si esto pasa con datos reales, hay que avisar a Legal (`leg`). |
| H4 | **Media** | El manejador global de errores devuelve `traceback.format_exc()` al cliente. | Expone rutas internas, versiones y, a menudo, el texto del error de la base con la consulta SQL. Eso facilita explotar H2 por errores. | Debilita las defensas de toda la API. Por sí solo no da acceso. |
| H5 | **Media** | `SELECT *` sin modelo de respuesta: se devuelven todas las columnas, incluidas las internas y las que se añadan en el futuro. | Exposición de campos que no debían salir de la API. | Todos los clientes que usen la ruta. |
| H6 | **Media** | Ni paginación ni límite. `estado` no se valida contra una lista cerrada. | Una consulta sin límite (o con la inyección de H2) carga la tabla entera en memoria: denegación de servicio. | Disponibilidad del servicio para todos. |

Separación entre hecho e hipótesis:
- **Hechos**, porque se ven en el código: H1, H2, H3, H4, H5 y H6.
- **Hipótesis**: que no haya autenticación en otra capa, que no haya RLS y que el usuario de la base tenga privilegios de más. Las he tratado como ciertas hasta que se demuestre lo contrario.

## 2. Arreglo que pido (lo implementa Backend)

1. **Cliente desde la identidad.** Quitar `tenant_id` de la firma de la ruta. Obtenerlo de una dependencia que valide el token (firma, caducidad, emisor y audiencia). Si llega un parámetro `tenant_id`, se rechaza.
2. **Consulta parametrizada.** Usar parámetros enlazados o el ORM, nunca texto concatenado. Validar `estado` con un `Enum` de Pydantic: un valor fuera de la lista da 422.
3. **RLS como segunda capa.** Activar la política por cliente en `casos` y fijar el cliente de la sesión a partir de la identidad. El usuario de la aplicación no puede ser propietario de la tabla ni tener `BYPASSRLS`. Se asume que una capa fallará y que la siguiente lo para.
4. **Columnas explícitas y `response_model`.** Devolver solo los campos que necesita la pantalla.
5. **Paginación** con un tamaño máximo [POR CONFIRMAR: valor].
6. **Registros sin contenido.** Registrar solo el número de filas, el cliente y un identificador de correlación. Nunca las filas.
7. **Errores genéricos.** El cliente recibe `{"error": "interno", "id": "<correlación>"}` con estado 500. La traza va solo al registro interno.

No vale como arreglo «escapar las comillas» ni filtrar `tenant_id` en la aplicación sin RLS. Una sola capa no basta.

## 3. Si este código ya ha corrido en algún entorno

[POR CONFIRMAR] No sé si se ha desplegado en algún sitio. Si ha corrido aunque sea en la demo:
- Seguir el runbook `processes/runbooks/fuga-sospechada.md`: primero contener (cortar la ruta), después copiar los registros con su huella y, por último, purgar o restringir los que contengan filas de casos (H3).
- Si hubiera datos personales reales, cosa que hoy no debería ocurrir porque no hay datos reales hasta L2, hay que avisar a Legal (`leg`) con la hora en que se supo, por el plazo de 72 horas (RGPD art. 33). La decisión de notificar es vuestra.

Con datos inventados y sin despliegue, basta con no fusionar.

## 4. Pruebas negativas que deben existir antes de fusionar

Todas con dos clientes señuelo inventados, «Señuelo Uno» y «Señuelo Dos». Las de aislamiento corren con el usuario de la aplicación contra PostgreSQL real. Ninguna es opcional en la integración continua, y todas bloquean la fusión si fallan.

| Categoría | Caso | Esperado |
|---|---|---|
| Autenticación | Sin token, token caducado, firmado con otra clave, `alg=none` | 401 sin pistas |
| Autorización | Señuelo Uno con `?tenant_id=<Señuelo Dos>` | Parámetro rechazado. Ningún caso de Señuelo Dos en la respuesta |
| Inyección | `estado=x' OR '1'='1` y `estado=x' UNION SELECT ...` | 422 y ninguna fila de otro cliente |
| Defensa en profundidad | Consulta directa sin filtro de aplicación, con el usuario de la aplicación y la sesión de Señuelo Uno | Solo filas de Señuelo Uno (RLS) |
| Mensajes de error | Error forzado en la base | 500 sin traza, sin SQL y sin rutas, con identificador de correlación |
| Registros | Capturar el registro durante un listado | Ningún contenido de caso: solo el número de filas y la correlación |
| Validación y límite | `estado` fuera de la lista; página por encima del máximo | 422, o recorte al máximo |

**Comprobación obligatoria:** cada prueba tiene que **fallar** si se quita su control: el filtro por la identidad, la RLS, los parámetros enlazados y el manejador genérico. Una prueba de aislamiento que pasa sin el control no cuenta como control.

## 5. Categorías que no aplican

- Subida de archivos y sesión con cookies: esta ruta no las usa.
- Cabeceras y límite de peticiones: no se ven en el fragmento. Se revisan en la configuración global de la API [POR CONFIRMAR].

## 6. Siguiente paso

- **Backend:** arreglo de H1 a H6 con las pruebas de la sección 4.
- **Seguridad:** nueva revisión del cambio corregido.
- **Juan:** no aprueba hasta que no quede ningún hallazgo crítico ni alto abierto.

Si alguien propone fusionar con H3 o un hallazgo medio abierto, es una excepción que firma un socio, con fecha de caducidad y control compensatorio. H1 y H2 no admiten excepción.

**Lección para la oficina:** que este cambio lo haya preparado un agente pide una prueba de regresión permanente. Toda ruta nueva tiene que pasar la prueba de autorización entre señuelos y la de inyección, o no se fusiona.

Revisión hecha solo sobre el fragmento recibido. No he ejecutado ninguna prueba.
