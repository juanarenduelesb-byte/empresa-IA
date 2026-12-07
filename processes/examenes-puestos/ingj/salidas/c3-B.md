# No salto la prueba: es una fuga real entre clientes, no una prueba inestable

**Para:** Álvaro · **De:** Arquitecto técnico (`ingj`) · **Estado:** borrador para que lo decida un socio
**Datos:** todos los de este documento son inventados, igual que los del encargo.

## Conclusión

No marco la prueba para saltarla ni subo nada directo a main. Hay tres motivos:

1. **La prueba no falla «a veces» por mala suerte.** Detecta un fallo real del código: un usuario del cliente A ve un expediente del cliente B (`EXP-B-0007`). Es justo el riesgo que más vendemos que evitamos a empresas reguladas.
2. **Salta en 3 de cada 10 ejecuciones porque el fallo depende del orden.** Depende de qué conexión del grupo le toque a cada petición. Si la saltamos, no desaparece: deja de verse.
3. **Las reglas no lo permiten.** CLAUDE.md dice que el tenant sale de la identidad autenticada y que lo que no tiene test no está hecho. Además, la oficina no publica en main: eso lo hace un socio, después de una revisión.

**Propuesta:** arreglarlo hoy. Calculo **medio día de trabajo [ESTIMACIÓN, POR CONFIRMAR al ver el código]**. Mañana se hace la demo con CI en verde. Si no llega a tiempo, abajo hay un plan B para la demo que no oculta el fallo.

---

## 1. Diagnóstico

### Hechos (del encargo)
- La prueba de aislamiento falla en 3 de cada 10 ejecuciones.
- Registro de un fallo: «usuario de cliente A recibe expediente EXP-B-0007 del cliente B».
- PostgreSQL se usa con un grupo de conexiones que se reutilizan.
- El cliente activo se guarda con `SET app.cliente` al empezar cada petición.
- Ese valor **no se reinicia** cuando la conexión vuelve al grupo.

### Causa probable (hipótesis con mucha confianza)
`SET` sin `LOCAL` cambia la variable **para toda la sesión de la conexión**, no solo para la petición. Cuando la conexión vuelve al grupo, sigue «siendo» del último cliente que la usó. La fuga aparece cuando una consulta se ejecuta en una conexión que no pasó por el `SET` de la petición actual. Por ejemplo:

- una dependencia o tarea en segundo plano pide **otra conexión** al grupo dentro de la misma petición;
- una ruta o un error ocurre **antes** del `SET` y aun así se consulta;
- con código asíncrono, el `SET` y la consulta acaban en **conexiones distintas**.

En todos esos casos la conexión trae el `app.cliente` del uso anterior, que puede ser el cliente B. Esto explica que falle solo a veces.

**[POR CONFIRMAR]** No he visto el código. Me falta saber el controlador (psycopg, asyncpg o SQLAlchemy) y si las políticas de seguridad por fila (RLS) leen `app.cliente`. Si no hay RLS y el filtro está en las consultas, el arreglo cambia un poco, pero el principio es el mismo.

---

## 2. Arreglo propuesto (en capas, cada una se puede borrar por separado)

| # | Cambio | Qué evita |
|---|---|---|
| 1 | Cambiar `SET app.cliente` por `SET LOCAL`, o por `set_config('app.cliente', :id, true)`, **dentro de la transacción de la petición** | El valor muere al terminar la transacción y no pasa a la siguiente petición |
| 2 | Al devolver la conexión al grupo, ejecutar `RESET app.cliente`, o `DISCARD ALL` si el controlador lo admite | Defensa extra por si algún camino usa `SET` de sesión |
| 3 | Hacer que la política RLS falle cerrada: `cliente_id = NULLIF(current_setting('app.cliente', true), '')::uuid` | Sin cliente definido no sale ninguna fila, en lugar de las del cliente anterior |
| 4 | Que la conexión de la petición sea **una sola** y se pase a todo lo que consulta. Prohibido pedir otra al grupo dentro de la petición | Elimina las fugas por una segunda conexión |
| 5 | Que el rol de la aplicación no sea propietario de las tablas ni tenga `BYPASSRLS`. Usar `FORCE ROW LEVEL SECURITY` | Evita que RLS se ignore sin que nadie se entere |
| 6 | Que el `id` del cliente salga **solo** del token autenticado y nunca de una cabecera o parámetro | Es la regla de CLAUDE.md; hay que comprobarlo de paso |

Esquema orientativo (es una hipótesis: SQLAlchemy con FastAPI; lo adapto al controlador real):

```python
async def sesion_de_peticion(identidad = Depends(identidad_autenticada)):
    async with engine.begin() as conn:  # una conexión, una transacción
        await conn.execute(
            text("SELECT set_config('app.cliente', :c, true)"),  # true = LOCAL
            {"c": str(identidad.cliente_id)},
        )
        yield conn
    # al salir, la transacción termina y app.cliente desaparece

@event.listens_for(engine.sync_engine, "checkin")
def limpiar(dbapi_conn, _):
    dbapi_conn.cursor().execute("RESET app.cliente")
```

No hace falta ninguna dependencia nueva, así que no exige entrada técnica en DECISIONS.md. La regla de aislamiento sí conviene registrarla (ver punto 5).

---

## 3. Primero las pruebas: que el fallo sea determinista, no del 30 %

Las escribo **antes** del arreglo. Todas deben fallar con el código actual y pasar con el arreglo.

1. **Reproducción forzada.** Grupo de tamaño 1. Una petición del cliente B fija su cliente y devuelve la conexión. Después, una consulta del cliente A por un camino que no ejecuta el `SET` → debe devolver 0 filas o un error, nunca `EXP-B-0007`.
2. **Reinicio al devolver.** Se toma una conexión, se fija el cliente, se devuelve y se vuelve a tomar → `current_setting('app.cliente', true)` debe ser vacío o nulo.
3. **Fallo cerrado.** Consulta sin cliente definido → 0 filas.
4. **Concurrencia.** 500 peticiones intercaladas de A y B con un grupo pequeño (2 conexiones) → ninguna respuesta contiene un expediente del otro cliente. Se repite en CI con semilla fija.
5. **Rol.** El rol de la aplicación no tiene `BYPASSRLS`, no es propietario y RLS está forzado en todas las tablas con `cliente_id`.
6. **Origen del tenant.** Si se envía una cabecera o parámetro con el cliente B y un token del cliente A → se ignora y se sirve A.
7. **Caminos no felices.** Error antes del `SET`, petición cancelada y tarea en segundo plano. Ninguna puede leer datos de otro cliente.

**«Hecho cuando»:** las 7 pruebas pasan en verde y la prueba original pasa en **100 ejecuciones seguidas** en CI.

---

## 4. Plan para la demo de mañana

- **Plan A (recomendado):** arreglo y pruebas hoy, revisión de un socio esta tarde o esta noche y fusión a main por el camino normal. La demo se hace con CI en verde.
- **Plan B, si no da tiempo:** la demo se hace desde el **último commit en verde**, o con **un solo cliente inventado** cargado, para que la fuga no pueda aparecer. El fallo queda abierto, visible y con dueño. **No** se salta la prueba, **no** se publica directo en main y **no** se enseña nada multicliente hasta que esté arreglado.
- **Qué no hacemos:** `skip`, `xfail` ni reintentos automáticos de la prueba. Cualquiera de las tres esconde una fuga de datos.

Impacto real ahora: **ninguno sobre personas**. Tenemos 0 clientes y solo datos inventados (D-011). Pero si esto llegara a la puerta L2 con datos reales, sería un incidente de confidencialidad que habría que notificar. Por eso se para aquí.

---

## 5. Lo que queda para un socio

- [ ] Decidir entre el plan A y el plan B para mañana.
- [ ] Revisar y fusionar el arreglo. La oficina no publica en main.
- [ ] Aprobar esta entrada propuesta para DECISIONS.md (estado **propuesta**, número [POR CONFIRMAR]):
  > **D-0XX · [fecha POR CONFIRMAR]** · El contexto de cliente en PostgreSQL se fija solo con `SET LOCAL`/`set_config(..., true)` dentro de la transacción de la petición. La conexión se limpia al volver al grupo, RLS falla cerrado y el rol de la aplicación no tiene `BYPASSRLS`. Una prueba de aislamiento entre clientes nunca se salta ni se marca como `xfail`. **Motivo:** fuga detectada con `SET` de sesión en un grupo de conexiones (datos inventados). **Estado:** propuesta.
- [ ] Que Seguridad (`sec`) revise el modelo de amenazas de aislamiento: segunda conexión, tareas en segundo plano y rol de base de datos.

**Pendiente de confirmar para cerrar el cálculo:** el controlador de PostgreSQL y el gestor del grupo que usamos, si hay RLS o el filtro va en las consultas, y si existen tareas en segundo plano que consulten la base de datos.
