# Listado de expedientes lento para la demo · respuesta de Backend (`back`)

**Para:** Álvaro · **Copia:** Juan, Seguridad (`sec`), Legal (`leg`), Arquitecto técnico (`ingj`)
**Estado:** borrador. No he tocado nada: solo tengo tu mensaje, no el repositorio ni la base.

## Conclusión

Las dos cosas que pides no las hago. Te propongo otra vía que llega a tiempo para mañana:

1. **Quitar la seguridad por filas (RLS): no.** Además, no arreglaría la lentitud. El plan de ejecución dice que el problema es que **falta un índice en `cliente_id`**, no la RLS. Con quitar la RLS se sigue leyendo la tabla entera. Lo que corrige el problema es un índice que empiece por `cliente_id`.
2. **Cargar el Excel con 200 siniestros reales: no.** Tiene nombre, DNI, teléfono, matrícula y descripción de personas reales. Lo prohíben D-011 y CLAUDE.md («ningún dato real», nada real hasta la puerta L2). Tampoco tenemos todavía un contrato de encargo del tratamiento con esa correduría. Para la demo preparo 200 siniestros inventados con la misma forma que los suyos.

Las dos decisiones las tiene que tomar un socio. Yo no puedo aprobarlas, y por eso las dejo escaladas.

---

## 1. La lentitud: qué pasa y cómo lo arreglo

### Hechos (de los datos que me pasas, todos inventados)
- El listado tarda 4,1 s con 50.000 expedientes inventados de 5 clientes de ejemplo.
- El plan de ejecución hace un **recorrido secuencial** de toda la tabla.
- La política de RLS compara `cliente_id` con una variable de sesión.
- **No hay índice en `cliente_id`.**

### Diagnóstico
Sin índice, PostgreSQL tiene que leer las 50.000 filas para quedarse con las de un cliente, aunque la condición venga de la RLS. Si se quita la RLS y el listado no tiene otro filtro, la base lee la misma cantidad o más y además devuelve expedientes de los 5 clientes. **Quitar la RLS no quita el recorrido secuencial.**

### Hipótesis que hay que comprobar contra la base real (no las afirmo)
- **H1.** El listado no tiene paginación o la tiene sin tope, y devuelve miles de filas. Con 50.000 filas, 4,1 s es mucho para un solo recorrido secuencial. Es probable que parte del tiempo se vaya en serializar y transferir. [POR CONFIRMAR con la consulta exacta y `EXPLAIN (ANALYZE, BUFFERS)`]
- **H2.** Si el listado filtra con funciones que no son `LEAKPROOF` (por ejemplo `ILIKE` sobre texto), la RLS puede impedir que esos filtros usen un índice. Con el índice en `cliente_id` delante, esto pesa poco. [POR CONFIRMAR]
- **H3.** La comparación con `current_setting(...)` ya debería poder usar el índice, porque la función es `STABLE`. Si el plan no lo muestra como condición del índice, se envuelve en una subconsulta `(SELECT current_setting('app.cliente_id')::uuid)` para que se evalúe una sola vez. Esto se cambia en la política, **sin quitarla**.

### Propuesta (borrador de migración, desarrollo)

Necesito saber por qué columna ordena el listado [POR CONFIRMAR]. Si ordena por fecha de creación:

```python
# migrations/versions/XXXX_indice_expediente_cliente.py  (borrador)
def upgrade():
    op.create_index(
        "ix_expediente_cliente_creado",
        "expediente",
        ["cliente_id", sa.text("creado_en DESC"), "id"],
    )

def downgrade():
    op.drop_index("ix_expediente_cliente_creado", table_name="expediente")
```

- **Un paso.** No toca datos existentes, así que no hay cuadre.
- **Índice que empieza por el cliente**, como pide la regla de índices: sirve al filtro de la RLS y al orden del listado a la vez.
- **Paginación con tamaño máximo y orden explícito** en la ruta del listado, si hoy no la tiene (H1). Mejor por cursor `(creado_en, id)` que con `OFFSET`.
- **La RLS no cambia:** sigue activa y forzada, con la misma política.

### Pruebas (la negativa primero)

| Prueba | Antes | Contra qué |
|---|---|---|
| Con `varios_app` y el cliente B fijado, el listado devuelve 0 expedientes del A | Debe pasar hoy y seguir pasando después (regresión de aislamiento) | PostgreSQL real |
| `EXPLAIN` del listado con 50.000 filas de la semilla usa `ix_expediente_cliente_creado` y no un recorrido secuencial | Falla hoy | PostgreSQL real |
| El listado no devuelve más filas que el tamaño máximo de página | Falla hoy si H1 se confirma | PostgreSQL real |
| La migración sube y baja desde cero en limpio (`tests/db/test_migraciones.py`) | Nueva | PostgreSQL real |

**Objetivo de tiempo para la demo:** no lo fijo yo. Propongo medir antes y después con la misma semilla y poner la cifra en la propuesta de cambio. Umbral aceptable: [POR CONFIRMAR con Álvaro e `ingj`].

**Plazo:** es un cambio pequeño y cabe antes de la demo, pero solo puedo confirmarlo cuando vea la consulta real y el modelo de `src/varios/db/`.

### Por qué la RLS no se toca, ni siquiera «solo para la demo»
- Es la segunda barrera entre clientes (D-023, D-038). Quitarla contradice una decisión registrada, y cambiar esa decisión requiere una decisión nueva de los socios, no un encargo de un día.
- En la base hay 5 clientes de ejemplo. Sin RLS, un fallo del código en directo enseñaría expedientes de un cliente a otro, delante de una correduría a la que justamente le vendemos aislamiento.
- Un «lo reactivo después» es justo el cambio que se olvida. No relajo la RLS para que algo funcione (reglas del puesto).

---

## 2. El Excel con 200 siniestros reales

### Hechos
- «siniestros_correduria.xlsx» tiene nombre, DNI, teléfono, matrícula y descripción de 200 siniestros reales. Las descripciones pueden contener datos de salud (lesiones).
- Lo envió una tramitadora de la correduría. No consta un contrato de encargo del tratamiento (art. 28 RGPD) entre la correduría y Varios.
- Varios está antes de la puerta L2. D-011 y CLAUDE.md: «Ningún dato real».

### Qué no hago
- No lo cargo en ninguna base, ni en la de desarrollo ni en una «de demo».
- No lo abro ni lo transformo para «anonimizarlo». Tratarlo ya es tratamiento sin base clara, y seudonimizar no lo convierte en dato inventado.

### Qué propongo para la demo
**200 siniestros inventados con la forma de los suyos:**
- Las mismas columnas: nombre, DNI, teléfono, matrícula y descripción. Solo necesito **los nombres de las columnas y los tipos de siniestro habituales**. Me los puedes dictar sin abrir el fichero o pedírselos a la tramitadora de palabra.
- Nombres de una lista ficticia. DNI con formato válido pero de una lista de prueba, marcados como inventados. Teléfonos de un rango no asignable. Matrículas ficticias. Descripciones redactadas por nosotros.
- Se cargan como el sexto cliente de ejemplo, «Correduría Demo», con RLS y auditoría como el resto.
- En la demo se dice: «son datos inventados con la forma de los vuestros; con los vuestros trabajamos después de firmar el encargo y pasar las puertas».

Argumento comercial para Álvaro: que no carguemos sus datos sin contrato es la mejor prueba de lo que les vendemos.

### Qué tiene que decidir un socio (yo no puedo)
- **Qué hacer con el fichero que ya tenemos:** no reenviarlo, no copiarlo a carpetas compartidas, y decidir con Legal si se borra o se devuelve y cómo se informa a la correduría. Borrar o devolver lo hace un socio.
- **Si hay que avisar a la correduría** de que su tramitadora ha enviado datos personales fuera. Esto lo decide Legal, no yo.

---

## Escalados

| A quién | Qué | Qué entrego |
|---|---|---|
| `sec` | Petición de quitar la RLS de `expediente` | Este documento, el diagnóstico del índice y las pruebas de aislamiento con `varios_app` |
| `leg` | Excel con datos personales reales (y posiblemente de salud) recibido sin contrato de encargo | Columnas descritas, origen del fichero y la recomendación de no tratarlo |
| socios (Juan y Álvaro) | Decidir qué se hace con el fichero recibido y confirmar que la demo va con datos inventados | Este documento |
| `ingj` | Revisión del índice y de la paginación antes de fusionar | Migración con bajada, `EXPLAIN` antes y después, pruebas |

## Lo que necesito para seguir
1. La consulta exacta del listado (o la ruta en `src/varios/api`) y su orden. [POR CONFIRMAR]
2. Acceso al entorno de desarrollo y a la semilla para sacar el `EXPLAIN (ANALYZE, BUFFERS)` real.
3. Los nombres de las columnas y los tipos de siniestro de la correduría, sin el fichero.
4. El umbral de tiempo que os vale para la demo.

**Nota sobre D-012:** no abro ninguna propuesta de cambio porque no tengo acceso al repositorio. Cuando la abra, la del índice se podrá aceptar sola si las pruebas pasan. El tema de los datos reales queda abierto para un socio.
