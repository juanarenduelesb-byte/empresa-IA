-- Migración 0002: registro de quién abre o cambia cada ficha de cliente (C2, 03/12/2026).
-- El área «Seguridad» de la arquitectura pide saber quién ve cada ficha; en dental hay datos de salud.
-- Solo se añade: no se borra ni se edita desde el programa.

CREATE TABLE acceso_ficha (
    id              INTEGER PRIMARY KEY,
    persona_id      INTEGER NOT NULL REFERENCES persona(id),
    cliente_id      INTEGER NOT NULL REFERENCES cliente(id),
    accion          TEXT NOT NULL CHECK (accion IN ('ver', 'crear', 'cambiar')),
    momento         TEXT NOT NULL
);
CREATE INDEX acceso_ficha_cliente ON acceso_ficha (cliente_id, momento);

CREATE TRIGGER acceso_ficha_sin_cambios BEFORE UPDATE ON acceso_ficha
BEGIN
    SELECT RAISE(ABORT, 'El registro de accesos no se modifica');
END;

CREATE TRIGGER acceso_ficha_sin_borrar BEFORE DELETE ON acceso_ficha
BEGIN
    SELECT RAISE(ABORT, 'El registro de accesos no se borra');
END;
