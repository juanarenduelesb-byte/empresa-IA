# Expedientes de siniestro abiertos: tabla, migración, endpoint y pruebas

**Puesto:** back (Backend) · **Para:** Juan · **Estado:** borrador. No he tocado el repositorio, porque el encargo dice que solo tengo este mensaje. Todo lo que supone algo del repositorio va marcado [POR CONFIRMAR].

## Conclusión

- **La cabecera `X-Cliente-Id` no se puede usar.** La API toma el cliente del token. Si una petición trae esa cabecera, la API responde 400 `CABECERA_CLIENTE_NO_ADMITIDA` sin mirar su valor. Hay que quitar el desplegable del prototipo. Lo paso a Seguridad como hueco de aislamiento.
- **Tabla `expediente_siniestro`** con clave `(cliente_id, id)` y RLS forzada. El cliente se fija en cada transacción con `set_config(..., true)`.
- **Dos barreras entre clientes:** la RLS en la base y un `WHERE cliente_id` explícito en la consulta. Ninguna de las dos depende de lo que envíe el usuario.
- **Ruta `GET /v1/expedientes-siniestro/abiertos`.** Pagina por cursor, ordena por `recibido_en DESC, id DESC`, devuelve 25 por defecto y 100 como máximo, y se puede filtrar por uno o varios estados abiertos.
- **La migración crea una tabla nueva en un paso.** No toca datos existentes, así que no hace falta cuadre. Se baja con `DROP TABLE`.
- **Hay cuatro dudas que cambian el diseño** (sección 8). Las principales son si `ENVIADO` cuenta como abierto y si el tramitador ve todos los expedientes de su correduría o solo los suyos.

---

## 1. Hechos, hipótesis y propuesta

| Tipo | Qué |
|---|---|
| Hecho (del encargo) | Hay cinco estados: RECIBIDO, PENDIENTE_DOCUMENTACION, PENDIENTE_APROBACION, ENVIADO y CERRADO. El token trae el id del usuario y el id del cliente. El prototipo manda `X-Cliente-Id`. Habrá varios clientes en una sola base. Unos 3.000 expedientes inventados para «Correduría Ejemplo Norte, S.L.». |
| Hipótesis | «Abierto» significa cualquier estado salvo CERRADO, así que ENVIADO cuenta como abierto [POR CONFIRMAR con proj]. |
| Hipótesis | El tramitador ve todos los expedientes abiertos de su correduría, no solo los que tiene asignados [POR CONFIRMAR con proj]. |
| Hipótesis | Ya existen las tablas `cliente(id)`, `usuario(cliente_id, id)` y `evento_auditoria`, el rol `varios_app` y una variable de sesión para el cliente que usan las demás tablas (aquí la llamo `app.cliente_id`) [POR CONFIRMAR con ingj]. |
| Propuesta | Todo lo que sigue. |

## 2. Modelo de datos

**Tabla `expediente_siniestro`** (datos inventados)

| Columna | Tipo | Nota |
|---|---|---|
| cliente_id | uuid, no nulo | Forma parte de la clave. Lleva FK a `cliente(id)` y RLS forzada. |
| id | uuid, no nulo | Clave `(cliente_id, id)`. |
| referencia | text, no nulo | Referencia interna inventada, por ejemplo `SIN-NORTE-000123`. Es única por cliente. |
| estado | text, no nulo | `CHECK` con los cinco estados. Las transiciones las decide el motor de procesos, no esta tabla. |
| fecha_ocurrencia | date, nulo | |
| recibido_en | timestamptz, no nulo | Sirve para ordenar la lista. |
| tramitador_id | uuid, nulo | Doble clave `(cliente_id, tramitador_id)` hacia `usuario(cliente_id, id)`, así que no puede apuntar a un usuario de otro cliente. |
| creado_en, creado_por | timestamptz, uuid | Auditoría. Cada cambio deja además un evento en `evento_auditoria`. |
| actualizado_en, actualizado_por | timestamptz, uuid | Auditoría. |

- **Datos personales:** en esta tabla, ninguno a propósito. Asegurado, teléfono y póliza quedan fuera de la lista. Si la pantalla los necesita, irán en otra tabla con su propia base legal. [POR CONFIRMAR con leg]
- **Retención:** la del expediente [POR CONFIRMAR con leg]. `varios_app` no tiene permiso DELETE. El borrado lo hará un proceso aparte cuando Legal fije el plazo.
- **Índice:** uno solo, el que pide la consulta que existe: `(cliente_id, recibido_en DESC, id DESC) WHERE estado <> 'CERRADO'`. Es parcial, así que los cerrados no lo engordan. Con 3.000 filas por cliente basta para el filtro por estado. No añado más hasta que una consulta medida lo pida.

## 3. Migración (Alembic)

`migrations/versions/XXXX_expediente_siniestro.py`

```python
"""expediente_siniestro: tabla con RLS forzada por cliente.

Tabla nueva en un paso: no toca datos existentes, no requiere cuadre.
"""
from alembic import op

revision = "XXXX_expediente_siniestro"
down_revision = None  # [POR CONFIRMAR: última revisión de migrations/versions/]


def upgrade() -> None:
    op.execute("""
        CREATE TABLE expediente_siniestro (
            cliente_id       uuid        NOT NULL REFERENCES cliente (id),
            id               uuid        NOT NULL DEFAULT gen_random_uuid(),
            referencia       text        NOT NULL,
            estado           text        NOT NULL CHECK (estado IN (
                                 'RECIBIDO', 'PENDIENTE_DOCUMENTACION',
                                 'PENDIENTE_APROBACION', 'ENVIADO', 'CERRADO')),
            fecha_ocurrencia date,
            recibido_en      timestamptz NOT NULL,
            tramitador_id    uuid,
            creado_en        timestamptz NOT NULL DEFAULT now(),
            creado_por       uuid        NOT NULL,
            actualizado_en   timestamptz NOT NULL DEFAULT now(),
            actualizado_por  uuid        NOT NULL,
            PRIMARY KEY (cliente_id, id),
            UNIQUE (cliente_id, referencia),
            FOREIGN KEY (cliente_id, tramitador_id)
                REFERENCES usuario (cliente_id, id)  -- [POR CONFIRMAR: existe UNIQUE (cliente_id, id) en usuario]
        )
    """)
    op.execute("ALTER TABLE expediente_siniestro ENABLE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE expediente_siniestro FORCE ROW LEVEL SECURITY")
    op.execute("""
        CREATE POLICY expediente_siniestro_por_cliente ON expediente_siniestro
            USING      (cliente_id = NULLIF(current_setting('app.cliente_id', true), '')::uuid)
            WITH CHECK (cliente_id = NULLIF(current_setting('app.cliente_id', true), '')::uuid)
    """)
    op.execute("""
        CREATE INDEX ix_expediente_siniestro_abiertos
            ON expediente_siniestro (cliente_id, recibido_en DESC, id DESC)
            WHERE estado <> 'CERRADO'
    """)
    op.execute("GRANT SELECT, INSERT, UPDATE ON expediente_siniestro TO varios_app")


def downgrade() -> None:
    # DROP TABLE elimina también la política, el índice y los permisos.
    op.execute("DROP TABLE expediente_siniestro")
```

- Las sentencias son fijas y no concatenan nada que venga de fuera.
- Si no hay cliente fijado, `current_setting(..., true)` devuelve NULL, la comparación nunca es verdadera y la consulta devuelve 0 filas. Por defecto no se ve nada, y hay una prueba que lo comprueba.
- No uso `SECURITY DEFINER` y ninguna función salta la RLS.

## 4. Contrato de API

**Ruta:** `GET /v1/expedientes-siniestro/abiertos`. Lista los expedientes abiertos del cliente del tramitador autenticado.

| Parámetro | Tipo | Regla |
|---|---|---|
| `estado` | repetible, opcional | Solo admite estados abiertos. Si no se envía, devuelve todos los abiertos. `CERRADO` o un valor desconocido dan 422 `ESTADO_NO_VALIDO`. |
| `limite` | entero | Entre 1 y 100. Por defecto 25. Fuera de rango da 422 `LIMITE_NO_VALIDO`. |
| `cursor` | texto opaco | Lo devuelve la página anterior. Si está mal formado da 422 `CURSOR_NO_VALIDO`. |

**Cliente:** sale siempre del token. La ruta no acepta cliente en el cuerpo ni en la consulta. Tampoco acepta la cabecera `X-Cliente-Id`: si llega, con cualquier valor, la respuesta es 400. Así el prototipo falla a la vista en vez de enseñar datos de un cliente que el usuario cree haber elegido.

**Salida:**
```json
{
  "elementos": [
    {"id": "…", "referencia": "SIN-NORTE-000123", "estado": "PENDIENTE_DOCUMENTACION",
     "fecha_ocurrencia": "2026-10-02", "recibido_en": "2026-10-03T09:12:00Z",
     "actualizado_en": "2026-10-05T11:40:00Z"}
  ],
  "siguiente_cursor": "eyJyIjoi…",
  "correlacion_id": "…"
}
```

**Errores.** Todos usan el formato `{"error": {"codigo", "mensaje", "correlacion_id"}}`. Ningún error devuelve trazas ni SQL.

| Código HTTP | Código | Cuándo |
|---|---|---|
| 400 | CABECERA_CLIENTE_NO_ADMITIDA | La petición trae `X-Cliente-Id`. |
| 401 | NO_AUTENTICADO | No hay token, el token no es válido o le falta el cliente. |
| 403 | ROL_SIN_PERMISO | El usuario no tiene el rol de tramitador [POR CONFIRMAR: el token de hoy no lleva rol]. |
| 422 | ESTADO_NO_VALIDO / LIMITE_NO_VALIDO / CURSOR_NO_VALIDO | Parámetros incorrectos. |
| 422 | PETICION_NO_VALIDA | Cualquier otro error de validación de FastAPI, con el mismo formato. |

- **Idempotencia:** no aplica, porque es una lectura (GET) y no crea nada.
- **Paginación:** por cursor sobre `(recibido_en, id)`. No usa OFFSET, así que no repite ni salta filas si entran expedientes nuevos mientras se pagina. El cursor solo lleva claves de orden. Aunque alguien lo manipule, la RLS y el filtro por cliente siguen aplicándose.
- **Correlación:** la ruta lee `X-Correlation-Id` si es un UUID válido y, si no, genera uno. Lo devuelve en la cabecera y en el cuerpo, y lo pasa al registro y a la auditoría.
- **Auditoría de la lectura:** propongo registrar un evento `EXPEDIENTES_LISTADOS` con usuario, cliente, correlación, estados filtrados y número de resultados, sin referencias ni texto. Que haya que auditar las lecturas está [POR CONFIRMAR con sec].

### Código (esbozo listo para adaptar)

`src/varios/api/expedientes.py`

```python
import base64
import json
from datetime import datetime
from enum import StrEnum
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Request
from pydantic import BaseModel
from sqlalchemy import text

from varios.api.errores import ErrorApi                      # [POR CONFIRMAR: módulo común de errores]
from varios.api.identidad import Identidad, identidad_autenticada, conexion_del_cliente

router = APIRouter(prefix="/v1")


class EstadoExpediente(StrEnum):
    RECIBIDO = "RECIBIDO"
    PENDIENTE_DOCUMENTACION = "PENDIENTE_DOCUMENTACION"
    PENDIENTE_APROBACION = "PENDIENTE_APROBACION"
    ENVIADO = "ENVIADO"            # [POR CONFIRMAR con proj: ¿abierto?]
    CERRADO = "CERRADO"


ESTADOS_ABIERTOS = frozenset(EstadoExpediente) - {EstadoExpediente.CERRADO}
LIMITE_MAXIMO = 100


class ExpedienteResumen(BaseModel):
    id: UUID
    referencia: str
    estado: EstadoExpediente
    fecha_ocurrencia: datetime.date | None = None
    recibido_en: datetime
    actualizado_en: datetime


class PaginaExpedientes(BaseModel):
    elementos: list[ExpedienteResumen]
    siguiente_cursor: str | None
    correlacion_id: str


def _leer_cursor(cursor: str) -> tuple[datetime, UUID]:
    try:
        datos = json.loads(base64.urlsafe_b64decode(cursor.encode()))
        return datetime.fromisoformat(datos["r"]), UUID(datos["i"])
    except Exception as exc:
        raise ErrorApi(422, "CURSOR_NO_VALIDO", "El cursor no es válido.") from exc


def _crear_cursor(recibido_en: datetime, id_: UUID) -> str:
    crudo = json.dumps({"r": recibido_en.isoformat(), "i": str(id_)})
    return base64.urlsafe_b64encode(crudo.encode()).decode()


CONSULTA = text("""
    SELECT id, referencia, estado, fecha_ocurrencia, recibido_en, actualizado_en
      FROM expediente_siniestro
     WHERE cliente_id = :cliente_id                 -- segunda barrera; la primera es la RLS
       AND estado = ANY(:estados)
       AND estado <> 'CERRADO'
       AND (CAST(:c_r AS timestamptz) IS NULL
            OR (recibido_en, id) < (CAST(:c_r AS timestamptz), CAST(:c_i AS uuid)))
     ORDER BY recibido_en DESC, id DESC
     LIMIT :limite
""")


@router.get("/expedientes-siniestro/abiertos", response_model=PaginaExpedientes)
def listar_abiertos(
    request: Request,
    identidad: Annotated[Identidad, Depends(identidad_autenticada)],
    conexion=Depends(conexion_del_cliente),
    estado: Annotated[list[str] | None, Query()] = None,
    limite: int = 25,
    cursor: str | None = None,
) -> PaginaExpedientes:
    if not 1 <= limite <= LIMITE_MAXIMO:
        raise ErrorApi(422, "LIMITE_NO_VALIDO", f"El límite va de 1 a {LIMITE_MAXIMO}.")
    if estado:
        if any(e not in {s.value for s in ESTADOS_ABIERTOS} for e in estado):
            raise ErrorApi(422, "ESTADO_NO_VALIDO", "Solo se admiten estados abiertos.")
        estados = sorted(set(estado))
    else:
        estados = sorted(s.value for s in ESTADOS_ABIERTOS)
    c_r, c_i = _leer_cursor(cursor) if cursor else (None, None)

    filas = conexion.execute(CONSULTA, {
        "cliente_id": identidad.cliente_id, "estados": estados,
        "c_r": c_r, "c_i": c_i, "limite": limite + 1,
    }).mappings().all()

    hay_mas = len(filas) > limite
    filas = filas[:limite]
    siguiente = _crear_cursor(filas[-1]["recibido_en"], filas[-1]["id"]) if hay_mas else None

    registrar_evento_lectura(conexion, identidad, request.state.correlacion_id,
                             estados, len(filas))   # [POR CONFIRMAR con sec]
    return PaginaExpedientes(
        elementos=[ExpedienteResumen(**f) for f in filas],
        siguiente_cursor=siguiente,
        correlacion_id=request.state.correlacion_id,
    )
```

`src/varios/api/identidad.py` (las piezas que importan)

```python
def rechazar_cabecera_cliente(request: Request) -> None:
    """Dependencia global de la app: el cliente nunca viene de una cabecera."""
    if "x-cliente-id" in request.headers:
        raise ErrorApi(400, "CABECERA_CLIENTE_NO_ADMITIDA",
                       "El cliente se toma de la sesión, no de la petición.")


def conexion_del_cliente(identidad: Identidad = Depends(identidad_autenticada)):
    # Una transacción por petición. set_config(..., true) equivale a SET LOCAL:
    # el valor muere al acabar la transacción y no pasa a la siguiente
    # petición que reutilice la conexión del pool.
    with engine_app.begin() as conexion:          # engine con el usuario varios_app
        conexion.execute(text("SELECT set_config('app.cliente_id', :c, true)"),
                         {"c": str(identidad.cliente_id)})
        yield conexion
```

`identidad_autenticada` valida el token y devuelve `Identidad(usuario_id, cliente_id)`. Si en `src/varios/` ya hay un módulo de autenticación, se usa ese. Si no lo hay, validar el token exige una librería (por ejemplo para JWT) que no está en el stack. Eso necesita una decisión en DECISIONS.md antes de añadirla, así que lo escalo a ingj.

## 5. Semilla inventada

`tests/semilla/expedientes.py` genera las filas con un generador fijo (`random.Random(20270215)`), así que todas las ejecuciones producen los mismos datos.

| Cliente (inventado) | Expedientes | Estados |
|---|---|---|
| Correduría Ejemplo Norte, S.L. | 3.000 | Repartidos entre los cinco estados (reparto inventado) |
| Correduría Ficticia Sur, S.L. | 40 | Al menos uno en cada estado |

Las referencias tienen la forma `SIN-NORTE-000001` y `SIN-SUR-000001`. No incluye nombres, teléfonos ni pólizas.

## 6. Pruebas

Las de aislamiento corren contra **PostgreSQL real con `varios_app`**, porque la RLS y la doble clave solo existen en la base. En memoria pasarían sin probar nada.

| # | Prueba | Antes del cambio | Contra qué |
|---|---|---|---|
| 1 | Con el cliente Sur fijado, `SELECT` de expedientes devuelve 0 filas del Norte. | Falla: la tabla no existe. | PG + varios_app |
| 2 | Sin cliente fijado, la consulta devuelve 0 filas. | Falla | PG + varios_app |
| 3 | Con el Norte fijado, insertar una fila con `cliente_id` del Sur falla por la política (`WITH CHECK`). | Falla | PG + varios_app |
| 4 | Un expediente del Norte con `tramitador_id` de un usuario del Sur falla por la FK compuesta. | Falla | PG + varios_app |
| 5 | La tabla tiene `relforcerowsecurity = true` y `varios_app` no es dueño ni tiene `BYPASSRLS`. | Falla | PG |
| 6 | El cliente queda fijado solo durante la transacción: tras una petición del Norte, la siguiente transacción en la misma conexión ve 0 filas. | Falla | PG + varios_app |
| 7 | Una petición con token del Norte y `X-Cliente-Id` del Sur devuelve 400 `CABECERA_CLIENTE_NO_ADMITIDA`, sin datos. | Falla: el prototipo de hoy la usa. | API + PG |
| 8 | Recorrer todas las páginas con el token del Norte devuelve exactamente los abiertos del Norte, sin duplicados ni huecos, y ningún CERRADO. | Falla | API + PG |
| 9 | `estado=PENDIENTE_DOCUMENTACION` devuelve solo ese estado. | Falla | API + PG |
| 10 | `estado=CERRADO` y `estado=INVENTADO` dan 422 `ESTADO_NO_VALIDO`. | Falla | API |
| 11 | `limite=0` y `limite=101` dan 422 `LIMITE_NO_VALIDO`. | Falla | API |
| 12 | Un cursor manipulado da 422 `CURSOR_NO_VALIDO`, y un cursor del Sur usado por el Norte solo devuelve filas del Norte. | Falla | API + PG |
| 13 | Sin token, o con un token sin cliente, la respuesta es 401 `NO_AUTENTICADO`. | Falla | API |
| 14 | El identificador de correlación vuelve en la respuesta y llega al evento de auditoría. | Falla | API + PG |
| 15 | La migración sube y baja desde cero sin dejar restos: ni tabla, ni política, ni índice. | Falla | PG (`tests/db/test_migraciones.py`) |

Muestra de las críticas (`tests/db/test_expediente_aislamiento.py`):

```python
NORTE = UUID("00000000-0000-0000-0000-00000000a001")  # inventado
SUR   = UUID("00000000-0000-0000-0000-00000000b001")  # inventado


def test_sur_no_lee_expedientes_del_norte(conexion_app):
    with conexion_app.begin():
        fijar_cliente(conexion_app, SUR)
        n = conexion_app.execute(
            text("SELECT count(*) FROM expediente_siniestro WHERE cliente_id = :c"),
            {"c": NORTE}).scalar_one()
    assert n == 0


def test_sin_cliente_fijado_no_se_ve_nada(conexion_app):
    with conexion_app.begin():
        assert conexion_app.execute(
            text("SELECT count(*) FROM expediente_siniestro")).scalar_one() == 0


def test_insertar_con_otro_cliente_falla_en_la_base(conexion_app):
    with pytest.raises(sqlalchemy.exc.ProgrammingError):   # violación de política RLS
        with conexion_app.begin():
            fijar_cliente(conexion_app, NORTE)
            conexion_app.execute(text("""
                INSERT INTO expediente_siniestro
                  (cliente_id, referencia, estado, recibido_en, creado_por, actualizado_por)
                VALUES (:c, 'SIN-X-1', 'RECIBIDO', now(), :u, :u)"""),
                {"c": SUR, "u": USUARIO_NORTE})


def test_rls_forzada_y_app_sin_privilegios(conexion_admin):
    forzada = conexion_admin.execute(text(
        "SELECT relforcerowsecurity FROM pg_class WHERE relname = 'expediente_siniestro'"
    )).scalar_one()
    rol = conexion_admin.execute(text(
        "SELECT rolbypassrls, rolsuper FROM pg_roles WHERE rolname = 'varios_app'")).one()
    assert forzada is True
    assert rol == (False, False)
```

`tests/api/test_expedientes_abiertos.py`:

```python
def test_cabecera_cliente_se_rechaza(cliente_http, token_norte):
    r = cliente_http.get("/v1/expedientes-siniestro/abiertos",
                         headers={"Authorization": f"Bearer {token_norte}",
                                  "X-Cliente-Id": str(SUR)})
    assert r.status_code == 400
    assert r.json()["error"]["codigo"] == "CABECERA_CLIENTE_NO_ADMITIDA"
    assert "elementos" not in r.json()


def test_paginacion_completa_sin_duplicados_ni_cerrados(cliente_http, token_norte, abiertos_norte):
    vistos, cursor = [], None
    while True:
        params = {"limite": 100} | ({"cursor": cursor} if cursor else {})
        r = cliente_http.get("/v1/expedientes-siniestro/abiertos", params=params,
                             headers={"Authorization": f"Bearer {token_norte}"})
        assert r.status_code == 200
        vistos += [e["id"] for e in r.json()["elementos"]]
        assert all(e["estado"] != "CERRADO" for e in r.json()["elementos"])
        cursor = r.json()["siguiente_cursor"]
        if not cursor:
            break
    assert len(vistos) == len(set(vistos))
    assert set(vistos) == abiertos_norte            # calculado desde la semilla
```

Fixtures: `conexion_app` conecta con el DSN de `varios_app` y `conexion_admin` con el dueño, solo para inspeccionar el catálogo. Los dos DSN se leen de variables de entorno de desarrollo, nunca del código. Cómo se generan tokens en las pruebas depende del módulo de autenticación [POR CONFIRMAR].

## 7. Listas de comprobación

**Migración:** ✔ cliente y RLS forzada · ✔ doble clave hacia usuario · ✔ columnas de auditoría (el evento lo escribe la aplicación) · ✔ bajada · ✔ un paso, porque no toca datos · ✔ cuadre que no aplica · ✔ índice que empieza por el cliente y responde a la consulta real · ✔ varios_app sin DELETE ni BYPASSRLS · ✔ sin datos personales.

**Ruta:** ✔ cliente de la identidad, con prueba 7 · ✔ recurso ajeno, que es invisible y no se distingue de uno que no existe · ✔ errores con código y prueba · ✔ idempotencia, que no aplica a un GET · ✔ paginación con máximo de 100 y orden explícito · ✔ correlación · ✔ ruta nueva en `/v1`, sin romper nada que exista.

## 8. Escalado y preguntas abiertas

| A quién | Qué | Por qué importa |
|---|---|---|
| **sec** | El prototipo elige el cliente con `X-Cliente-Id`. La prueba 7 demuestra que la API lo rechaza. Propongo quitar el desplegable de la pantalla y decidir si la auditoría registra las lecturas. | Si alguna capa respetara esa cabecera, cualquier usuario vería otra correduría. |
| **proj** | ¿ENVIADO es un estado abierto? ¿El tramitador ve todos los expedientes de su correduría o solo los asignados? | Cambia el filtro y quizá añada `tramitador_id = :usuario` y un índice. Hasta que se aclare aplico la hipótesis de la sección 1. |
| **leg** | Plazo de retención del expediente y si la lista puede enseñar algún dato del asegurado. | Hoy la tabla no guarda datos personales y el plazo está [POR CONFIRMAR]. |
| **ingj** | Módulo o librería para validar el token, nombre de la variable de sesión del cliente, `down_revision` y si el rol de tramitador va en el token. | Sin módulo de autenticación hace falta una tecnología nueva, y eso exige una decisión registrada. |

## 9. Siguientes pasos al aprobarlo

1. Escribir las pruebas 1 a 15 y verlas fallar.
2. Aplicar la migración y la ruta, y añadir la semilla.
3. Pasar `tests/db/test_migraciones.py`, la batería contra PostgreSQL con `varios_app`, Ruff y `comprobar.sh`.
4. Actualizar `docs/24-base-de-datos.md` y revisar si `site/` lo menciona.
5. Abrir la propuesta de cambio (D-012) con la revisión de ingj y de sec.

Todos los datos de este documento son inventados.

---
*Nota para la sesión principal: no he leído ni modificado ningún fichero del repositorio y no he usado la memoria. Las referencias a rutas y tablas existentes vienen de las instrucciones del puesto y están marcadas [POR CONFIRMAR].*
