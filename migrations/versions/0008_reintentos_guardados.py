"""Reintentos guardados en la tarea (P2, S5b; D-056 propuesta).

`intentos` y `max_intentos` ya existían; se añaden el tipo y el texto del último error y la hora del próximo intento.
El tipo es uno de los de `procesos/reintentos.py` (P22). Sin tabla nueva: la tarea ya tiene RLS y la clave doble de la
0006, así que nada de esto lo ve otro cliente.

Revision ID: 0008
Revises: 0007
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0008"
down_revision = "0007"
branch_labels = None
depends_on = None

# = modelos.TIPOS_ERROR (una prueba lo comprueba)
TIPOS = ("autorizacion", "dependencia_externa", "permanente", "politica", "seguridad", "transitorio")


def upgrade() -> None:
    op.add_column("tarea", sa.Column("ultimo_error_tipo", sa.String(20), nullable=True))
    op.add_column("tarea", sa.Column("ultimo_error", sa.Text(), nullable=True))
    op.add_column("tarea", sa.Column("proxima_ejecucion", sa.DateTime(timezone=True), nullable=True))
    lista = ", ".join(f"'{t}'" for t in TIPOS)
    op.create_check_constraint("ultimo_error_tipo", "tarea",
                               f"ultimo_error_tipo IS NULL OR ultimo_error_tipo IN ({lista})")
    op.create_check_constraint("ultimo_error_largo", "tarea", "length(ultimo_error) <= 500")


def downgrade() -> None:
    op.drop_constraint("ultimo_error_largo", "tarea", type_="check")
    op.drop_constraint("ultimo_error_tipo", "tarea", type_="check")
    op.drop_column("tarea", "proxima_ejecucion")
    op.drop_column("tarea", "ultimo_error")
    op.drop_column("tarea", "ultimo_error_tipo")
