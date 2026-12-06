# Partes duplicados al registrar en el portal de la aseguradora

**Para:** Juan · **De:** Backend (`back`) · **Estado:** borrador para que lo revise un socio

## Resumen

1. **Por qué pasa.** Cuando se agota el tiempo de espera, el sistema lo trata como un fallo. En realidad no sabemos qué ha pasado: el portal puede haber creado el parte o no. Como el botón vuelve a crear sin comprobar nada, en 2 de 3 casos salió un parte duplicado.
2. **El arreglo.** La petición web ya no llama al portal. Solo apunta el encargo en una tabla de PostgreSQL, una por expediente. Un proceso trabajador hace la llamada. **Antes de crear un parte, siempre consulta el portal por la referencia del expediente.** Si encuentra uno, lo adopta. Si encuentra varios, lo pasa a una persona y no crea nada. Si no hay ninguno, lo crea. Si la consulta falla, no crea.
3. **Los duplicados que ya existen.** No hay que borrar nada. Propongo detectarlos con un script que solo lee, quedarnos con el parte más antiguo de cada pareja y anular el sobrante en el simulador. Lo ejecuta o lo aprueba un socio. Abajo está el procedimiento completo.

No hace falta ninguna tecnología nueva: solo PostgreSQL, FastAPI, Alembic y pytest. Sí es un cambio estructural, así que propongo una entrada en DECISIONS.md (al final).

**Límite de este trabajo:** solo he tenido tu mensaje. No he visto el código de la demo ni he ejecutado nada. El código de abajo es una propuesta que hay que adaptar a los nombres reales. No he abierto ninguna propuesta de cambios en el repositorio.

---

## 1. Diagnóstico

**Hechos** (del registro inventado de la demo):
- Hubo 3 tiempos de espera agotados a los 30 s. En 2 de ellos el portal sí había creado el parte, y el segundo intento creó otro: PS-1043/PS-1044 y PS-1051/PS-1052.
- El portal no admite clave de idempotencia, pero sí permite consultar partes por la referencia del expediente.
- El botón llama al portal dentro de la propia petición web. No hay cola ni registro de intentos.

**Causa:**
- Que se agote el tiempo no significa que el parte no se haya creado. El portal puede crearlo y responder tarde, o crearlo después de que hayamos cortado.
- Sin registro de intentos, el sistema no recuerda que ya lo intentó.
- Sin consulta previa, cada pulsación del botón crea un parte nuevo.

**Hipótesis por confirmar:**
- El tercer caso con tiempo agotado no creó parte, o creó uno solo. Hay que comprobarlo con el paso 1 del apartado 4.
- Nuestro expediente quedó enlazado al parte del segundo intento (PS-1044 y PS-1052), porque el primero no devolvió respuesta. [POR CONFIRMAR]

## 2. Diseño del arreglo

### 2.1 Flujo

```
Tramitador pulsa ──► POST /expedientes/{id}/registro-parte
                       │  inserta registro_parte (1 por expediente; si ya existe, devuelve el que hay)
                       ▼  responde 202 con el estado
                  registro_parte [pendiente]
                       │
Trabajador ────────────┤ reclama la fila (FOR UPDATE SKIP LOCKED + reserva temporal)
                       ▼
               CONSULTA al portal por ref_expediente
               ├─ falla / tiempo agotado ─► incierto (se reintenta más tarde, NO crea)
               ├─ 1 parte  ─► registrado (adopta ese id)
               ├─ >1 partes ─► revision_humana (NO crea)
               └─ 0 partes ─► CREA parte
                              ├─ ok ─► registrado
                              ├─ tiempo agotado / 5xx ─► incierto (la próxima vez empieza consultando)
                              └─ 4xx ─► fallido (datos erróneos; el tramitador corrige y vuelve a pulsar)
```

### 2.2 Reglas que lo hacen seguro

- **Una sola fila por expediente:** índice único `(tenant_id, expediente_id)`. Si el tramitador pulsa dos veces, sigue habiendo una sola fila.
- **Siempre se consulta antes de crear**, también en el primer intento. Cuesta una llamada de más, pero cubre el caso en que alguien haya registrado el parte a mano en el portal.
- **Nunca se crea un parte si la consulta no ha dado una respuesta válida.**
- **Espera antes de volver a consultar.** Tras un tiempo agotado, se espera al menos 60 s (2 × 30 s) antes de consultar. Así el portal tiene margen para terminar lo que estaba procesando. Los intentos siguientes se espacian 1, 2, 5 y 10 minutos. Tras 5 intentos sin resultado claro, el caso pasa a `revision_humana`. Las cifras son una propuesta y se pueden ajustar.
- **Ninguna llamada al portal dentro de una transacción.** El trabajador reclama la fila, confirma la transacción, llama al portal y después actualiza la fila con una condición de concurrencia (`estado='enviando' AND intentos=:n`). Si otro trabajador ya ha tocado la fila, su resultado no la sobrescribe.
- **Recuperación si el trabajador se cae.** Una fila que sigue en `enviando` cuando su reserva ha caducado vuelve a `incierto`, y por tanto se consulta antes de nada.
- **Cliente (tenant):** en la API sale siempre de la identidad autenticada. El trabajador es un proceso del sistema y usa el `tenant_id` de la propia fila en cada consulta y en cada escritura.
- **Auditoría:** cada intento añade una fila en `registro_parte_intento`. Esa tabla solo admite inserciones.
- **Botón en la interfaz:** se desactiva mientras el estado es `pendiente`, `enviando` o `incierto`, y muestra «Comprobando con la aseguradora».

### 2.3 Modelo de datos (migración Alembic, reversible)

```python
"""registro_parte y registro_parte_intento"""
def upgrade():
    op.create_table(
        "registro_parte",
        sa.Column("id", sa.Uuid, primary_key=True),
        sa.Column("tenant_id", sa.Uuid, sa.ForeignKey("tenant.id"), nullable=False),
        sa.Column("expediente_id", sa.Uuid, nullable=False),
        sa.Column("ref_expediente", sa.Text, nullable=False),
        sa.Column("estado", sa.Text, nullable=False),
        sa.Column("intentos", sa.Integer, nullable=False, server_default="0"),
        sa.Column("proximo_intento_en", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("reservado_hasta", sa.DateTime(timezone=True)),
        sa.Column("parte_portal_id", sa.Text),
        sa.Column("ultimo_error", sa.Text),
        sa.Column("creado_por", sa.Uuid, nullable=False),
        sa.Column("creado_en", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("actualizado_en", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.CheckConstraint("estado IN ('pendiente','enviando','incierto','registrado','fallido','revision_humana')", name="ck_registro_parte_estado"),
        sa.UniqueConstraint("tenant_id", "expediente_id", name="uq_registro_parte_expediente"),
        sa.ForeignKeyConstraint(["tenant_id", "expediente_id"], ["expediente.tenant_id", "expediente.id"]),  # [POR CONFIRMAR] requiere único (tenant_id,id) en expediente
    )
    op.create_index("uq_registro_parte_portal", "registro_parte", ["tenant_id", "parte_portal_id"],
                    unique=True, postgresql_where=sa.text("parte_portal_id IS NOT NULL"))
    op.create_index("ix_registro_parte_cola", "registro_parte", ["estado", "proximo_intento_en"])
    op.create_table(
        "registro_parte_intento",
        sa.Column("id", sa.BigInteger, sa.Identity(), primary_key=True),
        sa.Column("tenant_id", sa.Uuid, nullable=False),
        sa.Column("registro_id", sa.Uuid, sa.ForeignKey("registro_parte.id"), nullable=False),
        sa.Column("numero", sa.Integer, nullable=False),
        sa.Column("accion", sa.Text, nullable=False),      # consulta | creacion
        sa.Column("resultado", sa.Text, nullable=False),   # encontrado | multiples | no_encontrado | creado | tiempo_agotado | error_4xx | error_5xx
        sa.Column("parte_portal_id", sa.Text),
        sa.Column("detalle", sa.Text),
        sa.Column("inicio", sa.DateTime(timezone=True), nullable=False),
        sa.Column("fin", sa.DateTime(timezone=True), nullable=False),
    )

def downgrade():
    op.drop_table("registro_parte_intento")
    op.drop_index("ix_registro_parte_cola", table_name="registro_parte")
    op.drop_index("uq_registro_parte_portal", table_name="registro_parte")
    op.drop_table("registro_parte")
```

### 2.4 API

```python
@router.post("/expedientes/{expediente_id}/registro-parte", status_code=202, response_model=RegistroOut)
def solicitar_registro(expediente_id: UUID, ctx: Contexto = Depends(contexto_autenticado), db: Session = Depends(get_db)):
    exp = repo.obtener_expediente(db, tenant_id=ctx.tenant_id, expediente_id=expediente_id)  # filtro por tenant en SQL
    if exp is None:
        raise HTTPException(404)  # también si es de otro cliente: no revelamos que existe
    db.execute(
        pg_insert(RegistroParte)
        .values(id=uuid4(), tenant_id=ctx.tenant_id, expediente_id=exp.id,
                ref_expediente=exp.referencia, estado="pendiente", creado_por=ctx.usuario_id)
        .on_conflict_do_nothing(constraint="uq_registro_parte_expediente")
    )
    reg = repo.obtener_registro(db, tenant_id=ctx.tenant_id, expediente_id=exp.id, para_actualizar=True)
    if reg.estado == "fallido":  # reintento explícito tras corregir datos; seguirá consultando antes de crear
        reg.estado, reg.proximo_intento_en = "pendiente", func.now()
    auditoria.registrar(db, ctx, "registro_parte.solicitado", reg.id)
    db.commit()
    return RegistroOut.model_validate(reg)

# GET de la misma ruta: devuelve el estado, con el mismo filtro por tenant.
```

### 2.5 Trabajador (un servicio más en Docker Compose, misma imagen)

```python
RECLAMAR = text("""
UPDATE registro_parte SET estado='enviando', intentos=intentos+1,
       reservado_hasta=now()+interval '3 minutes', actualizado_en=now()
WHERE id = (
  SELECT id FROM registro_parte
  WHERE (estado IN ('pendiente','incierto') AND proximo_intento_en <= now())
     OR (estado='enviando' AND reservado_hasta < now())
  ORDER BY proximo_intento_en
  FOR UPDATE SKIP LOCKED LIMIT 1)
RETURNING id, tenant_id, ref_expediente, intentos
""")

def procesar(reg, portal, db):
    try:
        partes = portal.buscar_partes(tenant_id=reg.tenant_id, ref_expediente=reg.ref_expediente)
    except (PortalTiempoAgotado, PortalError) as e:
        return cerrar(db, reg, "incierto", accion="consulta", resultado=clase(e))
    if len(partes) == 1:
        return cerrar(db, reg, "registrado", accion="consulta", resultado="encontrado", parte_id=partes[0].id)
    if len(partes) > 1:
        return cerrar(db, reg, "revision_humana", accion="consulta", resultado="multiples",
                      detalle=",".join(p.id for p in partes))
    try:
        parte = portal.crear_parte(tenant_id=reg.tenant_id, datos=datos_parte(db, reg))
    except PortalTiempoAgotado:
        return cerrar(db, reg, "incierto", accion="creacion", resultado="tiempo_agotado", espera_min=60)
    except PortalError5xx:
        return cerrar(db, reg, "incierto", accion="creacion", resultado="error_5xx", espera_min=60)
    except PortalError4xx as e:
        return cerrar(db, reg, "fallido", accion="creacion", resultado="error_4xx", detalle=str(e))
    return cerrar(db, reg, "registrado", accion="creacion", resultado="creado", parte_id=parte.id)

# cerrar(): inserta la fila en registro_parte_intento y hace
#   UPDATE ... WHERE id=:id AND estado='enviando' AND intentos=:n
# con parámetros enlazados. Si quedan "incierto" y se han hecho 5 intentos, pasa a revision_humana.
```

Todo el SQL lleva parámetros enlazados. Nada de SQL concatenado.

### 2.6 Simulador del portal

- Añadir un modo de fallo **«crea y agota el tiempo»** que se pueda activar en los tests, para reproducir lo que pasó en la demo.
- **No** añadir clave de idempotencia al simulador. El portal real no la tiene, y si la tuviera el simulador, el ensayo no serviría.

## 3. Tests (se escriben antes de implementar)

| # | Caso | Se espera |
|---|------|-----------|
| 1 | El portal crea el parte y agota el tiempo; el trabajador vuelve a pasar | 1 parte en el portal; estado `registrado` con ese id |
| 2 | El portal agota el tiempo sin crear | Se crea exactamente 1 parte en el siguiente pase |
| 3 | Dos POST seguidos del mismo expediente | 1 fila y 1 creación |
| 4 | Dos trabajadores a la vez (PostgreSQL real en Compose) | Solo uno reclama la fila |
| 5 | La consulta agota el tiempo | No se llama a `crear_parte`; estado `incierto` |
| 6 | El portal devuelve 2 partes para la referencia | `revision_humana`, sin creación |
| 7 | El trabajador muere en `enviando` y la reserva caduca | Al recuperar la fila, consulta y no duplica |
| 8 | Error 4xx y nueva pulsación | Vuelve a `pendiente` y consulta antes de crear |
| 9 | Cliente B hace POST o GET sobre un expediente del cliente A | 404; no se crea ninguna fila |
| 10 | El trabajador procesa filas de A y de B | Cada llamada al portal y cada escritura usa el tenant de su fila |
| 11 | Auditoría | Cada intento deja una fila en `registro_parte_intento` |
| 12 | Migración | `upgrade` y `downgrade` desde una base vacía, sin errores |

Todos los datos de prueba son inventados y lo indican en el nombre: `ref_expediente="EXP-PRUEBA-0001"`.

## 4. Qué hacemos con los duplicados que ya existen

**Propuesta:** no borrar nada. Anular el parte sobrante y dejar constancia.

1. **Detectar, solo lectura.** Un script lista las referencias de expediente con más de un parte en el simulador y las cruza con nuestra base de datos. Según el registro deberían salir 2 parejas. Sirve también para comprobar el tercer caso con tiempo agotado.
2. **Elegir cuál se conserva.** Propongo conservar **el más antiguo** de cada pareja (PS-1043 y PS-1051). Es el que la aseguradora recibió primero y, con un portal real, el que antes habría empezado a tramitar. Si nuestro expediente apunta al otro (hipótesis: PS-1044 y PS-1052), se corrige el enlace y queda en la auditoría. Antes hay que comprobar que el contenido de cada pareja es igual. Si no lo es, decide un socio.
3. **Anular el sobrante en el simulador** (PS-1044 y PS-1052 si se acepta el punto 2) con el motivo «duplicado técnico». Si el simulador no permite anular [POR CONFIRMAR], añadimos esa operación al simulador; no se borra nada. **Lo ejecuta o lo aprueba un socio.**
4. **Rellenar la nueva tabla.** Crear una fila en `registro_parte` con estado `registrado` y el id conservado para cada expediente que ya tiene parte. Así el nuevo flujo no intenta registrarlos otra vez. Va en un script aparte, no en la migración de esquema.
5. **Comprobar.** Repetir el script del paso 1: debe salir 0 referencias con más de un parte activo.

**Alternativa:** regenerar los datos de la demo desde la semilla. Es más rápido, pero perdemos el ensayo. Con clientes reales este procedimiento será una acción externa sobre el portal de la aseguradora, con aprobación humana y probablemente un aviso a la aseguradora. Recomiendo seguir el procedimiento y guardarlo como guía de actuación.

## 5. Métricas a añadir

- Partes duplicados por referencia (objetivo: 0).
- Casos en `revision_humana` y cuánto tiempo pasan en ese estado.
- Tiempo desde la pulsación hasta `registrado`.
- Tiempos agotados por cada 100 llamadas.

Las cifras saldrán de `registro_parte_intento`. Hay que pasárselas a Métricas (`kpi`).

## 6. Entrada propuesta para DECISIONS.md (no aprobada)

> **D-0XX · [fecha] · Llamadas externas que crean registros.** Ninguna llamada a un sistema externo que cree o modifique algo se hace desde la petición web. Se apunta en una tabla de PostgreSQL y la ejecuta un proceso trabajador, con registro de intentos. Si el sistema externo no admite clave de idempotencia, se consulta antes de crear, y un tiempo agotado se trata como resultado desconocido, no como fallo. **Motivo:** partes duplicados en la demo. **Tecnología nueva:** ninguna. **Estado:** propuesta, pendiente de un socio.

Como marca una decisión, según D-012 se deja abierta para que la apruebe un socio.

## 7. Preguntas que cambian el diseño

1. **Desfase del portal:** ¿cuánto puede tardar el portal en mostrar en la consulta un parte creado tras un tiempo agotado? Si son más de 60 s, hay que ampliar la espera. En el portal real será una incógnita: hay que medirlo en Diagnosticar.
2. **Referencia exacta:** ¿el portal guarda la referencia del expediente tal cual la enviamos, sin cambiar mayúsculas ni espacios? Si la normaliza, la consulta puede no encontrar el parte y volveríamos a duplicar.
3. **Varios partes por expediente:** ¿un expediente puede tener legítimamente más de un parte? Si puede, el índice único tiene que incluir otro campo.
4. **Cuenta compartida:** ¿cada cliente tiene su propia cuenta en el portal? Si dos clientes compartieran cuenta, las referencias podrían chocar.
5. **Código de la demo:** ¿dónde vive? CLAUDE.md dice «0 líneas de código». Necesito la ruta para convertir esto en una propuesta de cambios con los tests en verde.
