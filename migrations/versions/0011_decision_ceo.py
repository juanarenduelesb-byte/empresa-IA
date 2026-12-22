"""Decisión del CEO guardada (Q0, cierra el Control A; punto 0 de docs/39).

- `decision_ceo`: nueva, con RLS forzada y clave doble de mismo cliente hacia `solicitud` (como la 0006). Una fila por
  clasificación, numeradas por encargo. La aplicación da de alta y lee; no cambia ni borra lo decidido.

Revision ID: 0011
Revises: 0010
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0011"
down_revision = "0010"
branch_labels = None
depends_on = None

APP = "varios_app"


def upgrade() -> None:
    op.create_table(
        "decision_ceo",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("cliente_id", sa.Uuid(), nullable=False),
        sa.Column("solicitud_id", sa.Uuid(), nullable=False),
        sa.Column("numero", sa.Integer(), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("huella_entrada", sa.String(length=64), nullable=False),
        sa.Column("ficha", sa.JSON(), nullable=False),
        sa.Column("decision", sa.String(length=10), nullable=False),
        sa.Column("riesgo", sa.String(length=10), nullable=False),
        sa.Column("motivo", sa.Text(), nullable=False),
        sa.Column("reglas", sa.JSON(), server_default="[]", nullable=False),
        sa.Column("modelo", sa.String(length=160), nullable=False),
        sa.Column("decidida_por", sa.String(length=200), nullable=False),
        sa.Column("creado_en", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.CheckConstraint("decision IN ('CONTINUAR', 'PREGUNTAR', 'ESCALAR', 'RECHAZAR', 'DERIVAR')",
                           name=op.f("ck_decision_ceo_decision")),
        sa.CheckConstraint("riesgo IN ('bajo', 'medio', 'alto', 'critico')", name=op.f("ck_decision_ceo_riesgo")),
        sa.CheckConstraint("length(btrim(motivo)) > 0", name=op.f("ck_decision_ceo_motivo")),
        sa.CheckConstraint("length(huella_entrada) = 64", name=op.f("ck_decision_ceo_huella")),
        sa.CheckConstraint("numero > 0", name=op.f("ck_decision_ceo_numero")),
        sa.ForeignKeyConstraint(["cliente_id"], ["cliente.id"], name=op.f("fk_decision_ceo_cliente_id_cliente"),
                                ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["solicitud_id"], ["solicitud.id"],
                                name=op.f("fk_decision_ceo_solicitud_id_solicitud"), ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["cliente_id", "solicitud_id"], ["solicitud.cliente_id", "solicitud.id"],
                                name="fk_decision_ceo_solicitud_id_mismo_cliente"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_decision_ceo")),
        sa.UniqueConstraint("cliente_id", "solicitud_id", "numero", name="uq_decision_ceo_cliente_solicitud_numero"),
    )
    op.create_index(op.f("ix_decision_ceo_cliente_id"), "decision_ceo", ["cliente_id"], unique=False)
    op.create_index(op.f("ix_decision_ceo_solicitud_id"), "decision_ceo", ["solicitud_id"], unique=False)
    op.execute("ALTER TABLE decision_ceo ENABLE ROW LEVEL SECURITY; ALTER TABLE decision_ceo FORCE ROW LEVEL SECURITY")
    op.execute("CREATE POLICY aislamiento ON decision_ceo USING (cliente_id = varios_cliente_actual()) "
               "WITH CHECK (cliente_id = varios_cliente_actual())")
    op.execute(f"""
        DO $$ BEGIN
          IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = '{APP}') THEN
            GRANT SELECT, INSERT ON decision_ceo TO {APP};
          END IF;
        END $$
    """)


def downgrade() -> None:
    op.drop_index(op.f("ix_decision_ceo_solicitud_id"), table_name="decision_ceo")
    op.drop_index(op.f("ix_decision_ceo_cliente_id"), table_name="decision_ceo")
    op.drop_table("decision_ceo")
