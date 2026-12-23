"""Aviso de mensaje repetido con un espacio de más (Q9, docs/39).

`documento.huella_normal`: la huella del texto sin espacios, mayúsculas ni signos invisibles. La calcula la aplicación
al recibirlo. Lo recibido antes se queda sin ella (el texto puede estar ya borrado): no avisa contra esos mensajes.

Revision ID: 0018
Revises: 0017
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0018"
down_revision = "0017"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("documento", sa.Column("huella_normal", sa.String(length=64), nullable=True))
    op.create_check_constraint("huella_normal", "documento", "huella_normal IS NULL OR length(huella_normal) = 64")
    op.create_index("ix_documento_cliente_huella_normal", "documento", ["cliente_id", "huella_normal"])


def downgrade() -> None:
    op.drop_index("ix_documento_cliente_huella_normal", table_name="documento")
    op.drop_constraint("huella_normal", "documento", type_="check")
    op.drop_column("documento", "huella_normal")
