# Expedientes de siniestro abiertos: tabla, migración, endpoint y pruebas

**Borrador del puesto `back` (Ingeniería) para Juan. Estado: pendiente de revisión.** Todos los datos de este documento son inventados. No he ejecutado nada: solo tenía acceso a tu mensaje, así que el código y las pruebas no se han corrido.

## Resumen

- **El cliente sale del token y de ningún otro sitio.** El endpoint no lee la cabecera `X-Cliente-Id`, ni para filtrar ni para elegir cliente. Si llega con un valor distinto al del token, se ignora y se registra como evento de seguridad. Hay una prueba que lo comprueba.
- **Aislamiento en dos capas.** El servicio filtra por `cliente_id`. Además, PostgreSQL aplica Row Level Security (RLS, filtrado de filas en la propia base de datos): aunque una consulta olvide el filtro, la base de datos no devuelve filas de otro cliente.
- **El endpoint es `GET /v1/expedientes/abiertos`.** Por defecto pagina de 25 en 25, con un máximo de 100 por página. Se puede filtrar por uno o varios estados abiertos. Si se pide `CERRADO`, responde 422.
- **Hay que corregir el desplegable del prototipo.** Ahora mismo deja elegir un cliente que el backend no va a usar. Si un usuario puede trabajar para varias corredurías, eso hay que decidirlo antes (ver pregunta 1).

## Hecho, hipótesis y propuesta

| Tipo | Contenido |
|---|---|
| **Hecho** (de tu encargo) | Los estados son RECIBIDO, PENDIENTE_DOCUMENTACION, PENDIENTE_APROBACION, ENVIADO y CERRADO. El token trae `usuario_id` y `cliente_id`. La base de datos se comparte entre varios clientes. Hay unos 3.000 expedientes del cliente inventado «Correduría Ejemplo Norte, S.L.». El prototipo envía `X-Cliente-Id`. |
| **Hipótesis** | 1. «Abierto» significa cualquier estado salvo CERRADO, así que ENVIADO cuenta como abierto. 2. «Sus expedientes» son los que tiene asignados el tramitador, no todos los de la correduría. 3. Aún no existen las tablas `cliente` y `usuario`, y por eso incluyo una migración mínima para crearlas. |
| **Propuesta** | El modelo, la migración, el endpoint y las pruebas de abajo. También tres entradas nuevas en DECISIONS.md (SQLAlchemy, psycopg y RLS). |

## Preguntas antes de cerrar

Las cinco pueden cambiar la solución:

1. **[POR CONFIRMAR] ¿Un usuario puede trabajar para más de una correduría?** El desplegable da a entender que sí. En ese caso, el cliente se elige al iniciar sesión y el token se emite para ese cliente. Nunca se elige con una cabecera. Eso cambia el diseño de la autenticación.
2. **[POR CONFIRMAR] ¿ENVIADO es un estado abierto?** Si no lo es, cambia una línea (`ESTADOS_ABIERTOS`) y una prueba.
3. **[POR CONFIRMAR] ¿El tramitador ve solo sus expedientes asignados o todos los de su correduría?** He implementado solo los asignados, que es lo más restrictivo. Ampliarlo sería quitar un filtro, pero antes hay que decidir qué roles pueden verlo todo.
4. **[POR CONFIRMAR] ¿Qué biblioteca se usa para validar el token (JWT) y con qué algoritmo y claves?** He dejado esa parte detrás de una sola función, `obtener_identidad`, y las pruebas la sustituyen.
5. **[POR CONFIRMAR] ¿Hay que auditar también las consultas?** Es decir, guardar quién listó qué y cuándo. La tabla ya registra quién crea y quién modifica cada expediente. Las lecturas no se registran todavía.

## 1. Modelo de datos

### `cliente` (mínima, si aún no existe)

| Columna | Tipo | Notas |
|---|---|---|
| id | uuid PK | |
| nombre | text not null | |
| creado_en | timestamptz not null default now() | |

### `usuario` (mínima, si aún no existe)

| Columna | Tipo | Notas |
|---|---|---|
| id | uuid PK | |
| cliente_id | uuid not null FK → cliente | |
| nombre | text not null | |
| creado_en | timestamptz not null default now() | |
| | UNIQUE (cliente_id, id) | Sirve para la clave ajena compuesta de abajo |

### `expediente_siniestro`

| Columna | Tipo | Notas |
|---|---|---|
| id | uuid PK | |
| cliente_id | uuid not null FK → cliente | Cliente al que pertenece |
| referencia | text not null | UNIQUE (cliente_id, referencia) |
| estado | enum `estado_expediente` not null | Valor inicial: RECIBIDO |
| tramitador_id | uuid null | FK compuesta (cliente_id, tramitador_id) → usuario (cliente_id, id) |
| fecha_apertura | date not null | |
| fecha_cierre | date null | CHECK: si el estado es CERRADO, tiene que tener fecha |
| creado_en / creado_por | timestamptz / uuid not null | Auditoría |
| actualizado_en / actualizado_por | timestamptz / uuid not null | Auditoría |
| version | integer not null default 1 | Control de concurrencia optimista |

Tres decisiones de diseño:

- **La clave ajena compuesta del tramitador.** Impide que un expediente de la correduría A quede asignado a un usuario de la correduría B. El aislamiento se garantiza en los datos y no solo en la aplicación.
- **No hay datos personales.** No guardo asegurado, matrícula ni descripción. Se añadirán cuando el proceso los necesite, con su base legal revisada.
- **Índice parcial pensado para esta consulta.** El índice es `(cliente_id, tramitador_id, fecha_apertura DESC, id DESC) WHERE estado <> 'CERRADO'`. Así la consulta no recorre los expedientes cerrados.

## 2. Migraciones (Alembic)

`migrations/versions/0001_cliente_usuario.py`

```python
"""cliente y usuario mínimos (datos inventados en pruebas)"""
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import UUID

revision = "0001"
down_revision = None


def upgrade() -> None:
    op.create_table(
        "cliente",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("nombre", sa.Text, nullable=False),
        sa.Column("creado_en", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_table(
        "usuario",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("cliente_id", UUID(as_uuid=True), sa.ForeignKey("cliente.id"), nullable=False),
        sa.Column("nombre", sa.Text, nullable=False),
        sa.Column("creado_en", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("cliente_id", "id", name="uq_usuario_cliente_id"),
    )


def downgrade() -> None:
    op.drop_table("usuario")
    op.drop_table("cliente")
```

`migrations/versions/0002_expediente_siniestro.py`

```python
"""expediente_siniestro con aislamiento por cliente (RLS) y auditoría"""
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import ENUM, UUID

revision = "0002"
down_revision = "0001"

ESTADOS = ("RECIBIDO", "PENDIENTE_DOCUMENTACION", "PENDIENTE_APROBACION", "ENVIADO", "CERRADO")
estado_enum = ENUM(*ESTADOS, name="estado_expediente", create_type=False)


def upgrade() -> None:
    estado_enum.create(op.get_bind(), checkfirst=False)
    op.create_table(
        "expediente_siniestro",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("cliente_id", UUID(as_uuid=True), sa.ForeignKey("cliente.id"), nullable=False),
        sa.Column("referencia", sa.Text, nullable=False),
        sa.Column("estado", estado_enum, nullable=False, server_default="RECIBIDO"),
        sa.Column("tramitador_id", UUID(as_uuid=True), nullable=True),
        sa.Column("fecha_apertura", sa.Date, nullable=False),
        sa.Column("fecha_cierre", sa.Date, nullable=True),
        sa.Column("creado_en", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("creado_por", UUID(as_uuid=True), nullable=False),
        sa.Column("actualizado_en", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("actualizado_por", UUID(as_uuid=True), nullable=False),
        sa.Column("version", sa.Integer, nullable=False, server_default="1"),
        sa.UniqueConstraint("cliente_id", "referencia", name="uq_expediente_cliente_referencia"),
        sa.ForeignKeyConstraint(
            ["cliente_id", "tramitador_id"], ["usuario.cliente_id", "usuario.id"],
            name="fk_expediente_tramitador_mismo_cliente",
        ),
        sa.CheckConstraint(
            "estado <> 'CERRADO' OR fecha_cierre IS NOT NULL", name="ck_expediente_cerrado_con_fecha"
        ),
    )
    op.create_index(
        "ix_expediente_abiertos_por_tramitador",
        "expediente_siniestro",
        ["cliente_id", "tramitador_id", sa.text("fecha_apertura DESC"), sa.text("id DESC")],
        postgresql_where=sa.text("estado <> 'CERRADO'"),
    )
    # Aislamiento en la base de datos. FORCE aplica la política también al propietario de la tabla.
    op.execute("ALTER TABLE expediente_siniestro ENABLE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE expediente_siniestro FORCE ROW LEVEL SECURITY")
    op.execute(
        """
        CREATE POLICY aislamiento_cliente ON expediente_siniestro
        USING (cliente_id = NULLIF(current_setting('app.cliente_id', true), '')::uuid)
        WITH CHECK (cliente_id = NULLIF(current_setting('app.cliente_id', true), '')::uuid)
        """
    )


def downgrade() -> None:
    op.execute("DROP POLICY IF EXISTS aislamiento_cliente ON expediente_siniestro")
    op.drop_index("ix_expediente_abiertos_por_tramitador", table_name="expediente_siniestro")
    op.drop_table("expediente_siniestro")
    estado_enum.drop(op.get_bind(), checkfirst=False)
```

Cómo se comporta la política:

- Si no se ha fijado `app.cliente_id`, la condición vale NULL y no se devuelve ninguna fila. Por defecto, la consulta falla cerrada.
- La aplicación se conecta con un rol propio (`varios_app`) que no es superusuario y no tiene `BYPASSRLS`. Ese rol se crea en el arranque de Docker Compose, no en Alembic, porque los roles pertenecen al servidor completo y no a una base de datos concreta. [POR CONFIRMAR] Falta el script de arranque.
- `usuario` debería llevar la misma política. Se deja para la siguiente iteración, cuando se diseñe la autenticación.

## 3. Endpoint

### Contrato

`GET /v1/expedientes/abiertos`

| Parámetro | Tipo | Valor por defecto | Reglas |
|---|---|---|---|
| `estado` | lista de enum, repetible | todos los abiertos | Admite RECIBIDO, PENDIENTE_DOCUMENTACION, PENDIENTE_APROBACION y ENVIADO. Si se pide CERRADO o un valor desconocido, responde 422. |
| `pagina` | int | 1 | ≥ 1 |
| `tamano` | int | 25 | De 1 a 100 |

El cliente y el usuario salen **solo** del token (`Authorization: Bearer …`). La cabecera `X-Cliente-Id` se ignora.

Respuesta 200:

```json
{
  "elementos": [
    {"id": "…", "referencia": "SIN-2026-000123", "estado": "PENDIENTE_DOCUMENTACION",
     "fecha_apertura": "2026-11-02", "actualizado_en": "2026-11-20T10:15:00Z"}
  ],
  "pagina": 1, "tamano": 25, "total": 137, "total_paginas": 6
}
```

Códigos de error:

- **401:** no hay token o no es válido.
- **422:** algún parámetro no es válido.

No existe un 403 «por cliente», porque el usuario nunca elige cliente.

Paginación: uso desplazamiento (offset) con un orden estable, `fecha_apertura DESC, id DESC`. Con unos 3.000 expedientes por cliente funciona bien. Pasaría a paginación por cursor si un cliente superara las ~50.000 filas abiertas. Esa cifra es una estimación y habría que medirla.

### Código

`app/auth.py`

```python
from dataclasses import dataclass
from uuid import UUID

from fastapi import Header, HTTPException, status


@dataclass(frozen=True)
class Identidad:
    usuario_id: UUID
    cliente_id: UUID


def verificar_token(token: str) -> Identidad:
    # [POR CONFIRMAR] biblioteca JWT, algoritmo y gestión de claves (requiere entrada en DECISIONS.md).
    raise NotImplementedError


def obtener_identidad(authorization: str | None = Header(default=None)) -> Identidad:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Falta el token")
    try:
        return verificar_token(authorization.removeprefix("Bearer "))
    except Exception:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Token no válido") from None
```

`app/db.py`

```python
import os
from collections.abc import Iterator

from fastapi import Depends
from sqlalchemy import Connection, create_engine, text

from app.auth import Identidad, obtener_identidad

engine = create_engine(os.environ["DATABASE_URL"], pool_pre_ping=True)


def conexion_cliente(identidad: Identidad = Depends(obtener_identidad)) -> Iterator[Connection]:
    """Abre una transacción y fija el cliente para RLS. El valor es local a la transacción."""
    with engine.begin() as conn:
        conn.execute(
            text("SELECT set_config('app.cliente_id', :cid, true)"),
            {"cid": str(identidad.cliente_id)},
        )
        yield conn
```

`app/expedientes/esquemas.py`

```python
from datetime import date, datetime
from enum import StrEnum
from uuid import UUID

from pydantic import BaseModel


class Estado(StrEnum):
    RECIBIDO = "RECIBIDO"
    PENDIENTE_DOCUMENTACION = "PENDIENTE_DOCUMENTACION"
    PENDIENTE_APROBACION = "PENDIENTE_APROBACION"
    ENVIADO = "ENVIADO"
    CERRADO = "CERRADO"


# [POR CONFIRMAR] si ENVIADO cuenta como abierto.
ESTADOS_ABIERTOS = frozenset(Estado) - {Estado.CERRADO}


class ExpedienteResumen(BaseModel):
    id: UUID
    referencia: str
    estado: Estado
    fecha_apertura: date
    actualizado_en: datetime


class PaginaExpedientes(BaseModel):
    elementos: list[ExpedienteResumen]
    pagina: int
    tamano: int
    total: int
    total_paginas: int
```

`app/expedientes/repositorio.py`

```python
from uuid import UUID

from sqlalchemy import Connection, text

from app.expedientes.esquemas import Estado

# Consultas fijas con parámetros enlazados. No se concatena SQL.
_FILTRO = """
    FROM expediente_siniestro
    WHERE cliente_id = :cliente_id
      AND tramitador_id = :usuario_id
      AND estado <> 'CERRADO'
      AND estado = ANY(CAST(:estados AS estado_expediente[]))
"""

_SQL_TOTAL = text("SELECT count(*) " + _FILTRO)
_SQL_PAGINA = text(
    "SELECT id, referencia, estado, fecha_apertura, actualizado_en "
    + _FILTRO
    + " ORDER BY fecha_apertura DESC, id DESC LIMIT :limite OFFSET :desplazamiento"
)


def listar_abiertos(
    conn: Connection, *, cliente_id: UUID, usuario_id: UUID,
    estados: list[Estado], pagina: int, tamano: int,
) -> tuple[list[dict], int]:
    params = {
        "cliente_id": cliente_id,
        "usuario_id": usuario_id,
        "estados": [e.value for e in estados],
    }
    total = conn.execute(_SQL_TOTAL, params).scalar_one()
    filas = conn.execute(
        _SQL_PAGINA, {**params, "limite": tamano, "desplazamiento": (pagina - 1) * tamano}
    ).mappings().all()
    return [dict(f) for f in filas], total
```

Las concatenaciones de este archivo unen constantes del propio código al cargar el módulo. Ningún dato de la petición entra en el texto SQL: todo va como parámetro enlazado.

`app/expedientes/rutas.py`

```python
import logging
import math
from typing import Annotated

from fastapi import APIRouter, Depends, Header, HTTPException, Query, status
from sqlalchemy import Connection

from app.auth import Identidad, obtener_identidad
from app.db import conexion_cliente
from app.expedientes.esquemas import ESTADOS_ABIERTOS, Estado, PaginaExpedientes
from app.expedientes.repositorio import listar_abiertos

log_seguridad = logging.getLogger("varios.seguridad")
router = APIRouter(prefix="/v1/expedientes", tags=["expedientes"])


@router.get("/abiertos", response_model=PaginaExpedientes)
def expedientes_abiertos(
    identidad: Annotated[Identidad, Depends(obtener_identidad)],
    conn: Annotated[Connection, Depends(conexion_cliente)],
    estado: Annotated[list[Estado] | None, Query()] = None,
    pagina: Annotated[int, Query(ge=1)] = 1,
    tamano: Annotated[int, Query(ge=1, le=100)] = 25,
    x_cliente_id: Annotated[str | None, Header(include_in_schema=False)] = None,
) -> PaginaExpedientes:
    # La cabecera NO se usa para elegir cliente. Solo se registra si no coincide con el token.
    if x_cliente_id is not None and x_cliente_id != str(identidad.cliente_id):
        log_seguridad.warning(
            "X-Cliente-Id ignorada: no coincide con el cliente del token",
            extra={"usuario_id": str(identidad.usuario_id)},
        )

    estados = estado or sorted(ESTADOS_ABIERTOS)
    if any(e not in ESTADOS_ABIERTOS for e in estados):
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "Solo se admiten estados abiertos")

    elementos, total = listar_abiertos(
        conn,
        cliente_id=identidad.cliente_id,
        usuario_id=identidad.usuario_id,
        estados=estados,
        pagina=pagina,
        tamano=tamano,
    )
    return PaginaExpedientes(
        elementos=elementos, pagina=pagina, tamano=tamano, total=total,
        total_paginas=math.ceil(total / tamano) if total else 0,
    )
```

## 4. Pruebas (pytest)

Las pruebas usan un PostgreSQL real del Docker Compose de pruebas, no SQLite, porque RLS y los enum son propios de PostgreSQL. La aplicación se conecta como `varios_app`, sin `BYPASSRLS`.

Todos los clientes, usuarios y expedientes son **inventados**:

- **Cliente A:** «Correduría Ejemplo Norte, S.L.» (inventada).
- **Cliente B:** «Correduría Ejemplo Sur, S.L.» (inventada).

`tests/conftest.py`

```python
import os
import uuid
from datetime import date, timedelta

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text

from app.auth import Identidad, obtener_identidad
from app.main import app

DB_URL = os.environ["DATABASE_URL_TEST"]  # rol varios_app, base vacía


@pytest.fixture(scope="session")
def alembic_cfg():
    cfg = Config("alembic.ini")
    cfg.set_main_option("sqlalchemy.url", DB_URL)
    return cfg


@pytest.fixture(scope="session")
def engine(alembic_cfg):
    command.downgrade(alembic_cfg, "base")
    command.upgrade(alembic_cfg, "head")
    eng = create_engine(DB_URL)
    yield eng
    eng.dispose()


def _sembrar_expedientes(conn, cliente_id, tramitador_id, n, estado="RECIBIDO", prefijo="SIN"):
    conn.execute(text("SELECT set_config('app.cliente_id', :c, true)"), {"c": str(cliente_id)})
    for i in range(n):
        conn.execute(
            text("""
                INSERT INTO expediente_siniestro
                  (id, cliente_id, referencia, estado, tramitador_id, fecha_apertura,
                   fecha_cierre, creado_por, actualizado_por)
                VALUES (:id, :c, :ref, CAST(:estado AS estado_expediente), :t, :f,
                        :fc, :t, :t)
            """),
            {
                "id": uuid.uuid4(), "c": cliente_id, "ref": f"{prefijo}-{uuid.uuid4().hex[:8]}",
                "estado": estado, "t": tramitador_id,
                "f": date(2026, 11, 1) - timedelta(days=i),
                "fc": date(2026, 11, 30) if estado == "CERRADO" else None,
            },
        )


@pytest.fixture
def escenario(engine):
    """Dos corredurías inventadas, dos tramitadores en A y uno en B."""
    a, b = uuid.uuid4(), uuid.uuid4()
    tram_a, tram_a2, tram_b = uuid.uuid4(), uuid.uuid4(), uuid.uuid4()
    with engine.begin() as conn:
        conn.execute(text("INSERT INTO cliente (id, nombre) VALUES (:a, 'Correduría Ejemplo Norte, S.L. (inventada)'), (:b, 'Correduría Ejemplo Sur, S.L. (inventada)')"), {"a": a, "b": b})
        conn.execute(text("INSERT INTO usuario (id, cliente_id, nombre) VALUES (:u1, :a, 'Tramitador A1 (inventado)'), (:u2, :a, 'Tramitador A2 (inventado)'), (:u3, :b, 'Tramitador B1 (inventado)')"), {"u1": tram_a, "u2": tram_a2, "u3": tram_b, "a": a, "b": b})
    with engine.begin() as conn:
        _sembrar_expedientes(conn, a, tram_a, 30, "RECIBIDO", "NORTE")
        _sembrar_expedientes(conn, a, tram_a, 20, "PENDIENTE_DOCUMENTACION", "NORTE")
        _sembrar_expedientes(conn, a, tram_a, 10, "CERRADO", "NORTE")
        _sembrar_expedientes(conn, a, tram_a2, 5, "RECIBIDO", "NORTE2")
    with engine.begin() as conn:
        _sembrar_expedientes(conn, b, tram_b, 40, "RECIBIDO", "SUR")
    yield {"a": a, "b": b, "tram_a": tram_a, "tram_a2": tram_a2, "tram_b": tram_b}
    with engine.begin() as conn:  # limpieza: un cliente por transacción por RLS
        for c in (a, b):
            conn.execute(text("SELECT set_config('app.cliente_id', :c, true)"), {"c": str(c)})
            conn.execute(text("DELETE FROM expediente_siniestro WHERE cliente_id = :c"), {"c": c})
        conn.execute(text("DELETE FROM usuario WHERE cliente_id IN (:a, :b)"), {"a": a, "b": b})
        conn.execute(text("DELETE FROM cliente WHERE id IN (:a, :b)"), {"a": a, "b": b})


@pytest.fixture
def cliente_http():
    def _como(usuario_id, cliente_id):
        app.dependency_overrides[obtener_identidad] = lambda: Identidad(usuario_id, cliente_id)
        return TestClient(app)
    yield _como
    app.dependency_overrides.clear()
```

`tests/test_expedientes_abiertos.py`

```python
from sqlalchemy import text

URL = "/v1/expedientes/abiertos"


# --- Aislamiento entre clientes ---

def test_solo_devuelve_expedientes_del_cliente_del_token(escenario, cliente_http):
    r = cliente_http(escenario["tram_a"], escenario["a"]).get(URL, params={"tamano": 100})
    assert r.status_code == 200
    refs = [e["referencia"] for e in r.json()["elementos"]]
    assert refs and all(ref.startswith("NORTE-") for ref in refs)


def test_cabecera_x_cliente_id_se_ignora(escenario, cliente_http):
    """El prototipo manda X-Cliente-Id. Aunque apunte a otro cliente, solo se ve el del token."""
    r = cliente_http(escenario["tram_a"], escenario["a"]).get(
        URL, params={"tamano": 100}, headers={"X-Cliente-Id": str(escenario["b"])}
    )
    assert r.status_code == 200
    assert r.json()["total"] == 50
    assert not any(e["referencia"].startswith("SUR-") for e in r.json()["elementos"])


def test_usuario_de_b_no_ve_nada_de_a(escenario, cliente_http):
    r = cliente_http(escenario["tram_b"], escenario["b"]).get(URL, params={"tamano": 100})
    assert r.json()["total"] == 40
    assert all(e["referencia"].startswith("SUR-") for e in r.json()["elementos"])


def test_token_con_cliente_ajeno_al_usuario_no_devuelve_datos(escenario, cliente_http):
    """Si el token mezclara usuario de A con cliente B, no aparece nada."""
    r = cliente_http(escenario["tram_a"], escenario["b"]).get(URL)
    assert r.status_code == 200
    assert r.json()["total"] == 0


def test_rls_sin_cliente_fijado_no_devuelve_filas(engine, escenario):
    with engine.begin() as conn:
        assert conn.execute(text("SELECT count(*) FROM expediente_siniestro")).scalar_one() == 0


def test_rls_con_cliente_fijado_solo_ve_ese_cliente(engine, escenario):
    with engine.begin() as conn:
        conn.execute(text("SELECT set_config('app.cliente_id', :c, true)"), {"c": str(escenario["a"])})
        clientes = conn.execute(text("SELECT DISTINCT cliente_id FROM expediente_siniestro")).scalars().all()
    assert clientes == [escenario["a"]]


def test_rls_impide_insertar_en_otro_cliente(engine, escenario):
    import pytest
    from sqlalchemy.exc import ProgrammingError
    with pytest.raises(ProgrammingError):
        with engine.begin() as conn:
            conn.execute(text("SELECT set_config('app.cliente_id', :c, true)"), {"c": str(escenario["a"])})
            conn.execute(
                text("""INSERT INTO expediente_siniestro (id, cliente_id, referencia, fecha_apertura, creado_por, actualizado_por)
                        VALUES (gen_random_uuid(), :b, 'X-1', '2026-11-01', :u, :u)"""),
                {"b": escenario["b"], "u": escenario["tram_b"]},
            )


def test_no_se_puede_asignar_tramitador_de_otro_cliente(engine, escenario):
    import pytest
    from sqlalchemy.exc import IntegrityError
    with pytest.raises(IntegrityError):
        with engine.begin() as conn:
            conn.execute(text("SELECT set_config('app.cliente_id', :c, true)"), {"c": str(escenario["a"])})
            conn.execute(
                text("""INSERT INTO expediente_siniestro (id, cliente_id, referencia, tramitador_id, fecha_apertura, creado_por, actualizado_por)
                        VALUES (gen_random_uuid(), :a, 'X-2', :tb, '2026-11-01', :ta, :ta)"""),
                {"a": escenario["a"], "tb": escenario["tram_b"], "ta": escenario["tram_a"]},
            )


# --- Alcance del tramitador ---

def test_solo_ve_sus_expedientes_asignados(escenario, cliente_http):
    r = cliente_http(escenario["tram_a2"], escenario["a"]).get(URL)
    assert r.json()["total"] == 5


# --- Filtro por estado ---

def test_por_defecto_excluye_cerrados(escenario, cliente_http):
    r = cliente_http(escenario["tram_a"], escenario["a"]).get(URL, params={"tamano": 100})
    assert r.json()["total"] == 50
    assert all(e["estado"] != "CERRADO" for e in r.json()["elementos"])


def test_filtra_por_un_estado(escenario, cliente_http):
    r = cliente_http(escenario["tram_a"], escenario["a"]).get(URL, params={"estado": "PENDIENTE_DOCUMENTACION"})
    assert r.json()["total"] == 20


def test_filtra_por_varios_estados(escenario, cliente_http):
    r = cliente_http(escenario["tram_a"], escenario["a"]).get(
        URL, params=[("estado", "RECIBIDO"), ("estado", "PENDIENTE_DOCUMENTACION")]
    )
    assert r.json()["total"] == 50


def test_pedir_cerrado_da_422(escenario, cliente_http):
    r = cliente_http(escenario["tram_a"], escenario["a"]).get(URL, params={"estado": "CERRADO"})
    assert r.status_code == 422


def test_estado_desconocido_o_inyeccion_da_422(escenario, cliente_http):
    r = cliente_http(escenario["tram_a"], escenario["a"]).get(URL, params={"estado": "RECIBIDO' OR '1'='1"})
    assert r.status_code == 422


# --- Paginación ---

def test_paginacion_recorre_todo_sin_duplicados(escenario, cliente_http):
    http = cliente_http(escenario["tram_a"], escenario["a"])
    vistos = []
    for p in (1, 2):
        cuerpo = http.get(URL, params={"pagina": p, "tamano": 25}).json()
        assert cuerpo["total_paginas"] == 2
        vistos += [e["id"] for e in cuerpo["elementos"]]
    assert len(vistos) == 50 and len(set(vistos)) == 50


def test_pagina_fuera_de_rango_devuelve_vacio(escenario, cliente_http):
    cuerpo = cliente_http(escenario["tram_a"], escenario["a"]).get(URL, params={"pagina": 99}).json()
    assert cuerpo["elementos"] == [] and cuerpo["total"] == 50


def test_orden_estable_por_fecha_descendente(escenario, cliente_http):
    els = cliente_http(escenario["tram_a"], escenario["a"]).get(URL, params={"tamano": 100}).json()["elementos"]
    fechas = [e["fecha_apertura"] for e in els]
    assert fechas == sorted(fechas, reverse=True)


def test_tamano_mayor_de_100_da_422(escenario, cliente_http):
    assert cliente_http(escenario["tram_a"], escenario["a"]).get(URL, params={"tamano": 101}).status_code == 422


def test_pagina_cero_da_422(escenario, cliente_http):
    assert cliente_http(escenario["tram_a"], escenario["a"]).get(URL, params={"pagina": 0}).status_code == 422


# --- Autenticación ---

def test_sin_token_da_401(engine):
    from fastapi.testclient import TestClient
    from app.main import app
    app.dependency_overrides.clear()
    assert TestClient(app).get(URL).status_code == 401
```

`tests/test_migraciones.py`

```python
from alembic import command
from sqlalchemy import create_engine, inspect


def test_migracion_desde_cero_ida_y_vuelta(alembic_cfg):
    url = alembic_cfg.get_main_option("sqlalchemy.url")
    command.downgrade(alembic_cfg, "base")
    assert "expediente_siniestro" not in inspect(create_engine(url)).get_table_names()
    command.upgrade(alembic_cfg, "head")
    assert "expediente_siniestro" in inspect(create_engine(url)).get_table_names()
    command.downgrade(alembic_cfg, "base")
    command.upgrade(alembic_cfg, "head")  # segunda ida limpia: el tipo enum se borró bien
```

### Qué cubren las pruebas

| Riesgo | Prueba |
|---|---|
| Se usa la cabecera para elegir cliente | `test_cabecera_x_cliente_id_se_ignora` |
| Un cliente ve datos de otro | 3 pruebas por la API y 3 directas sobre la base de datos (RLS) |
| Un tramitador queda asignado a un expediente de otro cliente | `test_no_se_puede_asignar_tramitador_de_otro_cliente` |
| El filtro por estado falla o permite inyectar SQL | 5 pruebas |
| La paginación duplica o pierde expedientes | 5 pruebas |
| La migración no se puede deshacer | `test_migraciones.py` |

## 5. Cambios que hay que pedir al prototipo de pantalla

- Quitar el desplegable de cliente y dejar de enviar `X-Cliente-Id`. El backend la ignora, y si se mantiene, el tramitador puede creer que está viendo otro cliente cuando no es así.
- Si la respuesta a la pregunta 1 es que un usuario sí puede trabajar para varias corredurías, el cambio de cliente se hace volviendo a emitir el token, con su auditoría.

## 6. Propuestas para DECISIONS.md

Tienen estado **propuesta**, pendientes de que un socio las apruebe:

1. **SQLAlchemy 2 (Core) como capa de acceso a datos.** Ya viene como dependencia obligatoria de Alembic. Usarlo directamente evita añadir otra biblioteca y permite consultas fijas con parámetros enlazados.
2. **psycopg 3 como controlador de PostgreSQL.** Sin un controlador no hay conexión posible, y este es el habitual con SQLAlchemy 2.
3. **Aislamiento por cliente con RLS además del filtro en el código.** Es defensa en profundidad: un fallo en una consulta no expone datos de otro cliente. Coste: hay que fijar `app.cliente_id` en cada transacción y la aplicación necesita un rol sin `BYPASSRLS`.
4. **[POR CONFIRMAR] Biblioteca JWT.** Queda pendiente de la decisión sobre autenticación.

## 7. Pendiente y límites de esta entrega

- **No se ha ejecutado nada.** Ni Ruff, ni pytest, ni las migraciones. Hay que pasarlo todo en el entorno de Docker Compose antes de dar la entrega por buena.
- **Faltan piezas:**
  - el `app/main.py` que registra el router;
  - el `alembic.ini` y el `env.py`;
  - el script que crea el rol `varios_app`;
  - la implementación real de `verificar_token`.
- **Se dejan para siguientes iteraciones:**
  - RLS también en `usuario`;
  - auditoría de las consultas (pregunta 5);
  - un disparador (trigger) que actualice `actualizado_en`.
- **Las cifras de este documento son inventadas.** Los 60 expedientes de la correduría inventada A, los 40 de la correduría inventada B y el umbral de ~50.000 filas sirven solo para las pruebas o son estimaciones.
- **Hay que avisar a Seguridad (`sec`).** Debe revisar el enfoque de aislamiento y el tratamiento de la cabecera `X-Cliente-Id`.
