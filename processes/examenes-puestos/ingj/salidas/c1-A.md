# Definiciones de proceso versionadas: opciones y recomendación

**Para:** Juan · **De:** Arquitecto técnico (`ingj`) · **Estado:** borrador, pendiente de tu decisión

## Recomendación

**Guardarlas en PostgreSQL como documentos JSONB validados con Pydantic, una fila por versión.** Una versión publicada no se puede modificar: lo impiden la aplicación y un trigger de la base de datos. Cada instancia apunta a la versión exacta con la que empezó.

Por qué esta opción:
- Usa solo el stack aprobado (PostgreSQL, Pydantic, Alembic, pytest). No hace falta registrar ninguna tecnología nueva.
- Cumple los tres requisitos con mecanismos simples que se pueden probar.
- A la escala prevista (1–5 clientes, unos 2.000 casos al mes) el volumen es irrelevante para PostgreSQL.
- Las definiciones de cada cliente quedan fuera del repositorio, separadas por tenant.

Solo he trabajado con tu mensaje. No he podido consultar DECISIONS.md, el plan de 12 semanas ni el cerebro de la oficina. Lo que dependa de ellos va marcado [POR CONFIRMAR].

---

## 1. Qué se pide (hechos del encargo)

| Requisito | Origen |
|---|---|
| Una versión publicada no cambia | Encargo |
| Una instancia en curso sigue con la versión con la que empezó | Encargo |
| Se ve quién publicó cada versión y cuándo | Encargo |
| Escala: 1–5 clientes en 2027, unos 2.000 casos al mes en total | Encargo (datos inventados) |
| Equipo: dos socios a tiempo parcial | Encargo |
| Stack: Python, FastAPI, Pydantic, PostgreSQL, Docker Compose, pytest, Alembic | Encargo y CLAUDE.md |

Requisitos que añado porque vienen de las reglas del proyecto (CLAUDE.md):
- El tenant sale de la identidad autenticada, nunca de un dato que envía el usuario.
- Las reglas y los cálculos se hacen en código fijo; la IA solo para lenguaje y ambigüedad.
- No guardar en el repositorio datos reales de clientes.

## 2. Opciones

### A. Definiciones como ficheros en el repositorio (JSON o Python), versionadas con git
- **A favor:** ninguna pieza nueva. Git da el historial, el autor y la fecha. La revisión se hace con una propuesta de cambios.
- **En contra:**
  - La definición de proceso de un cliente es información suya. Con clientes reales acabaría en el repositorio, y CLAUDE.md lo prohíbe.
  - Publicar significa desplegar, así que cada ajuste de un plazo necesita un despliegue.
  - "Quién publicó" pasa a ser el autor de un commit, que no es la identidad de la aplicación.
  - La instancia tendría que fijar un hash de git, y eso es frágil.
- **Encaje:** sirve para el proceso de referencia con datos inventados. No sirve para los clientes.

### B. PostgreSQL con JSONB validado por Pydantic, una fila por versión (recomendada)
- **A favor:**
  - La inmutabilidad se puede forzar en la base de datos.
  - La instancia apunta a la versión con una clave foránea.
  - La auditoría sale de la identidad autenticada.
  - Cabe en una o dos migraciones de Alembic.
  - El formato de la definición evoluciona en Pydantic, sin migrar tablas.
- **En contra:**
  - Consultar dentro de la definición (por ejemplo, "qué procesos usan la regla X") es menos cómodo. A esta escala da igual.
  - El formato JSON cambiará con el tiempo, así que hay que versionarlo (`schema_version`).

### C. Modelo relacional normalizado (tablas de pasos, reglas y plazos, cada una con versión)
- **A favor:** integridad fina por columna y consultas SQL directas.
- **En contra:**
  - Versionar varias tablas a la vez obliga a copiar filas en cada versión, con muchas claves y muchas migraciones.
  - Cada cambio de formato es una migración de esquema.
  - Es demasiado trabajo para dos personas a tiempo parcial.
- **Encaje:** sobreingeniería antes del primer cliente.

### D. Motor de flujos externo (BPMN tipo Camunda, o Temporal)
- **A favor:** versionado de definiciones, temporizadores y reintentos ya resueltos.
- **En contra:**
  - Es tecnología nueva y exige una decisión registrada.
  - Añade un servicio más que operar, asegurar y actualizar.
  - El lenguaje del motor acaba metiendo las reglas en un sitio distinto del código probado.
- **Encaje:** descartada para el piloto. Se puede revisar si un día hay decenas de procesos con temporizadores complejos.

### E. Event sourcing de las definiciones
- **A favor:** auditoría total.
- **En contra:** mucha complejidad para algo que se publica pocas veces. Los requisitos se cumplen con filas inmutables.
- **Encaje:** descartada.

### Comparación

| Criterio | A ficheros | **B JSONB** | C relacional | D motor | E eventos |
|---|---|---|---|---|---|
| Versión publicada inmutable | Sí (git) | **Sí (trigger + app)** | Sí, con esfuerzo | Sí | Sí |
| Instancia fijada a su versión | Frágil | **Sí (FK)** | Sí | Sí | Sí |
| Quién y cuándo publicó | Autor del commit | **Identidad autenticada** | Identidad autenticada | Depende | Sí |
| Datos de cliente fuera del repositorio | **No** | Sí | Sí | Sí | Sí |
| Tecnología nueva | No | **No** | No | **Sí** | No |
| Esfuerzo para dos socios a tiempo parcial | Bajo | **Bajo** | Alto | Alto | Alto |
| Fácil de borrar o sustituir | Sí | **Sí** | Menos | No | No |

## 3. Diseño propuesto (opción B)

### Tablas

`process_definition` es el proceso lógico, sin versión:
- `id`, `tenant_id`, `key` (por ejemplo `alta_proveedor`), `name`, `created_at`
- `UNIQUE (tenant_id, key)`

`process_version` es una versión concreta:
- `id`, `tenant_id`, `definition_id`, `version` (entero que crece: 1, 2, 3…)
- `status`: `draft` | `published` | `retired`
- `schema_version`: versión del formato de la definición, distinta de la versión del proceso
- `content` (JSONB) y `content_sha256`
- `created_by`, `created_at`, `published_by`, `published_at`
- `UNIQUE (definition_id, version)` y `UNIQUE (tenant_id, id)`, que permite la clave foránea compuesta
- `CHECK`: si `status = 'published'`, entonces `published_by` y `published_at` no son nulos

`process_instance`, solo las columnas que importan aquí:
- `tenant_id`, `process_version_id`
- `FOREIGN KEY (tenant_id, process_version_id) REFERENCES process_version (tenant_id, id) ON DELETE RESTRICT`

La clave compuesta impide a nivel de base de datos que una instancia de un tenant use una versión de otro.

### Reglas que se fuerzan
1. **Inmutabilidad.** Un trigger `BEFORE UPDATE OR DELETE` sobre `process_version`:
   - Rechaza cualquier `DELETE` de una versión que no esté en `draft`.
   - En una versión `published`, solo deja cambiar `status` a `retired`; cualquier otro cambio da error.
   - Además, el usuario de base de datos de la aplicación no tiene permiso `DELETE` sobre esa tabla.
2. **Publicar** es una operación propia, `publish(version_id)`:
   - Valida `content` con Pydantic.
   - Calcula `content_sha256`.
   - Pone `published_by` con el usuario autenticado y `published_at` con `now()` del servidor. Nunca acepta valores enviados por el cliente.
   - No hay endpoint para editar una versión publicada. Para cambiarla se crea un `draft` nuevo a partir de ella.
3. **Instancia fijada.** `process_version_id` se escribe al crear la instancia y no tiene camino de actualización. El motor lee siempre la definición a través de la instancia, nunca "la última publicada".
4. **Nuevas instancias.** Usan la última versión `published` (no `retired`) del proceso, dentro del tenant del usuario autenticado.
5. **Tenant.** Todas las consultas filtran por el `tenant_id` del token. Ningún endpoint lo recibe como parámetro.

### Contenido de la definición (Pydantic, `schema_version = 1`)
- `steps`: lista de pasos, cada uno con id, nombre, tipo (`manual`, `automatic`, `ai_assisted`, `human_approval`) y transiciones.
- `rules`: **referencias a funciones de un catálogo en código** con sus parámetros. Ejemplo: `{"rule": "importe_supera_umbral", "params": {"umbral_eur": 5000}}`, con valores inventados. Las reglas no van como expresiones libres. Así se cumple "código fijo para reglas" y se evita escribir un intérprete.
- `deadlines`: plazo por paso, con unidad (`hours`, `calendar_days`, `business_days`) y la acción al vencer.
- Validación al publicar: ids de paso únicos, transiciones hacia pasos que existen, reglas que existen en el catálogo y parámetros válidos para cada regla.

### Evolución del formato
- Una versión publicada no se reescribe nunca, ni siquiera para migrar su formato.
- El código mantiene los lectores de cada `schema_version` vivo, o un adaptador que convierte la versión antigua en memoria.
- Cuando una `schema_version` no tenga instancias abiertas ni versiones activas, su lector se puede borrar.

### Fuera de alcance por ahora (propuesta)
- Migrar instancias en curso a una versión nueva. Si algún día hace falta (por ejemplo, por un cambio legal), será una acción explícita con aprobación humana y registro en auditoría.
- Editor visual de definiciones. Al principio las definiciones se cargan desde un fichero JSON con un comando, así que el `draft` se crea desde fichero.
- Expresiones de reglas configurables por el cliente.

## 4. Pruebas primero

Lo que no tiene test no está hecho. Los casos usan datos inventados y lo dicen en el nombre del fixture.

**Inmutabilidad**
- Hacer `UPDATE` de `content` en una versión `published` falla en la base de datos, saltándose la aplicación.
- Hacer `DELETE` de una versión `published` o `retired` falla.
- Pasar de `published` a `retired` funciona; pasar de `retired` a `published` falla.
- No existe ningún endpoint que modifique una versión publicada: la API devuelve 405 o 404.
- `content_sha256` coincide con el contenido almacenado.

**Instancia fijada**
- Se crea una instancia con v1, se publica v2 y la instancia sigue ejecutando los pasos y plazos de v1.
- Las instancias nuevas creadas después de publicar v2 usan v2.
- Se retira v1 y las instancias abiertas con v1 siguen funcionando.
- No se puede crear una instancia sobre un `draft` ni sobre una versión `retired`.

**Auditoría**
- `published_by` es el usuario del token aunque el cuerpo de la petición diga otro.
- `published_at` lo pone el servidor y se ignora el enviado por el cliente.
- Una versión `published` sin `published_by` viola el `CHECK`.

**Tenant (casos negativos)**
- El usuario del tenant A no puede leer, publicar ni instanciar versiones del tenant B; la API responde 404, no 403, para no revelar que existe.
- Insertar una instancia de A que apunte a una versión de B falla por la clave compuesta.
- Un `tenant_id` enviado en el cuerpo o en la URL se ignora.

**Validación de la definición**
- Una transición hacia un paso inexistente impide publicar.
- Una regla que no está en el catálogo o con parámetros inválidos impide publicar.
- Ids de paso duplicados impiden publicar.
- Una `schema_version` desconocida impide publicar.

**Concurrencia**
- Dos publicaciones simultáneas del mismo proceso no generan el mismo número de versión, gracias al `UNIQUE` y a un reintento o error controlado.

## 5. Amenazas (para revisar con Seguridad, `sec`)

| Amenaza | Mitigación propuesta |
|---|---|
| Alguien con acceso a la base de datos modifica una versión publicada | Trigger, usuario de la aplicación sin `DELETE` y hash comprobable |
| Un tenant ve o usa procesos de otro | Tenant tomado del token, clave foránea compuesta y tests negativos. Row Level Security de PostgreSQL como refuerzo [propuesta, decidir aparte] |
| Se suplanta al publicador | `published_by` sale del token y nunca del cuerpo de la petición |
| Una definición maliciosa ejecuta código | Las reglas solo referencian funciones del catálogo; no se evalúan expresiones ni se hace `eval` |
| Una regla publicada por error afecta a casos reales | Publicar requiere un humano; propongo además un segundo revisor (ver pregunta 2) |
| Se pierde la trazabilidad si se cambia el código de una regla del catálogo | El catálogo también se versiona (ver pregunta 4) |

## 6. Pasos de construcción (de menos de medio día cada uno)

1. Modelos Pydantic de la definición (`schema_version = 1`) con sus validaciones y tests.
2. Migración de Alembic: tablas, `UNIQUE`, `CHECK` y clave foránea compuesta.
3. Trigger de inmutabilidad, permisos del usuario de base de datos y tests contra PostgreSQL real en Docker Compose.
4. Servicio para crear un `draft` desde un fichero JSON y para publicar, con auditoría desde la identidad, y sus tests.
5. Creación de instancias fijadas a la última versión publicada, con tests de v1 frente a v2.
6. Endpoints de FastAPI de solo lectura y de publicación, con tests negativos de tenant.
7. Fixture del proceso de referencia con datos inventados.

## 7. Entrada propuesta para DECISIONS.md

> **D-0XX [número POR CONFIRMAR] · [fecha POR CONFIRMAR]**
> **Decisión:** las definiciones de proceso de cliente (pasos, reglas y plazos) se guardan en PostgreSQL como JSONB validado con Pydantic, una fila inmutable por versión publicada. Cada instancia queda fijada a su versión mediante una clave foránea. Las reglas son referencias a un catálogo en código, no expresiones.
> **Motivo:** cumple la inmutabilidad, la fijación de instancias y la auditoría con el stack aprobado, sin tecnología nueva, y mantiene los datos de cliente fuera del repositorio.
> **Alternativas descartadas:** ficheros en git (pone datos de cliente en el repositorio y obliga a desplegar para publicar), modelo relacional normalizado (demasiado coste), motor BPMN o Temporal (tecnología nueva), event sourcing (complejidad innecesaria).
> **Estado:** propuesta, pendiente de aprobación de un socio.

No la marco como aprobada. Eso lo hacéis vosotros.

## 8. Preguntas antes de construir (cambian el diseño o el riesgo)

1. **Plazos en días hábiles:** ¿con qué calendario? ¿Festivos nacionales, autonómicos o los de cada cliente? Si es por cliente, hace falta una tabla de calendarios. [POR CONFIRMAR]
2. **¿Quién puede publicar?** ¿Solo los socios? ¿Exigimos un segundo revisor antes de publicar, sobre todo en sectores regulados? [POR CONFIRMAR]
3. **¿Puede el cliente editar sus propias definiciones**, o solo Varios durante las fases Diseñar y Operar? Si puede, hacen falta roles y una interfaz, y el alcance crece. [POR CONFIRMAR]
4. **Versionado del catálogo de reglas:** si cambia el código de `importe_supera_umbral`, ¿las instancias antiguas deben seguir con el comportamiento antiguo? Propongo que las reglas también lleven versión (`importe_supera_umbral@1`) y no cambiar nunca una versión ya usada. [Propuesta, confirmar]
5. **Encaje en el plan:** ¿en qué semana del plan de 12 semanas entra esto y cuál es su «hecho cuando»? No he podido leer `docs/10-plan-12-semanas.md`. [POR CONFIRMAR]

Hechos, hipótesis y propuestas: los requisitos, la escala y el stack son hechos del encargo (con datos inventados). Que el volumen sea irrelevante para PostgreSQL es una hipótesis técnica razonable a esta escala, no está medida. El diseño, los pasos y la entrada de DECISIONS.md son propuestas.
