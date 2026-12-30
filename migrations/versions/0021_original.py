"""Los documentos originales del conocimiento de cada cliente (NX2, semana S7).

- `original`: el texto tal como llegó, con su huella, quién lo subió y quién puede leerlo. Entra en cuarentena. La
  aplicación da de alta, lee y cambia solo la decisión; un disparador no deja cambiar el texto, solo borrarlo entero.
- `fuente.original_id`: de qué original salen las fichas que se buscan.

Revision ID: 0021
Revises: 0020
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0021"
down_revision = "0020"
branch_labels = None
depends_on = None

APP = "varios_app"


def upgrade() -> None:
    op.create_table(
        "original",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("cliente_id", sa.Uuid(), nullable=False),
        sa.Column("nombre", sa.String(length=200), nullable=False),
        sa.Column("titulo", sa.String(length=200), nullable=False),
        sa.Column("tamano_bytes", sa.BigInteger(), nullable=False),
        sa.Column("huella_sha256", sa.String(length=64), nullable=False),
        sa.Column("contenido", sa.Text(), nullable=True),
        sa.Column("lectores", sa.JSON(), server_default="[]", nullable=False),
        sa.Column("avisos", sa.JSON(), server_default="[]", nullable=False),
        sa.Column("estado", sa.String(length=12), server_default="cuarentena", nullable=False),
        sa.Column("subido_por", sa.Uuid(), nullable=False),
        sa.Column("creado_en", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("decidido_por", sa.Uuid(), nullable=True),
        sa.Column("decidido_en", sa.DateTime(timezone=True), nullable=True),
        sa.Column("motivo", sa.Text(), nullable=True),
        sa.CheckConstraint("estado IN ('cuarentena', 'aceptado', 'retirado', 'rechazado')",
                           name=op.f("ck_original_estado")),
        sa.CheckConstraint("length(huella_sha256) = 64", name=op.f("ck_original_huella")),
        sa.CheckConstraint("length(contenido) <= 200000", name=op.f("ck_original_largo")),
        sa.CheckConstraint("(estado = 'rechazado') = (contenido IS NULL)", name=op.f("ck_original_borrado")),
        sa.CheckConstraint("estado = 'cuarentena' OR (decidido_por IS NOT NULL AND length(btrim(motivo)) > 0)",
                           name=op.f("ck_original_decidido")),
        sa.ForeignKeyConstraint(["cliente_id"], ["cliente.id"], name=op.f("fk_original_cliente_id_cliente"),
                                ondelete="RESTRICT"),
        *(sa.ForeignKeyConstraint([c], ["usuario.id"], name=op.f(f"fk_original_{c}_usuario"))
          for c in ("subido_por", "decidido_por")),
        *(sa.ForeignKeyConstraint(["cliente_id", c], ["usuario.cliente_id", "usuario.id"],
                                  name=f"fk_original_{c}_mismo_cliente") for c in ("subido_por", "decidido_por")),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_original")),
        sa.UniqueConstraint("cliente_id", "id", name="uq_original_cliente_id_id"),
    )
    op.create_index(op.f("ix_original_cliente_id"), "original", ["cliente_id"], unique=False)
    # El mismo texto, una vez; si se rechazó (y se borró), se puede volver a traer.
    op.create_index("uq_original_huella", "original", ["cliente_id", "huella_sha256"], unique=True,
                    postgresql_where=sa.text("estado <> 'rechazado'"))
    op.execute("ALTER TABLE original ENABLE ROW LEVEL SECURITY; ALTER TABLE original FORCE ROW LEVEL SECURITY")
    op.execute("CREATE POLICY aislamiento ON original USING (cliente_id = varios_cliente_actual()) "
               "WITH CHECK (cliente_id = varios_cliente_actual())")
    op.execute("""
        CREATE FUNCTION varios_original_inmutable() RETURNS trigger LANGUAGE plpgsql AS
        $$ BEGIN
          IF NEW.contenido IS NOT NULL AND NEW.contenido IS DISTINCT FROM OLD.contenido THEN
            RAISE EXCEPTION 'El texto de un original no se cambia: solo se borra entero.';
          END IF;
          RETURN NEW;
        END $$
    """)
    op.execute("CREATE TRIGGER original_inmutable BEFORE UPDATE ON original "
               "FOR EACH ROW EXECUTE FUNCTION varios_original_inmutable()")
    op.add_column("fuente", sa.Column("original_id", sa.Uuid(), nullable=True))
    op.create_foreign_key(op.f("fk_fuente_original_id_original"), "fuente", "original", ["original_id"], ["id"])
    op.create_foreign_key("fk_fuente_original_id_mismo_cliente", "fuente", "original", ["cliente_id", "original_id"],
                          ["cliente_id", "id"])
    # Con el cliente vacío, la clave doble no se comprueba: una fuente común no puede apuntar al original de nadie.
    op.create_check_constraint(op.f("ck_fuente_original_con_cliente"), "fuente",
                               "original_id IS NULL OR cliente_id IS NOT NULL")
    op.execute(f"DO $$ BEGIN IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = '{APP}') THEN "
               f"GRANT SELECT, INSERT ON original TO {APP}; "
               f"GRANT UPDATE (estado, contenido, decidido_por, decidido_en, motivo) ON original TO {APP}; "
               "END IF; END $$")


def downgrade() -> None:
    op.drop_constraint(op.f("ck_fuente_original_con_cliente"), "fuente", type_="check")
    op.drop_constraint("fk_fuente_original_id_mismo_cliente", "fuente", type_="foreignkey")
    op.drop_constraint(op.f("fk_fuente_original_id_original"), "fuente", type_="foreignkey")
    op.drop_column("fuente", "original_id")
    op.drop_table("original")
    op.execute("DROP FUNCTION varios_original_inmutable()")
