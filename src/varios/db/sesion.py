"""Sesiones con el cliente fijado. Toda consulta de la aplicación pasa por `sesion_de_cliente`.

El cliente sale de la identidad autenticada (varios.procesos.motor.Identidad), nunca de la petición. Se fija con
`set_config(..., true)`, que dura solo la transacción: al terminar, la conexión vuelve al pool sin cliente.
"""

from __future__ import annotations

import uuid
from collections.abc import Iterator
from contextlib import contextmanager

from sqlalchemy import Engine, create_engine, event, text
from sqlalchemy.orm import Session, sessionmaker

from varios.config import ajustes


class UsuarioSinRLS(RuntimeError):
    """La aplicación se conecta con un usuario que se salta la RLS: no se trabaja con él."""


def _exigir_rls(conexion_dbapi, _registro) -> None:
    """Repaso del 29/11: un superusuario o un papel con BYPASSRLS ve las filas de todos los clientes aunque la RLS
    esté forzada (`PG-RLS-DOC`: «Superusers and roles with the BYPASSRLS attribute always bypass the row security
    system»). Las pruebas comprueban que `varios_app` no lo es, pero la API aceptaba cualquier usuario en
    `VARIOS_DATABASE_URL`, y sin Docker lo fácil es poner el de `postgres`. Ahora la conexión se niega."""
    # El dueño de una tabla tampoco: con la RLS forzada ve solo lo suyo, pero puede quitarla con ALTER TABLE
    # (repaso de las 04:00 del 29/11; las pruebas ya exigían que varios_app no fuera dueño de nada).
    cur = conexion_dbapi.cursor()
    try:
        cur.execute("SELECT rolsuper OR rolbypassrls, EXISTS (SELECT 1 FROM pg_class c WHERE c.relowner = r.oid "
                    "AND c.relnamespace = 'public'::regnamespace) FROM pg_roles r WHERE r.rolname = current_user")
        fila = cur.fetchone()
    finally:
        cur.close()
    if fila is None or fila[0]:
        raise UsuarioSinRLS("VARIOS_DATABASE_URL usa un usuario que se salta la RLS (superusuario o BYPASSRLS): la "
                            "aplicación entra con varios_app; el propietario solo va en VARIOS_DATABASE_URL_ADMIN")
    if fila[1]:
        raise UsuarioSinRLS("VARIOS_DATABASE_URL usa el dueño de las tablas, que puede quitar la RLS: la aplicación "
                            "entra con varios_app; el propietario solo va en VARIOS_DATABASE_URL_ADMIN")


def motor(url: str | None = None) -> Engine:
    """Motor de la aplicación: siempre con un usuario sujeto a RLS (lo comprueba cada conexión nueva)."""
    url = url or ajustes().database_url
    if not url:
        raise RuntimeError("Falta VARIOS_DATABASE_URL.")
    e = create_engine(url, pool_pre_ping=True)
    event.listen(e, "connect", _exigir_rls)
    return e


@contextmanager
def sesion_de_cliente(engine: Engine, cliente_id: uuid.UUID | str) -> Iterator[Session]:
    fabrica = sessionmaker(bind=engine, expire_on_commit=False)
    with fabrica() as s, s.begin():
        s.execute(text("SELECT set_config('varios.cliente_id', :c, true)"), {"c": str(uuid.UUID(str(cliente_id)))})
        yield s
