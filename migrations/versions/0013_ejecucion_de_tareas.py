"""Quién ejecuta las tareas (Q2, puntos a y g de docs/39).

`tarea`: `ejecucion_id` (el intento en curso) y `tomada_hasta` (hasta cuándo es de ese ejecutor). Van juntas y solo con
la tarea en marcha: así ningún cambio de estado deja un intento viejo a medias.

Revision ID: 0013
Revises: 0012
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0013"
down_revision = "0012"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("tarea", sa.Column("ejecucion_id", sa.Uuid(), nullable=True))
    op.add_column("tarea", sa.Column("tomada_hasta", sa.DateTime(timezone=True), nullable=True))
    op.create_check_constraint("ejecucion", "tarea", "(ejecucion_id IS NULL) = (tomada_hasta IS NULL)")
    op.create_check_constraint("ejecucion_en_marcha", "tarea", "ejecucion_id IS NULL OR estado = 'running'")


def downgrade() -> None:
    op.drop_constraint("ejecucion_en_marcha", "tarea", type_="check")
    op.drop_constraint("ejecucion", "tarea", type_="check")
    op.drop_column("tarea", "tomada_hasta")
    op.drop_column("tarea", "ejecucion_id")
