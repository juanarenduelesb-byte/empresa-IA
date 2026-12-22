"""Hechos extraídos del mensaje (Q3, punto 7 de docs/39).

- `extraccion`: nueva, con RLS forzada y claves dobles de mismo cliente. La aplicación da de alta y lee.
- `documento`: (cliente_id, id) único, para esa clave doble.
- `ejecucion_modelo.coste_eur` admite vacío: sin precio configurado no se sabe el coste, y 0 € era una cifra falsa. La
  aplicación tampoco cambia ni borra lo ya anotado.

Revision ID: 0014
Revises: 0013
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0014"
down_revision = "0013"
branch_labels = None
depends_on = None

APP = "varios_app"


def _permisos(sentencias: str) -> None:
    op.execute(f"DO $$ BEGIN IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = '{APP}') THEN {sentencias} "
               "END IF; END $$")


def upgrade() -> None:
    op.create_unique_constraint("uq_documento_cliente_id_id", "documento", ["cliente_id", "id"])
    op.create_table(
        "extraccion",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("cliente_id", sa.Uuid(), nullable=False),
        sa.Column("solicitud_id", sa.Uuid(), nullable=False),
        sa.Column("documento_id", sa.Uuid(), nullable=False),
        sa.Column("tarea_id", sa.Uuid(), nullable=True),
        sa.Column("numero", sa.Integer(), nullable=False),
        sa.Column("valores", sa.JSON(), nullable=False),
        sa.Column("desconocidos", sa.JSON(), nullable=False),
        sa.Column("notas", sa.JSON(), server_default="[]", nullable=False),
        sa.Column("modelo", sa.String(length=160), nullable=False),
        sa.Column("creado_en", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.CheckConstraint("numero > 0", name=op.f("ck_extraccion_numero")),
        sa.ForeignKeyConstraint(["cliente_id"], ["cliente.id"], name=op.f("fk_extraccion_cliente_id_cliente"),
                                ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["solicitud_id"], ["solicitud.id"], name=op.f("fk_extraccion_solicitud_id_solicitud"),
                                ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["documento_id"], ["documento.id"], name=op.f("fk_extraccion_documento_id_documento"),
                                ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["tarea_id"], ["tarea.id"], name=op.f("fk_extraccion_tarea_id_tarea"),
                                ondelete="SET NULL"),
        *(sa.ForeignKeyConstraint(["cliente_id", c], [f"{d}.cliente_id", f"{d}.id"],
                                  name=f"fk_extraccion_{c}_mismo_cliente")
          for c, d in (("solicitud_id", "solicitud"), ("documento_id", "documento"), ("tarea_id", "tarea"))),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_extraccion")),
        sa.UniqueConstraint("cliente_id", "solicitud_id", "numero", name="uq_extraccion_cliente_solicitud_numero"),
        sa.UniqueConstraint("cliente_id", "id", name="uq_extraccion_cliente_id_id"),
    )
    op.create_index(op.f("ix_extraccion_cliente_id"), "extraccion", ["cliente_id"], unique=False)
    op.create_index(op.f("ix_extraccion_solicitud_id"), "extraccion", ["solicitud_id"], unique=False)
    op.execute("ALTER TABLE extraccion ENABLE ROW LEVEL SECURITY; ALTER TABLE extraccion FORCE ROW LEVEL SECURITY")
    op.execute("CREATE POLICY aislamiento ON extraccion USING (cliente_id = varios_cliente_actual()) "
               "WITH CHECK (cliente_id = varios_cliente_actual())")
    op.alter_column("ejecucion_modelo", "coste_eur", existing_type=sa.Numeric(12, 6), nullable=True,
                    server_default=None)
    _permisos(f"GRANT SELECT, INSERT ON extraccion TO {APP}; "
              f"REVOKE UPDATE, DELETE, TRUNCATE ON ejecucion_modelo FROM {APP};")


def downgrade() -> None:
    _permisos(f"GRANT UPDATE, DELETE ON ejecucion_modelo TO {APP};")
    op.execute("UPDATE ejecucion_modelo SET coste_eur = 0 WHERE coste_eur IS NULL")
    op.alter_column("ejecucion_modelo", "coste_eur", existing_type=sa.Numeric(12, 6), nullable=False,
                    server_default="0")
    op.drop_index(op.f("ix_extraccion_solicitud_id"), table_name="extraccion")
    op.drop_index(op.f("ix_extraccion_cliente_id"), table_name="extraccion")
    op.drop_table("extraccion")
    op.drop_constraint("uq_documento_cliente_id_id", "documento", type_="unique")
