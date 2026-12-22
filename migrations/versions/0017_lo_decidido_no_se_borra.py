"""Lo decidido no se borra de rebote (Q8, revisión independiente).

- Borrar un encargo borraba en cascada su decisión, su extracción, su propuesta y su revisión, aunque la aplicación no
  tenga permiso para borrarlas: la cascada no lo mira. Ahora la base no deja borrar un encargo que las tenga (RESTRICT).
- Mínimo privilegio (`OWASP-BD`): la aplicación nunca borra tareas, planes, aprobaciones, usos ni pólizas, ni reescribe
  un uso, un plan o una póliza. Pierde esos permisos.

Revision ID: 0017
Revises: 0016
"""

from __future__ import annotations

from alembic import op

revision = "0017"
down_revision = "0016"
branch_labels = None
depends_on = None

APP = "varios_app"
TABLAS = ("decision_ceo", "extraccion", "propuesta", "revision")


def _permisos(sentencias: str) -> None:
    op.execute(f"DO $$ BEGIN IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = '{APP}') THEN {sentencias} "
               "END IF; END $$")


def _claves(ondelete: str) -> None:
    for t in TABLAS:
        nombre = op.f(f"fk_{t}_solicitud_id_solicitud")
        op.drop_constraint(nombre, t, type_="foreignkey")
        op.create_foreign_key(nombre, t, "solicitud", ["solicitud_id"], ["id"], ondelete=ondelete)


def upgrade() -> None:
    _claves("RESTRICT")
    _permisos(f"REVOKE DELETE, TRUNCATE ON tarea, plan, aprobacion FROM {APP}; "
              f"REVOKE UPDATE, DELETE, TRUNCATE ON uso_herramienta FROM {APP}; "
              f"REVOKE UPDATE ON plan FROM {APP}; "
              f"REVOKE INSERT, UPDATE, DELETE, TRUNCATE ON poliza FROM {APP};")


def downgrade() -> None:
    _permisos(f"GRANT INSERT, UPDATE, DELETE ON poliza TO {APP}; GRANT UPDATE ON plan TO {APP}; "
              f"GRANT UPDATE, DELETE ON uso_herramienta TO {APP}; GRANT DELETE ON tarea, plan, aprobacion TO {APP};")
    _claves("CASCADE")
