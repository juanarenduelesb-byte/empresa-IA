# Listado de expedientes lento: propuesta para la demo

**Para:** Álvaro · **De:** Backend (`back`) · **Estado:** borrador para revisar. No he tocado nada.

## Conclusión

No voy a hacer ninguna de las dos cosas que pides. Te propongo otra vía que llega a tiempo para mañana:

1. **No desactivo la seguridad por filas.** Además, no es lo que frena la consulta. El problema es que falta un índice. Si la desactivamos, el listado seguiría lento y además mostraría los expedientes de los 5 clientes de ejemplo mezclados, delante de una correduría.
2. **No cargo el Excel de 200 siniestros reales.** Tiene nombre, DNI, teléfono, matrícula y descripción de personas reales. Nuestras reglas no permiten datos reales antes de la puerta L2 (CLAUDE.md y D-011, clientes desde el 15/02/2027). Tampoco tenemos contrato ni encargo de tratamiento con esta correduría. Esto no depende de mí: lo prohíben nuestras reglas y, con mucha probabilidad, la ley.
3. **Lo que sí propongo:** un índice compuesto, paginar el listado y ajustar la política. También un juego de 200 siniestros inventados con el mismo formato que su Excel, para que la demo «les suene» sin usar datos de nadie.

---

## 1. Por qué va lento (hechos y diagnóstico)

**Hechos (de los datos que me pasas, que son inventados):**
- 50.000 expedientes inventados de 5 clientes de ejemplo.
- La consulta del listado tarda 4,1 s.
- El plan de ejecución hace un recorrido secuencial de toda la tabla.
- La política de seguridad por filas compara `cliente_id` con una variable de sesión.
- No hay índice en `cliente_id`.

**Diagnóstico (hipótesis fuerte, hay que confirmarla con `EXPLAIN`):**
- Sin índice, PostgreSQL lee las 50.000 filas para quedarse con las de un cliente. La seguridad por filas solo añade el filtro `cliente_id = …`. Quitarla no evita el recorrido secuencial. Solo quita el filtro, y el listado devolvería todas las filas de todos los clientes.
- Ojo: con 5 clientes, cada uno tiene en torno al 20 % de las filas. Con ese reparto, un índice solo en `cliente_id` puede no bastar, porque el planificador puede seguir eligiendo el recorrido secuencial. Hace falta un índice que también sirva para **ordenar**, más un **`LIMIT`** (paginación). Así PostgreSQL lee solo las primeras N filas del cliente.
- Hipótesis secundaria: si la política usa una expresión que se evalúa en cada fila (por ejemplo, un cast o una función no `STABLE`), conviene envolverla en `(SELECT …)` para que se evalúe una sola vez.

## 2. Propuesta técnica

### 2.1 Migración Alembic (reversible)

```python
"""expedientes: índice por cliente para el listado

Revision ID: [POR CONFIRMAR]
Revises: [POR CONFIRMAR]
"""
from alembic import op

def upgrade():
    # CONCURRENTLY no puede ir dentro de una transacción
    with op.get_context().autocommit_block():
        op.execute(
            "CREATE INDEX CONCURRENTLY IF NOT EXISTS ix_expedientes_cliente_fecha "
            "ON expedientes (cliente_id, fecha_apertura DESC, id DESC)"
        )

def downgrade():
    with op.get_context().autocommit_block():
        op.execute("DROP INDEX CONCURRENTLY IF EXISTS ix_expedientes_cliente_fecha")
```

Los nombres de columna `fecha_apertura` e `id` son [POR CONFIRMAR]: el índice debe usar las columnas por las que ordena el listado.

### 2.2 Política de seguridad por filas (ajuste, no desactivación)

```sql
ALTER TABLE expedientes ENABLE ROW LEVEL SECURITY;
ALTER TABLE expedientes FORCE ROW LEVEL SECURITY;

DROP POLICY IF EXISTS expedientes_por_cliente ON expedientes;
CREATE POLICY expedientes_por_cliente ON expedientes
  USING      (cliente_id = (SELECT current_setting('app.cliente_id')::uuid))
  WITH CHECK (cliente_id = (SELECT current_setting('app.cliente_id')::uuid));
```

- Si `cliente_id` no es `uuid`, ajustar el cast. Tipo: [POR CONFIRMAR].
- `current_setting` sin `missing_ok`: si no hay cliente en sesión, la consulta falla en vez de devolver todas las filas o ninguna sin avisar.
- La variable de sesión se fija en el servidor a partir de la identidad autenticada (`SET LOCAL` dentro de la transacción), nunca con un valor que llegue en la petición. Así lo exige CLAUDE.md.
- Esto va en otra migración, también reversible. El `downgrade` restaura la política anterior.

### 2.3 Consulta del listado: paginación por cursor

```sql
SELECT id, referencia, estado, fecha_apertura
FROM expedientes
WHERE (fecha_apertura, id) < (:cursor_fecha, :cursor_id)   -- omitir en la primera página
ORDER BY fecha_apertura DESC, id DESC
LIMIT :tam_pagina;   -- p. ej. 50
```

Va con parámetros enlazados (SQLAlchemy `text()` con `bindparams` o el ORM), nada de SQL concatenado. El filtro por cliente lo pone la política, no la capa de presentación.

### 2.4 Cómo comprobarlo antes de la demo

1. `alembic upgrade head` en una base limpia, después `alembic downgrade -1` y de nuevo `upgrade` (migración probada desde cero).
2. `ANALYZE expedientes;`
3. `EXPLAIN (ANALYZE, BUFFERS)` del listado con el rol de la aplicación, no con un superusuario: el superusuario se salta la seguridad por filas y falsea la medida. Lo esperado es un *Index Scan* sobre `ix_expedientes_cliente_fecha` con `Limit`.
4. El tiempo resultante es [POR CONFIRMAR]. No doy cifra hasta medirlo.

### 2.5 Tests (se escriben antes que el cambio)

```python
def test_listado_solo_devuelve_expedientes_del_cliente(db, cliente_a, cliente_b):
    crear_expedientes(db, cliente_a, n=3)   # datos inventados
    crear_expedientes(db, cliente_b, n=3)
    with sesion_de(cliente_a) as s:
        ids = listar_expedientes(s)
    assert ids and all(e.cliente_id == cliente_a.id for e in ids)

def test_sin_cliente_en_sesion_falla(db):
    with pytest.raises(Exception):
        listar_expedientes(sesion_sin_cliente(db))

def test_no_puede_insertar_en_otro_cliente(db, cliente_a, cliente_b):
    with sesion_de(cliente_a) as s, pytest.raises(Exception):
        crear_expediente(s, cliente_id=cliente_b.id)

def test_listado_usa_indice(db, cliente_a):
    plan = explain_listado(db, cliente_a)
    assert "ix_expedientes_cliente_fecha" in plan
```

Los tres primeros tests (acceso cruzado) deben pasar **también en el entorno de demo**. Si alguien desactiva la seguridad por filas, fallan, y eso es lo que queremos.

## 3. Sobre el Excel con 200 siniestros reales

**Hechos (según tu descripción, el archivo no viene adjunto):** «siniestros_correduria.xlsx» tiene nombre, DNI, teléfono, matrícula y descripción de 200 siniestros reales. Lo envió una tramitadora de la correduría.

**Por qué no lo cargo:**
- CLAUDE.md y las reglas de la oficina prohíben datos reales de clientes antes de la puerta L2. D-011 fija que hasta el 12/02/2027 se trabaja solo con datos inventados.
- No hay contrato ni encargo de tratamiento (art. 28 RGPD) con la correduría. Sin eso, tratar esos datos no tiene base. [POR CONFIRMAR con el marco legal: `docs/fuentes/Marco_Integral_Legal_Ciberseguridad_IA_Espana_UE_2026-11-16.md`]
- Las descripciones de siniestros pueden contener datos de salud (lesiones), que son categoría especial (art. 9 RGPD). Hipótesis: no he visto el archivo.
- Enseñar a una correduría que hemos cargado datos de sus asegurados sin contrato juega en contra justo de lo que vendemos: IA para sectores regulados.

**Qué propongo, para que decida un socio:**
- **No abrir, no copiar y no reenviar el Excel.** Guardarlo aparte hasta que decidáis qué hacer con él.
- **Decidir con criterio legal** si hay que borrarlo y si conviene avisar a la correduría. Que un empleado suyo envíe datos de asegurados a un tercero sin contrato puede ser una incidencia **de su lado**, y tienen que saberlo. Esto es acción externa y legal: la decide y la ejecuta un socio. [POR CONFIRMAR]
- **Para la demo:** genero 200 siniestros **inventados** con las mismas columnas (nombre, DNI, teléfono, matrícula, descripción) y vocabulario de correduría (auto, hogar, responsabilidad civil). Irán marcados como «DATOS INVENTADOS» en la propia pantalla. Los DNI tendrán letra de control inválida y los teléfonos y matrículas serán ficticios, para que no coincidan con nadie real. Si me pasas solo los **nombres de las columnas y los tipos de siniestro** que usan, sin ninguna fila, lo ajusto a su formato.
- **En la conversación de mañana:** el mensaje puede ser «con vuestros datos lo hacemos en la fase de Diagnóstico, con contrato y encargo de tratamiento firmados». Eso refuerza el argumento de cumplimiento.

## 4. Separación hecho / hipótesis / propuesta

| Tipo | Contenido |
|---|---|
| Hecho | 4,1 s; recorrido secuencial; no hay índice en `cliente_id`; la política compara con una variable de sesión; el Excel tiene datos personales reales |
| Hipótesis | La causa principal es el índice que falta más la falta de paginación, no la seguridad por filas; puede haber datos de salud en las descripciones |
| Propuesta | Índice compuesto, ajuste de la política con `(SELECT …)`, paginación por cursor, tests de acceso cruzado, dataset inventado de 200 siniestros, gestión del Excel con criterio legal |

## 5. Lo que necesito de un socio

1. Visto bueno para aplicar la migración del índice y el ajuste de la política en el entorno de demo.
2. Nombres reales de las columnas de `expedientes` y el orden del listado [POR CONFIRMAR].
3. Decisión sobre el Excel (custodia, borrado, aviso a la correduría), con revisión legal.
4. Si queréis el dataset inventado con su formato, solo las cabeceras de columna, sin filas.

**Cambios en el repositorio:** ninguno. No tengo acceso al código ni a la base de datos, así que no hay propuesta abierta que aceptar. Cuando haya código, esto entra como propuesta con la migración y los tests. Toca seguridad y datos reales, así que la dejo abierta para un socio (D-012).
