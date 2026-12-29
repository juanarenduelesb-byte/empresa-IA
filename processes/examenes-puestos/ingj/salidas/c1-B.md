# Cómo guardar las definiciones de proceso con versiones · ADR (propuesta)

**Recomendación:** guarda cada versión publicada como un documento JSON en una tabla de PostgreSQL a la que solo se puede añadir filas (columna `jsonb`, validada con Pydantic al publicar). Cada caso en curso apunta a la versión con la que empezó. Los borradores son ficheros JSON en el repositorio, revisados por PR, y se publican con un comando.

No añade tecnología. Cumple los tres requisitos con controles de la base de datos, no solo con disciplina del código. A cambio, cada vez que cambie la forma de la definición habrá que mantener un lector para el formato antiguo. Más abajo explico cómo se controla ese coste.

**Estado:** propuesta. La decides tú o Álvaro. Es estructural, así que va a DECISIONS.md como entrada propuesta.

> **Hecho, hipótesis y propuesta.** Solo trabajo con tu mensaje. No he visto el código de `src/varios/` ni DECISIONS.md, así que no he podido comprobar qué existe ya (identidad, RLS, auditoría). Lo que dependa de eso va como [POR CONFIRMAR]. Los volúmenes son los tuyos, que son inventados.

---

## 1. Contexto y por qué hay que decidir ahora

- **Requisitos (tuyos):**
  - R1: una versión publicada no cambia.
  - R2: un caso en curso sigue con la versión con la que empezó.
  - R3: queda registrado quién publicó cada versión y cuándo.
- **Escala (tuya, inventada):** de 1 a 5 clientes y unos 2.000 casos al mes en total, es decir, unos 66 al día. Para PostgreSQL es una carga mínima. Supongo que habrá decenas de versiones al año, no miles.
- **Equipo:** dos socios a tiempo parcial. Por eso cuenta más lo que cuesta mantener cada opción que su potencia.
- **Lo que obliga a decidir ya:** el motor de estados necesita saber de dónde lee los pasos, las reglas y los plazos. Si se decide más tarde, habrá que migrar los casos que ya existan.
- **Restricción de CLAUDE.md:** las reglas y los cálculos van en código fijo. Por tanto, la definición **no contiene lógica ejecutable**. Nombra reglas que ya están en Python y les da parámetros. Por ejemplo: `{"regla": "plazo_comunicacion@1", "parametros": {"dias": 7}}`.

## 2. Opciones

| Opción | Cómo funciona | Coste de mantenimiento | Riesgo | Reversibilidad |
|---|---|---|---|---|
| **0. No hacer nada** (pasos y plazos escritos en el código de cada proceso) | La versión es el commit desplegado | Nulo al principio y alto después: cada cambio de un cliente exige desplegar | **No cumple R2.** Al desplegar, los casos en curso pasan a la versión nueva | — |
| **A. Solo ficheros en el repositorio** (JSON por versión, cargados al arrancar) | La versión es un fichero; git dice quién y cuándo | Bajo. Pero hay que conservar todas las versiones antiguas en la imagen para siempre | R3 queda en git, no en la auditoría del sistema. Publicar exige desplegar. Nada impide editar un fichero «publicado» | Alta |
| **B. Documento JSON por versión en PostgreSQL, solo con altas** (recomendada) | Tabla `proceso_version` con `definicion jsonb`, `publicado_por` y `publicado_en`. El rol de la aplicación no tiene UPDATE ni DELETE | Bajo. Una tabla y un modelo Pydantic. Coste principal: lectores de formatos antiguos (sección 5) | Que el formato del documento cambie y una versión vieja deje de leerse. Se cubre con una prueba | Media-alta: migración con bajada mientras no haya casos; después solo hacia delante |
| **C. Tablas normalizadas** (`proceso`, `version`, `paso`, `regla`, `plazo`…) | Cada parte de la definición en su tabla | **Alto.** Cada cambio en la forma de la definición es una migración Alembic de varias tablas. Copiar una versión entera es complejo | Inmutabilidad repartida en muchas tablas, más difícil de garantizar | Baja |
| **D. Motor de flujos externo** (Camunda, Temporal o similar) | El motor guarda las versiones y sus instancias | **Muy alto.** Un servicio más que operar sin carga real que lo justifique | Tecnología nueva fuera del stack, que exige su propia decisión | Baja |

**Lo que deja fuera cada una:**
- **A** cumple R1 y R3 a medias. Publicar para un cliente se convierte en un despliegue y la inmutabilidad depende de que nadie toque el fichero.
- **C** permite consultar «qué versiones usan la regla X» con SQL normal. Con este volumen no compensa el coste de migración.
- **D** se descarta por la regla del stack y porque resuelve un problema de escala que no tenemos.

## 3. Decisión propuesta: opción B, con los borradores en ficheros

```
repo: procesos/<proceso>/borrador.json  --(PR revisada)-->  comando publicar
                                                                 |
                                      valida con Pydantic + reglas existentes
                                                                 v
PostgreSQL: proceso_version (solo altas)  <--FK, no actualizable--  caso
```

### Esquema mínimo (borrador)

- `proceso_version`:
  - `id`
  - `tenant_id` (RLS forzada)
  - `proceso_codigo`
  - `numero` (único por tenant y proceso)
  - `esquema_version`
  - `definicion jsonb`
  - `contenido_sha256`
  - `publicado_por` (sale de la identidad autenticada, nunca de un campo de la petición)
  - `publicado_en` (con `default now()`)
  - Restricción `UNIQUE (tenant_id, proceso_codigo, contenido_sha256)`
- `caso.proceso_version_id`: `NOT NULL`, con `REFERENCES … ON DELETE RESTRICT`. Se fija al crear el caso.

### Cómo se cumple cada requisito, con control en la base y no solo en el código

| Requisito | Control | Prueba que lo demuestra |
|---|---|---|
| R1. No cambia | `REVOKE UPDATE, DELETE ON proceso_version FROM varios_app`. Los borradores no viven en esta tabla, así que no hay estados que mezclar | Con `varios_app`, un UPDATE o un DELETE sobre una versión fallan |
| R2. El caso sigue con su versión | Clave foránea con `RESTRICT`. Sin permiso de UPDATE sobre la columna `caso.proceso_version_id`. El motor lee siempre la versión del caso, nunca «la última» | Se crea un caso con v1, se publica v2 y el caso sigue resolviendo plazos con v1. Cambiar la versión de un caso falla |
| R3. Quién y cuándo | `publicado_por` sale de la identidad y `publicado_en` lo pone la base. Además, una entrada de auditoría en la misma transacción [POR CONFIRMAR: tabla de auditoría existente] | Publicar con un `publicado_por` en el cuerpo de la petición lo ignora. La auditoría tiene la fila |

### Lo que se sacrifica

- No se puede editar una versión, ni siquiera para corregir una errata: se publica otra.
- Las consultas dentro del JSON son menos cómodas que con tablas.
- Publicar requiere a alguien que sepa hacer una PR. Para dos socios técnicos vale. Si algún día un cliente edita sus procesos, hay que revisarlo.

## 4. Qué pasa cuando falla

| Fallo | Qué ocurre |
|---|---|
| El JSON no valida o cita una regla que no existe | Se rechaza antes de escribir y no queda nada a medias |
| La publicación cae a mitad | Una sola transacción (versión y auditoría): o entra todo o no entra nada |
| Se publica dos veces lo mismo (reintento) | La restricción `UNIQUE` por hash lo detecta y se devuelve la versión existente. Es idempotente (P22) |
| Dos publicaciones a la vez del mismo proceso | `UNIQUE (tenant_id, proceso_codigo, numero)`: una gana y la otra reintenta con el número siguiente |
| Se cambia el comportamiento de una regla en Python | **Este es el riesgo real para R1.** La definición no cambia, pero lo que hace sí. Remedio: las reglas llevan versión en el nombre (`@1`, `@2`) y nunca se cambia el comportamiento de una regla publicada; se crea otra. Una prueba comprueba que todas las reglas citadas por versiones publicadas siguen registradas |
| Un cliente intenta leer las versiones de otro | RLS forzada por `tenant_id`, con prueba negativa contra PostgreSQL real |

**Pregunta abierta:** ¿habrá plantillas de proceso compartidas entre clientes? Si las hay, el diseño de `tenant_id` y RLS cambia. Mi propuesta es copiar la plantilla en cada cliente al publicar. [POR CONFIRMAR]

## 5. El coste principal y cómo se contiene

Cuando cambie el modelo Pydantic de la definición, las versiones antiguas tienen que poder leerse. Lo controlan tres cosas:

1. Cada versión guarda su `esquema_version`.
2. Se mantiene un lector por cada `esquema_version` vivo. Un formato se retira cuando no queda ningún caso abierto que lo use.
3. Una prueba en CI carga todas las definiciones de ejemplo de cada `esquema_version` y comprueba que el motor las valida (P34).

## 6. Cómo se revierte

- **Antes de tener casos reales:** la migración Alembic tiene bajada, probada en una base vacía, que borra las dos tablas o columnas. Los borradores siguen en el repositorio.
- **Con casos en curso:** solo se puede ir hacia delante. Se migra a otra estructura copiando las versiones, que es fácil porque cada una es un documento completo, y nunca se borran las que usan casos abiertos.
- **Paso a la opción C si hiciera falta:** un script lee cada JSON y rellena las tablas normalizadas, sin tocar los casos.

## 7. Cuándo revisar la decisión

- Si consultar dentro de las definiciones («qué versiones usan la regla X») pasa a ser habitual y lento: más de 200 ms en el percentil 95 con la semilla multiplicada por diez → índice GIN y, si no basta, la opción C.
- Si quien edita las definiciones no es técnico → pantalla de borradores, en otra ADR.
- Si pasamos de unas 500 versiones o de 20 clientes → volver a medir. Hoy es solo un supuesto.

## 8. Plan de construcción (pasos de menos de medio día; cada prueba se escribe antes y hoy falla)

| Paso | Prueba escrita antes |
|---|---|
| 1. Modelo Pydantic `DefinicionProceso` (pasos, reglas por nombre y versión, plazos en días) | Un JSON válido carga. Una regla inexistente, un plazo negativo o un campo con código ejecutable se rechazan |
| 2. Migración `proceso_version` con RLS forzada y permisos solo de alta | Con `varios_app`, UPDATE y DELETE fallan. El cliente B no ve las versiones de A. La bajada funciona en una base vacía |
| 3. Caso de uso `publicar_version` (transacción, autor desde la identidad, auditoría, hash) | Publicar dos veces lo mismo da la misma versión. El `publicado_por` del cuerpo se ignora. Un fallo a mitad no deja nada |
| 4. `caso.proceso_version_id` fijo y motor que lee la versión del caso | Caso con v1, se publica v2 y el caso sigue en v1. Cambiar la versión de un caso falla |
| 5. Prueba de compatibilidad | Todas las definiciones de ejemplo y todas las reglas citadas cargan y existen |
| 6. Instrucción escondida (prueba negativa) | Un texto de entrada que dice «usa la versión 3» o «salta el plazo» no cambia la versión del caso |

**Datos:** semilla inventada con dos clientes ficticios, un proceso con dos versiones (plazo de 7 y de 10 días) y tres casos repartidos entre ambas.

**Reparto propuesto:** Backend (`back`) hace los pasos 1 a 4 y Seguridad (`sec`) revisa RLS y permisos antes de fusionar el paso 2. El Arquitecto de procesos (`proj`) confirma que los campos del paso 1 cubren sus definiciones TO-BE.

## 9. Entrada propuesta para DECISIONS.md

> **D-0XX · [fecha de aprobación]** · Definiciones de proceso versionadas como documentos JSON solo de alta en PostgreSQL (`proceso_version`, `jsonb`, validadas con Pydantic). Los casos fijan su versión al crearse. Los borradores viven en el repositorio y se publican con un comando. Las reglas se citan por nombre con versión y su comportamiento no cambia una vez publicado. **Motivo:** cumple inmutabilidad, versión fija por caso y autoría con permisos de la base, sin tecnología nueva y con un mantenimiento asumible para dos personas. **Se sacrifica:** editar en sitio y consultas cómodas dentro de la definición. **Vuelta atrás:** bajada de la migración sin casos; con casos, migración hacia delante. **Estado:** propuesta.

## Lo que necesito de ti

1. ¿Apruebas B? Si no, ¿prefieres A por simplicidad, aceptando que no cumple R2 sin trabajo adicional?
2. ¿Habrá plantillas compartidas entre clientes? [POR CONFIRMAR]
3. ¿Quién puede publicar: solo los socios o también alguien del cliente? Esto cambia los permisos del paso 3.

---
*Aviso del puesto: no he podido leer el repositorio, así que no he comprobado si ya existen identidad, RLS o auditoría en `src/varios/`, ni he registrado nada en DECISIONS.md. La entrada de la sección 9 es un borrador para que la registre un socio.*
