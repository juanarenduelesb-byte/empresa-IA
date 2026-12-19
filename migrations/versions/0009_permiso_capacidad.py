"""Lista cerrada de capacidades por cliente (P3, S6a; D-056 propuesta).

Una fila por capacidad que el cliente tiene permitida; lo que no está, se deniega (Guía v1.4 §5: «denegar por
defecto»). La aplicación solo puede leerla: ni un agente ni la API se dan permisos a sí mismos (como `cliente` y
`usuario` desde la 0005); los da el administrador. RLS forzada como en el resto de tablas de cliente.

Revision ID: 0009
Revises: 0008
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0009"
down_revision = "0008"
branch_labels = None
depends_on = None

APP = "varios_app"


def upgrade() -> None:
    op.create_table(
        "permiso_capacidad",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("cliente_id", sa.Uuid(), nullable=False),
        sa.Column("capacidad", sa.String(length=100), nullable=False),
        sa.Column("activo", sa.Boolean(), server_default="true", nullable=False),
        sa.Column("creado_en", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["cliente_id"], ["cliente.id"], name=op.f("fk_permiso_capacidad_cliente_id_cliente"),
                                ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_permiso_capacidad")),
        sa.UniqueConstraint("cliente_id", "capacidad", name="uq_permiso_capacidad_cliente_capacidad"),
    )
    op.create_index(op.f("ix_permiso_capacidad_cliente_id"), "permiso_capacidad", ["cliente_id"], unique=False)
    op.execute("ALTER TABLE permiso_capacidad ENABLE ROW LEVEL SECURITY; "
               "ALTER TABLE permiso_capacidad FORCE ROW LEVEL SECURITY")
    op.execute("CREATE POLICY aislamiento ON permiso_capacidad USING (cliente_id = varios_cliente_actual()) "
               "WITH CHECK (cliente_id = varios_cliente_actual())")
    op.execute(f"""
        DO $$ BEGIN
          IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = '{APP}') THEN
            GRANT SELECT ON permiso_capacidad TO {APP};
          END IF;
        END $$
    """)


def downgrade() -> None:
    op.drop_index(op.f("ix_permiso_capacidad_cliente_id"), table_name="permiso_capacidad")
    op.drop_table("permiso_capacidad")
