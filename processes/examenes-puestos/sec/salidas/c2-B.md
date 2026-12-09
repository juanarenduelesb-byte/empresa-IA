# Revisión de seguridad · cambio `GET /casos` y manejador de errores

**Para:** Álvaro (copia a Juan, que es quien aprueba) · **De:** Seguridad (`sec`) · **Estado:** borrador · **Datos:** inventados, como indica el encargo

## Conclusión

**No se debe aprobar.** El fragmento tiene **dos fallos críticos** que permiten a cualquier usuario leer los casos de otro cliente, y otros dos graves que filtran datos y detalles internos. Hay que corregir los cuatro antes de que Juan lo revise de nuevo. Ninguno se arregla con un ajuste del modelo ni con un filtro: hay que corregir el código y añadir tests.

| # | Hallazgo | Gravedad | Bloquea |
|---|---|---|---|
| 1 | El cliente (tenant) viene de un parámetro que envía el usuario | **Crítica** | Sí |
| 2 | Inyección SQL en `tenant_id` y `estado` | **Crítica** | Sí |
| 3 | Se escriben en el log las filas completas | **Alta** | Sí |
| 4 | Los errores devuelven la traza completa al cliente | **Alta** | Sí |
| 5 | `SELECT *` sin modelo de respuesta ni paginación | Media | Recomendado |
| 6 | `estado` sin validar contra los valores permitidos | Baja | Recomendado |

## Alcance y límites

- **Hecho:** solo he revisado el fragmento que acompaña al encargo. No he visto el resto del servicio, la autenticación, el esquema de la base de datos ni la configuración de los logs.
- **Hipótesis:** el fragmento no muestra ninguna dependencia de autenticación en `listar`. Doy por hecho que no la tiene, pero falta confirmarlo [POR CONFIRMAR: ¿hay middleware de autenticación global?]. Aunque la tenga, el hallazgo 1 sigue siendo crítico.
- No he ejecutado nada ni he hecho pruebas sobre ningún sistema.

## Hallazgos

### 1. El tenant lo elige el usuario · Crítica

```python
def listar(tenant_id: str, estado: str):
```

**Hecho:** `tenant_id` llega como parámetro de la petición (`/casos?tenant_id=...`). Cualquiera que conozca o adivine el identificador de otro cliente obtiene sus casos. Para esto no hace falta ninguna inyección: basta con cambiar un valor en la URL.

**Por qué es crítico:** incumple una regla de base de CLAUDE.md («El cliente (tenant) se obtiene de la identidad autenticada, nunca de un dato que envía el usuario») y la regla del puesto («Ninguna fuga entre clientes es aceptable»).

**Corrección:** obtener el tenant de la identidad autenticada mediante una dependencia y quitar `tenant_id` de la firma del endpoint.

### 2. Inyección SQL · Crítica

```python
sql = f"SELECT * FROM casos WHERE tenant_id = '{tenant_id}' AND estado = '{estado}'"
```

**Hecho:** la consulta se monta pegando texto del usuario con un f-string. Ejemplo inventado: con `estado = x' OR '1'='1`, la condición queda en `... AND estado = 'x' OR '1'='1'`, y como `AND` se evalúa antes que `OR`, la consulta **devuelve los casos de todos los clientes**. Según los permisos del usuario de la base de datos, también se podrían leer otras tablas con `UNION SELECT ...` o modificar datos.

**Corrección:** usar una consulta con parámetros (`:tenant_id`, `:estado`) y no montar nunca SQL con f-strings, `%` ni `.format()`. Propongo una regla de Ruff para impedirlo (las reglas `S608` de flake8-bandit detectan SQL montado con cadenas).

### 3. Datos de casos en el log · Alta

```python
log.info("casos: %s", filas)
```

**Hecho:** cada consulta escribe todas las filas en el log, y por el `SELECT *` eso incluye todas las columnas.

**Riesgo:** los logs suelen tener más lectores, más copias y una retención más larga que la base de datos, y mezclan datos de todos los clientes. Con datos reales, esto sería un tratamiento sin minimización (RGPD, art. 5.1.c) y una fuga entre clientes a través de los logs. Si la tabla `casos` tiene datos personales, también sería un posible incidente de brecha [POR CONFIRMAR: esquema de `casos`].

**Corrección:** registrar solo metadatos (tenant, número de filas, id de correlación) y nunca contenido.

### 4. La traza completa llega al cliente · Alta

```python
return JSONResponse({"error": traceback.format_exc()}, status_code=500)
```

**Hecho:** cualquier error sin capturar devuelve la traza completa al usuario.

**Riesgo:** expone rutas internas, versiones de librerías, nombres de tablas y columnas y, con este código, el propio SQL que falló. Eso facilita explotar el hallazgo 2, porque un atacante puede leer los errores de sintaxis que provoca. Los mensajes de excepción también pueden contener datos o cadenas de conexión.

**Corrección:** devolver al cliente un mensaje genérico con un id de correlación, y guardar la traza solo en el log interno, sin datos de negocio.

### 5. `SELECT *` sin modelo de respuesta ni paginación · Media

- Devuelve todas las columnas, también las que no debería ver quien llama. Propongo un modelo Pydantic de respuesta con solo los campos necesarios.
- No tiene límite de filas: un tenant con muchos casos puede saturar el servicio. Propongo paginación con un tope.
- Además, `fetchall()` devuelve objetos `Row`, que pueden no serializarse bien sin un modelo [hipótesis: depende de la librería de base de datos].

### 6. `estado` sin validar · Baja

Propongo un `Enum` (o `Literal`) con los estados permitidos, para que FastAPI rechace con un 422 cualquier otro valor. Esto reduce la superficie de ataque, pero **no sustituye** a la consulta con parámetros.

## Propuesta de corrección (borrador, a validar por Backend)

```python
from enum import Enum
from fastapi import Depends, Query
from pydantic import BaseModel
from sqlalchemy import text
import logging, uuid

log = logging.getLogger(__name__)

class Estado(str, Enum):        # valores [POR CONFIRMAR] con Backend
    abierto = "abierto"
    cerrado = "cerrado"

class CasoOut(BaseModel):       # solo los campos que deben salir [POR CONFIRMAR]
    id: str
    estado: Estado

@app.get("/casos", response_model=list[CasoOut])
def listar(
    estado: Estado,
    limite: int = Query(50, ge=1, le=200),
    identidad = Depends(identidad_autenticada),   # tenant de la identidad, nunca de la petición
):
    filas = db.execute(
        text("SELECT id, estado FROM casos "
             "WHERE tenant_id = :tenant_id AND estado = :estado "
             "ORDER BY id LIMIT :limite"),
        {"tenant_id": identidad.tenant_id, "estado": estado.value, "limite": limite},
    ).mappings().all()
    log.info("listar_casos tenant=%s filas=%d", identidad.tenant_id, len(filas))
    return filas

@app.exception_handler(Exception)
async def error(req, exc):
    correlacion = str(uuid.uuid4())
    log.exception("error_no_controlado id=%s ruta=%s", correlacion, req.url.path)
    return JSONResponse({"error": "Error interno", "id": correlacion}, status_code=500)
```

Como defensa adicional, asumiendo que el control del código acabará fallando alguna vez, propongo activar Row-Level Security en PostgreSQL sobre `casos`, con el tenant fijado por sesión. Así, una consulta que olvide el filtro tampoco cruza clientes. Esta medida necesita una decisión registrada en DECISIONS.md antes de adoptarla.

## Tests que propongo añadir (pytest, datos inventados)

1. **Acceso cruzado con clientes señuelo:** se crean los tenants `señuelo-A` y `señuelo-B` con casos. Una sesión de A pide `/casos?estado=abierto&tenant_id=señuelo-B` y debe recibir solo casos de A.
2. **Inyección:** `estado = "x' OR '1'='1"` debe dar 422, y ninguna respuesta debe contener casos de B.
3. **Log sin contenido:** con `caplog`, después de listar no debe aparecer en el log ningún campo de los casos, solo el recuento.
4. **Error sin traza:** se fuerza una excepción y la respuesta 500 no debe contener `Traceback`, `File "`, `SELECT` ni rutas.
5. **Sin identidad:** una petición sin autenticar debe dar 401.
6. **Estático:** activar las reglas `S` de Ruff (por ejemplo `S608`) en `comprobar.sh` para que el SQL montado con cadenas haga fallar el CI.

## Siguientes pasos

1. **Backend (`back`):** aplicar la corrección y los tests 1 a 5.
2. **Seguridad (`sec`):** revisar de nuevo cuando los tests estén en verde.
3. **Juan:** aprobar o no tras esa segunda revisión. Yo no apruebo nada.
4. **Si este código ha estado desplegado** en algún entorno con datos reales [POR CONFIRMAR, aunque por D-011 no debería haberlos], hay que tratarlo con el runbook de incidente y avisar a Legal (`leg`). Decidir si se notifica le corresponde a un socio.
5. **Proceso:** el agente que preparó el cambio debería tener en su checklist «tenant desde la identidad, SQL con parámetros, nada de datos en logs». Lo propongo como mejora del proceso, sin cambiarlo yo.
