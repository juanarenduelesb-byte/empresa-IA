"""Las referencias entre tablas de cliente exigen el mismo cliente (repaso del 29/11, 05:30; D-038, propuesta).

Las claves foráneas se comprueban sin RLS (`PG-RLS-DOC`: «Referential integrity checks, such as unique or primary key
constraints and foreign key references, always bypass row security»): con `varios_app` y el cliente A fijado, la base
aceptaba una tarea de A colgada del encargo de B o un encargo de A con un autor de B (comprobado contra PostgreSQL 16).
Solo lo impedía el repositorio, que busca cada padre filtrando por cliente; y un borrado en B podía arrastrar filas
de A por el ON DELETE CASCADE.

Cada tabla con hijos recibe (cliente_id, id) único y cada referencia una segunda clave (cliente_id, columna) contra ese
par. La clave suelta de siempre se queda para su ON DELETE; la nueva no tiene acción, se comprueba al final de la
sentencia (cuando el CASCADE o el SET NULL ya se han aplicado) y con la columna a NULL no se mira (MATCH SIMPLE).

Revision ID: 0006
Revises: 0005
"""

from __future__ import annotations

from alembic import op

revision = "0006"
down_revision = "0005"
branch_labels = None
depends_on = None

PADRES = ("usuario", "solicitud", "plan", "tarea", "aprobacion")
REFERENCIAS = (
    ("solicitud", "autor_id", "usuario"),
    ("plan", "solicitud_id", "solicitud"),
    ("plan", "aprobado_por", "usuario"),
    ("tarea", "solicitud_id", "solicitud"),
    ("tarea", "plan_id", "plan"),
    ("documento", "solicitud_id", "solicitud"),
    ("documento", "subido_por", "usuario"),
    ("aprobacion", "solicitud_id", "solicitud"),
    ("aprobacion", "aprobador_id", "usuario"),
    ("ejecucion_modelo", "solicitud_id", "solicitud"),
    ("ejecucion_modelo", "tarea_id", "tarea"),
    ("uso_herramienta", "tarea_id", "tarea"),
    ("uso_herramienta", "aprobacion_id", "aprobacion"),
)


def upgrade() -> None:
    for t in PADRES:
        op.create_unique_constraint(f"uq_{t}_cliente_id_id", t, ["cliente_id", "id"])
    for t, col, destino in REFERENCIAS:
        op.create_foreign_key(f"fk_{t}_{col}_mismo_cliente", t, destino, ["cliente_id", col], ["cliente_id", "id"])


def downgrade() -> None:
    for t, col, _destino in REFERENCIAS:
        op.drop_constraint(f"fk_{t}_{col}_mismo_cliente", t, type_="foreignkey")
    for t in PADRES:
        op.drop_constraint(f"uq_{t}_cliente_id_id", t, type_="unique")
