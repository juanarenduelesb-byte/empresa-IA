"""Aprobación de una capacidad ligada a la tarea y a los parámetros exactos, y botón de parada (P4, S6b; D-056
propuesta).

- `aprobacion`: `tarea_id`, `capacidad` y `huella_parametros` (SHA-256 de los parámetros validados) para las
  aprobaciones que pide la puerta; `usada_en` cuando se ejecutó con ella (una sola vez). Clave doble de mismo cliente
  hacia `tarea` (como la 0006) y una sola pendiente por tarea.
- `uso_herramienta`: `salida` (lo que devolvió, para repetir sin ejecutar otra vez) y `huella_parametros`.
- `parada`: nueva, con RLS forzada. La aplicación da de alta y lee, y de lo ya escrito solo puede cambiar las columnas
  de quitarla; no borra (queda el historial).

Revision ID: 0010
Revises: 0009
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0010"
down_revision = "0009"
branch_labels = None
depends_on = None

APP = "varios_app"


def upgrade() -> None:
    op.add_column("aprobacion", sa.Column("tarea_id", sa.Uuid(), nullable=True))
    op.add_column("aprobacion", sa.Column("capacidad", sa.String(length=100), nullable=True))
    op.add_column("aprobacion", sa.Column("huella_parametros", sa.String(length=64), nullable=True))
    op.add_column("aprobacion", sa.Column("usada_en", sa.DateTime(timezone=True), nullable=True))
    op.create_foreign_key(op.f("fk_aprobacion_tarea_id_tarea"), "aprobacion", "tarea", ["tarea_id"], ["id"],
                          ondelete="CASCADE")
    op.create_foreign_key("fk_aprobacion_tarea_id_mismo_cliente", "aprobacion", "tarea", ["cliente_id", "tarea_id"],
                          ["cliente_id", "id"])
    op.create_check_constraint(
        "de_capacidad", "aprobacion",
        "(tarea_id IS NULL AND capacidad IS NULL AND huella_parametros IS NULL AND usada_en IS NULL) "
        "OR (tarea_id IS NOT NULL AND capacidad IS NOT NULL AND length(huella_parametros) = 64)")
    op.create_check_constraint("usada_si_aprobada", "aprobacion", "usada_en IS NULL OR decision = 'aprobada'")
    op.create_index("uq_aprobacion_tarea_pendiente", "aprobacion", ["cliente_id", "tarea_id"], unique=True,
                    postgresql_where=sa.text("decision = 'pendiente' AND tarea_id IS NOT NULL"))

    op.add_column("uso_herramienta", sa.Column("salida", sa.JSON(), nullable=True))
    op.add_column("uso_herramienta", sa.Column("huella_parametros", sa.String(length=64), nullable=True))

    op.create_table(
        "parada",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("cliente_id", sa.Uuid(), nullable=False),
        sa.Column("capacidad", sa.String(length=100), nullable=True),
        sa.Column("motivo", sa.Text(), nullable=False),
        sa.Column("puesta_por", sa.String(length=200), nullable=False),
        sa.Column("puesta_en", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("quitada_por", sa.String(length=200), nullable=True),
        sa.Column("quitada_en", sa.DateTime(timezone=True), nullable=True),
        sa.Column("motivo_quitar", sa.Text(), nullable=True),
        sa.CheckConstraint("length(btrim(motivo)) > 0", name=op.f("ck_parada_motivo")),
        sa.CheckConstraint("(quitada_en IS NULL AND quitada_por IS NULL) OR (quitada_en IS NOT NULL AND quitada_por "
                           "IS NOT NULL AND length(btrim(motivo_quitar)) > 0)", name=op.f("ck_parada_quitada")),
        sa.ForeignKeyConstraint(["cliente_id"], ["cliente.id"], name=op.f("fk_parada_cliente_id_cliente"),
                                ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_parada")),
    )
    op.create_index(op.f("ix_parada_cliente_id"), "parada", ["cliente_id"], unique=False)
    op.create_index("uq_parada_puesta", "parada", ["cliente_id", "capacidad"], unique=True,
                    postgresql_nulls_not_distinct=True, postgresql_where=sa.text("quitada_en IS NULL"))
    op.execute("ALTER TABLE parada ENABLE ROW LEVEL SECURITY; ALTER TABLE parada FORCE ROW LEVEL SECURITY")
    op.execute("CREATE POLICY aislamiento ON parada USING (cliente_id = varios_cliente_actual()) "
               "WITH CHECK (cliente_id = varios_cliente_actual())")
    op.execute(f"""
        DO $$ BEGIN
          IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = '{APP}') THEN
            GRANT SELECT, INSERT ON parada TO {APP};
            GRANT UPDATE (quitada_por, quitada_en, motivo_quitar) ON parada TO {APP};
          END IF;
        END $$
    """)


def downgrade() -> None:
    op.drop_index("uq_parada_puesta", table_name="parada")
    op.drop_index(op.f("ix_parada_cliente_id"), table_name="parada")
    op.drop_table("parada")
    op.drop_column("uso_herramienta", "huella_parametros")
    op.drop_column("uso_herramienta", "salida")
    op.drop_index("uq_aprobacion_tarea_pendiente", table_name="aprobacion")
    op.drop_constraint("usada_si_aprobada", "aprobacion", type_="check")
    op.drop_constraint("de_capacidad", "aprobacion", type_="check")
    op.drop_constraint("fk_aprobacion_tarea_id_mismo_cliente", "aprobacion", type_="foreignkey")
    op.drop_constraint(op.f("fk_aprobacion_tarea_id_tarea"), "aprobacion", type_="foreignkey")
    op.drop_column("aprobacion", "usada_en")
    op.drop_column("aprobacion", "huella_parametros")
    op.drop_column("aprobacion", "capacidad")
    op.drop_column("aprobacion", "tarea_id")
