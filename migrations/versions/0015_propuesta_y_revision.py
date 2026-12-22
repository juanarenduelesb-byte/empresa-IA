"""Reglas y revisión del tramitador (Q4, punto 6 de docs/39).

- `propuesta` y `revision`: nuevas, con RLS forzada y claves dobles de mismo cliente. La aplicación da de alta y lee.
- `tarea.omitida`: paso que no hace falta por decisión de una persona; solo en una tarea cancelada.
- `poliza`: `recibo_pagado` y `plazo_comunicacion_dias`, que miran las reglas EX-01 y EX-02.

Revision ID: 0015
Revises: 0014
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0015"
down_revision = "0014"
branch_labels = None
depends_on = None

APP = "varios_app"


def _comunes(tabla: str) -> list:
    return [
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("cliente_id", sa.Uuid(), nullable=False),
        sa.Column("solicitud_id", sa.Uuid(), nullable=False),
        sa.Column("extraccion_id", sa.Uuid(), nullable=False),
        sa.Column("creado_en", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["cliente_id"], ["cliente.id"], name=op.f(f"fk_{tabla}_cliente_id_cliente"),
                                ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["solicitud_id"], ["solicitud.id"], name=op.f(f"fk_{tabla}_solicitud_id_solicitud"),
                                ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["extraccion_id"], ["extraccion.id"],
                                name=op.f(f"fk_{tabla}_extraccion_id_extraccion"), ondelete="CASCADE"),
        *(sa.ForeignKeyConstraint(["cliente_id", c], [f"{d}.cliente_id", f"{d}.id"],
                                  name=f"fk_{tabla}_{c}_mismo_cliente")
          for c, d in (("solicitud_id", "solicitud"), ("extraccion_id", "extraccion"))),
        sa.PrimaryKeyConstraint("id", name=op.f(f"pk_{tabla}")),
    ]


def upgrade() -> None:
    op.add_column("poliza", sa.Column("recibo_pagado", sa.Boolean(), server_default="true", nullable=False))
    op.add_column("poliza", sa.Column("plazo_comunicacion_dias", sa.Integer(), nullable=True))
    op.add_column("tarea", sa.Column("omitida", sa.Boolean(), server_default="false", nullable=False))
    op.create_check_constraint("omitida", "tarea", "NOT omitida OR estado = 'cancelled'")
    op.create_table(
        "propuesta", *_comunes("propuesta"),
        sa.Column("resultado", sa.JSON(), nullable=False),
        sa.Column("por_confirmar", sa.JSON(), server_default="[]", nullable=False),
        sa.UniqueConstraint("cliente_id", "extraccion_id", name="uq_propuesta_cliente_extraccion"),
    )
    op.create_table(
        "revision", *_comunes("revision"),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("decision", sa.String(length=10), nullable=False),
        sa.Column("valores", sa.JSON(), nullable=False),
        sa.Column("correcciones", sa.JSON(), server_default="{}", nullable=False),
        sa.Column("resultado", sa.JSON(), nullable=False),
        sa.Column("motivo", sa.Text(), nullable=False),
        sa.Column("revisado_por", sa.Uuid(), nullable=False),
        sa.CheckConstraint("decision IN ('aceptada', 'corregida', 'devuelta')", name=op.f("ck_revision_decision")),
        sa.CheckConstraint("length(btrim(motivo)) > 0", name=op.f("ck_revision_motivo")),
        sa.ForeignKeyConstraint(["revisado_por"], ["usuario.id"], name=op.f("fk_revision_revisado_por_usuario")),
        sa.ForeignKeyConstraint(["cliente_id", "revisado_por"], ["usuario.cliente_id", "usuario.id"],
                                name="fk_revision_revisado_por_mismo_cliente"),
        sa.UniqueConstraint("cliente_id", "id", name="uq_revision_cliente_id_id"),
    )
    for t in ("propuesta", "revision"):
        for c in ("cliente_id", "solicitud_id"):
            op.create_index(op.f(f"ix_{t}_{c}"), t, [c], unique=False)
        op.execute(f"ALTER TABLE {t} ENABLE ROW LEVEL SECURITY; ALTER TABLE {t} FORCE ROW LEVEL SECURITY")
        op.execute(f"CREATE POLICY aislamiento ON {t} USING (cliente_id = varios_cliente_actual()) "
                   "WITH CHECK (cliente_id = varios_cliente_actual())")
        op.execute(f"DO $$ BEGIN IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = '{APP}') THEN "
                   f"GRANT SELECT, INSERT ON {t} TO {APP}; END IF; END $$")


def downgrade() -> None:
    op.drop_table("revision")
    op.drop_table("propuesta")
    op.drop_constraint("omitida", "tarea", type_="check")
    op.drop_column("tarea", "omitida")
    op.drop_column("poliza", "plazo_comunicacion_dias")
    op.drop_column("poliza", "recibo_pagado")
