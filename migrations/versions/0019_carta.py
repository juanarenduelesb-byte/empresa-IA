"""Cartas de un siniestro (Q11, docs/39): el texto exacto que una persona aprobó o rechazó.

El borrador no se guarda: sale siempre igual de la revisión y de la plantilla fija. Lo que se guarda es la decisión, con
el texto que se tenía delante. La aplicación da de alta y lee; nadie lo cambia ni lo borra. **No se envía nada.**

Revision ID: 0019
Revises: 0018
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0019"
down_revision = "0018"
branch_labels = None
depends_on = None

APP = "varios_app"
REFERENCIAS = (("solicitud_id", "solicitud"), ("revision_id", "revision"), ("decidida_por", "usuario"))


def upgrade() -> None:
    op.create_table(
        "carta",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("cliente_id", sa.Uuid(), nullable=False),
        sa.Column("solicitud_id", sa.Uuid(), nullable=False),
        sa.Column("revision_id", sa.Uuid(), nullable=False),
        sa.Column("texto", sa.JSON(), nullable=False),
        sa.Column("huella", sa.String(length=64), nullable=False),
        sa.Column("decision", sa.String(length=10), nullable=False),
        sa.Column("motivo", sa.Text(), nullable=False),
        sa.Column("decidida_por", sa.Uuid(), nullable=False),
        sa.Column("creado_en", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.CheckConstraint("decision IN ('aprobada', 'rechazada')", name=op.f("ck_carta_decision")),
        sa.CheckConstraint("length(btrim(motivo)) > 0", name=op.f("ck_carta_motivo")),
        sa.CheckConstraint("length(huella) = 64", name=op.f("ck_carta_huella")),
        sa.ForeignKeyConstraint(["cliente_id"], ["cliente.id"], name=op.f("fk_carta_cliente_id_cliente"),
                                ondelete="RESTRICT"),
        *(sa.ForeignKeyConstraint([c], [f"{d}.id"], name=op.f(f"fk_carta_{c}_{d}"), ondelete="RESTRICT")
          for c, d in REFERENCIAS),
        *(sa.ForeignKeyConstraint(["cliente_id", c], [f"{d}.cliente_id", f"{d}.id"],
                                  name=f"fk_carta_{c}_mismo_cliente") for c, d in REFERENCIAS),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_carta")),
        sa.UniqueConstraint("cliente_id", "revision_id", name="uq_carta_cliente_revision"),
    )
    for c in ("cliente_id", "solicitud_id"):
        op.create_index(op.f(f"ix_carta_{c}"), "carta", [c], unique=False)
    op.execute("ALTER TABLE carta ENABLE ROW LEVEL SECURITY; ALTER TABLE carta FORCE ROW LEVEL SECURITY")
    op.execute("CREATE POLICY aislamiento ON carta USING (cliente_id = varios_cliente_actual()) "
               "WITH CHECK (cliente_id = varios_cliente_actual())")
    op.execute(f"DO $$ BEGIN IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = '{APP}') THEN "
               f"GRANT SELECT, INSERT ON carta TO {APP}; END IF; END $$")


def downgrade() -> None:
    op.drop_table("carta")
