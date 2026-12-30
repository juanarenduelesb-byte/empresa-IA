"""Tope de gasto de IA por petición (NX1): lo reservado y lo gastado en cada llamada.

`gasto_ia` solo crece: una `reserva` antes de cada intento y, si llega la respuesta, un `ajuste` a lo que costó.
La aplicación da de alta y lee; nadie lo cambia ni lo borra.

**`solicitud_id` no es clave ajena, a propósito.** Se apunta en una transacción aparte mientras la del paso tiene su
encargo bloqueado (`FOR UPDATE`): comprobar la clave ajena esperaría a ese bloqueo, que no se suelta hasta acabar la
llamada, y se quedarían las dos paradas. El cliente sí se comprueba (clave ajena y RLS).

Revision ID: 0020
Revises: 0019
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0020"
down_revision = "0019"
branch_labels = None
depends_on = None

APP = "varios_app"


def upgrade() -> None:
    op.create_table(
        "gasto_ia",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("cliente_id", sa.Uuid(), nullable=False),
        sa.Column("solicitud_id", sa.Uuid(), nullable=False),
        sa.Column("concepto", sa.String(length=10), nullable=False),
        sa.Column("reserva_id", sa.Uuid(), nullable=True),
        sa.Column("proposito", sa.String(length=200), server_default="", nullable=False),
        sa.Column("eur", sa.Numeric(12, 6), nullable=False),
        sa.Column("creado_en", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.CheckConstraint("concepto IN ('reserva', 'ajuste')", name=op.f("ck_gasto_ia_concepto")),
        sa.CheckConstraint("(concepto = 'ajuste') = (reserva_id IS NOT NULL)", name=op.f("ck_gasto_ia_ajuste")),
        sa.CheckConstraint("concepto = 'ajuste' OR eur >= 0", name=op.f("ck_gasto_ia_reserva")),
        sa.ForeignKeyConstraint(["cliente_id"], ["cliente.id"], name=op.f("fk_gasto_ia_cliente_id_cliente"),
                                ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["cliente_id", "reserva_id"], ["gasto_ia.cliente_id", "gasto_ia.id"],
                                name="fk_gasto_ia_reserva_id_mismo_cliente"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_gasto_ia")),
        sa.UniqueConstraint("cliente_id", "id", name="uq_gasto_ia_cliente_id_id"),
        sa.UniqueConstraint("cliente_id", "reserva_id", name="uq_gasto_ia_un_ajuste"),
    )
    for c in ("cliente_id", "solicitud_id"):
        op.create_index(op.f(f"ix_gasto_ia_{c}"), "gasto_ia", [c], unique=False)
    op.execute("ALTER TABLE gasto_ia ENABLE ROW LEVEL SECURITY; ALTER TABLE gasto_ia FORCE ROW LEVEL SECURITY")
    op.execute("CREATE POLICY aislamiento ON gasto_ia USING (cliente_id = varios_cliente_actual()) "
               "WITH CHECK (cliente_id = varios_cliente_actual())")
    op.execute(f"DO $$ BEGIN IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = '{APP}') THEN "
               f"GRANT SELECT, INSERT ON gasto_ia TO {APP}; END IF; END $$")


def downgrade() -> None:
    op.drop_table("gasto_ia")
