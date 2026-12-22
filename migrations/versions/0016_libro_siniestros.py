"""Libro-registro de siniestros (Q5, punto 8 de docs/39; RD 287/2021, arts. 14 y 15 c).

- `libro_siniestro`: nueva, con RLS forzada y claves dobles de mismo cliente. La aplicación da de alta y lee; después
  solo cambia el número de parte, la liquidación y la reclamación. No borra, y el encargo, la revisión y la póliza no se
  pueden borrar mientras estén en el libro (RESTRICT).
- Un disparador impide cambiar un número de parte ya puesto.

Revision ID: 0016
Revises: 0015
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0016"
down_revision = "0015"
branch_labels = None
depends_on = None

APP = "varios_app"
REFERENCIAS = (("solicitud_id", "solicitud"), ("revision_id", "revision"), ("poliza_id", "poliza"))


def upgrade() -> None:
    op.create_unique_constraint("uq_poliza_cliente_id_id", "poliza", ["cliente_id", "id"])
    op.create_table(
        "libro_siniestro",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("cliente_id", sa.Uuid(), nullable=False),
        sa.Column("solicitud_id", sa.Uuid(), nullable=False),
        sa.Column("revision_id", sa.Uuid(), nullable=False),
        sa.Column("serie", sa.String(length=20), nullable=False),
        sa.Column("numero", sa.Integer(), nullable=False),
        sa.Column("poliza_id", sa.Uuid(), nullable=False),
        sa.Column("poliza_numero", sa.String(length=60), nullable=False),
        sa.Column("fecha_ocurrencia", sa.Date(), nullable=True),
        sa.Column("fecha_conocimiento", sa.Date(), nullable=True),
        sa.Column("fecha_declaracion", sa.Date(), nullable=False),
        sa.Column("fecha_liquidacion", sa.Date(), nullable=True),
        sa.Column("reclamacion", sa.String(length=20), server_default="ninguna", nullable=False),
        sa.Column("numero_parte", sa.String(length=100), nullable=True),
        sa.Column("anotado_por", sa.String(length=200), nullable=False),
        sa.Column("creado_en", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.CheckConstraint("numero > 0", name=op.f("ck_libro_siniestro_numero")),
        sa.CheckConstraint("reclamacion IN ('ninguna', 'por_clasificar', 'judicial', 'administrativa', 'defensor', "
                           "'otra')", name=op.f("ck_libro_siniestro_reclamacion")),
        sa.CheckConstraint("fecha_liquidacion IS NULL OR fecha_liquidacion >= fecha_declaracion",
                           name=op.f("ck_libro_siniestro_liquidacion")),
        sa.ForeignKeyConstraint(["cliente_id"], ["cliente.id"], name=op.f("fk_libro_siniestro_cliente_id_cliente"),
                                ondelete="RESTRICT"),
        *(sa.ForeignKeyConstraint([c], [f"{d}.id"], name=op.f(f"fk_libro_siniestro_{c}_{d}"), ondelete="RESTRICT")
          for c, d in REFERENCIAS),
        *(sa.ForeignKeyConstraint(["cliente_id", c], [f"{d}.cliente_id", f"{d}.id"],
                                  name=f"fk_libro_siniestro_{c}_mismo_cliente") for c, d in REFERENCIAS),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_libro_siniestro")),
        sa.UniqueConstraint("cliente_id", "serie", "numero", name="uq_libro_siniestro_cliente_serie_numero"),
        sa.UniqueConstraint("cliente_id", "solicitud_id", name="uq_libro_siniestro_cliente_solicitud"),
    )
    op.create_index(op.f("ix_libro_siniestro_cliente_id"), "libro_siniestro", ["cliente_id"], unique=False)
    op.execute("ALTER TABLE libro_siniestro ENABLE ROW LEVEL SECURITY; "
               "ALTER TABLE libro_siniestro FORCE ROW LEVEL SECURITY")
    op.execute("CREATE POLICY aislamiento ON libro_siniestro USING (cliente_id = varios_cliente_actual()) "
               "WITH CHECK (cliente_id = varios_cliente_actual())")
    op.execute("""
        CREATE FUNCTION varios_libro_parte_fijo() RETURNS trigger LANGUAGE plpgsql AS
        $$ BEGIN
          IF OLD.numero_parte IS NOT NULL AND NEW.numero_parte IS DISTINCT FROM OLD.numero_parte THEN
            RAISE EXCEPTION 'El número de parte ya está en el libro: no se cambia.';
          END IF;
          RETURN NEW;
        END $$
    """)
    op.execute("CREATE TRIGGER libro_parte_fijo BEFORE UPDATE ON libro_siniestro "
               "FOR EACH ROW EXECUTE FUNCTION varios_libro_parte_fijo()")
    op.execute(f"DO $$ BEGIN IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = '{APP}') THEN "
               f"GRANT SELECT, INSERT ON libro_siniestro TO {APP}; "
               f"GRANT UPDATE (numero_parte, fecha_liquidacion, reclamacion) ON libro_siniestro TO {APP}; "
               "END IF; END $$")


def downgrade() -> None:
    op.drop_table("libro_siniestro")
    op.execute("DROP FUNCTION varios_libro_parte_fijo()")
    op.drop_constraint("uq_poliza_cliente_id_id", "poliza", type_="unique")
