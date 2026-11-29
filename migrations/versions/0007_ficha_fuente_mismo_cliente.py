"""ficha_fuente solo une una ficha y una fuente que pueda ver su cliente (repaso del 29/11, 07:50; amplía D-038).

La 0006 dejó fuera `ficha_fuente`: una ficha de un cliente puede citar una fuente común (cliente nulo), y la clave
doble (cliente_id, fuente_id) de la 0006 no lo admitiría. Pero las claves foráneas se saltan la RLS (`PG-RLS-DOC`), así
que con `varios_app` y el cliente A fijado la base aceptaba una fila de A que unía la ficha de B, o una ficha de A con
una fuente de B (comprobado contra PostgreSQL 16 antes del arreglo).

La regla, en un disparador antes de insertar o cambiar: la ficha es del mismo cliente que la fila (o las dos comunes) y
la fuente es común o de ese mismo cliente. El disparador corre con los permisos de quien escribe, así que además solo
ve lo que su RLS le deja ver; la condición explícita cubre al administrador, que se salta la RLS.

Revision ID: 0007
Revises: 0006
"""

from __future__ import annotations

from alembic import op

revision = "0007"
down_revision = "0006"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        """
        CREATE FUNCTION varios_ficha_fuente_mismo_cliente() RETURNS trigger LANGUAGE plpgsql AS $$
        BEGIN
          IF NOT EXISTS (SELECT 1 FROM ficha_conocimiento f
                         WHERE f.id = NEW.ficha_id AND f.cliente_id IS NOT DISTINCT FROM NEW.cliente_id) THEN
            RAISE EXCEPTION 'ficha_fuente_mismo_cliente: la ficha no es del cliente de la fila';
          END IF;
          IF NOT EXISTS (SELECT 1 FROM fuente u
                         WHERE u.id = NEW.fuente_id
                           AND (u.cliente_id IS NULL OR u.cliente_id IS NOT DISTINCT FROM NEW.cliente_id)) THEN
            RAISE EXCEPTION 'ficha_fuente_mismo_cliente: la fuente no es común ni del cliente de la fila';
          END IF;
          RETURN NEW;
        END $$
        """
    )
    op.execute(
        "CREATE TRIGGER ficha_fuente_mismo_cliente BEFORE INSERT OR UPDATE ON ficha_fuente "
        "FOR EACH ROW EXECUTE FUNCTION varios_ficha_fuente_mismo_cliente()"
    )


def downgrade() -> None:
    op.execute("DROP TRIGGER IF EXISTS ficha_fuente_mismo_cliente ON ficha_fuente")
    op.execute("DROP FUNCTION IF EXISTS varios_ficha_fuente_mismo_cliente()")
