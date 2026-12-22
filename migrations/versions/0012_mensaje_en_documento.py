"""El mensaje del siniestro, en `documento` (Q1, punto 5 de docs/39; P07; Guía v1.4 §5.1).

- `documento`: `contenido` (texto, 20.000 caracteres como mucho), `canal`, `recibido_el`, `avisos` de los detectores
  fijos, `contenido_borrado_en` y `no_confiable`, que la base no deja poner a falso.
- Mínimo privilegio: la aplicación da de alta y lee; de lo ya escrito solo cambia el estado y borra el contenido. No
  borra filas. Un disparador impide cambiar el contenido por otro (la huella dejaría de ser la suya) y volver a la
  cuarentena o cambiar lo ya decidido.

Revision ID: 0012
Revises: 0011
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0012"
down_revision = "0011"
branch_labels = None
depends_on = None

APP = "varios_app"


def _permisos(sentencias: str) -> None:
    op.execute(f"DO $$ BEGIN IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = '{APP}') THEN {sentencias} "
               "END IF; END $$")


def upgrade() -> None:
    op.add_column("documento", sa.Column("canal", sa.String(length=20), nullable=True))
    op.add_column("documento", sa.Column("recibido_el", sa.Date(), nullable=True))
    op.add_column("documento", sa.Column("contenido", sa.Text(), nullable=True))
    op.add_column("documento", sa.Column("contenido_borrado_en", sa.DateTime(timezone=True), nullable=True))
    op.add_column("documento", sa.Column("no_confiable", sa.Boolean(), server_default="true", nullable=False))
    op.add_column("documento", sa.Column("avisos", sa.JSON(), server_default="[]", nullable=False))
    op.create_check_constraint("no_confiable", "documento", "no_confiable")
    op.create_check_constraint("canal", "documento", "canal IS NULL OR canal IN ('correo', 'telefono', 'whatsapp', "
                                                     "'formulario', 'presencial')")
    op.create_check_constraint("contenido_largo", "documento", "length(contenido) <= 20000")
    op.create_check_constraint("contenido_borrado", "documento",
                               "contenido_borrado_en IS NULL OR contenido IS NULL")
    op.execute("""
        CREATE FUNCTION varios_documento_inmutable() RETURNS trigger LANGUAGE plpgsql AS
        $$ BEGIN
          IF NEW.contenido IS NOT NULL AND NEW.contenido IS DISTINCT FROM OLD.contenido THEN
            RAISE EXCEPTION 'El contenido de un documento no se cambia: solo se borra.';
          END IF;
          IF OLD.estado <> 'cuarentena' AND NEW.estado <> OLD.estado THEN
            RAISE EXCEPTION 'Un documento sale de la cuarentena una sola vez.';
          END IF;
          RETURN NEW;
        END $$
    """)
    op.execute("CREATE TRIGGER documento_inmutable BEFORE UPDATE ON documento "
               "FOR EACH ROW EXECUTE FUNCTION varios_documento_inmutable()")
    _permisos(f"REVOKE UPDATE, DELETE, TRUNCATE ON documento FROM {APP}; "
              f"GRANT UPDATE (estado, contenido, contenido_borrado_en) ON documento TO {APP};")


def downgrade() -> None:
    _permisos(f"REVOKE UPDATE (estado, contenido, contenido_borrado_en) ON documento FROM {APP}; "
              f"GRANT UPDATE, DELETE ON documento TO {APP};")
    op.execute("DROP TRIGGER documento_inmutable ON documento")
    op.execute("DROP FUNCTION varios_documento_inmutable()")
    for c in ("contenido_borrado", "contenido_largo", "canal", "no_confiable"):
        op.drop_constraint(c, "documento", type_="check")
    for c in ("avisos", "no_confiable", "contenido_borrado_en", "contenido", "recibido_el", "canal"):
        op.drop_column("documento", c)
