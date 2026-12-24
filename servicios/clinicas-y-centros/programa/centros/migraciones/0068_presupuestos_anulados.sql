-- Migración 0068: presupuestos aceptados que luego no se hacen (repaso del 22/12/2026; PR10 de
-- servicios/empresas-y-autonomos/TERMINADO.md). Lo aceptado y firmado sigue sin cambiar: la anulación va aparte, una por
-- versión, con el día en que el cliente lo comunicó y si fue por su derecho a desistir o de acuerdo entre los dos.
CREATE TABLE pres_anulacion (
    version_id  INTEGER PRIMARY KEY REFERENCES pres_version(id),
    motivo      TEXT NOT NULL CHECK (motivo IN ('desistimiento', 'acuerdo')),
    dia         TEXT NOT NULL CHECK (dia GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]'),
    nota        TEXT CHECK (nota IS NULL OR length(nota) BETWEEN 1 AND 300),
    momento     TEXT NOT NULL,
    persona_id  INTEGER NOT NULL REFERENCES persona(id),
    CHECK (dia <= substr(momento, 1, 10))
);
CREATE TRIGGER pres_anulacion_solo_aceptados BEFORE INSERT ON pres_anulacion
WHEN (SELECT estado FROM pres_version WHERE id = NEW.version_id) IS NOT 'aceptado'
BEGIN SELECT RAISE(ABORT, 'Solo se anula un presupuesto aceptado'); END;
CREATE TRIGGER pres_anulacion_sin_cambios BEFORE UPDATE ON pres_anulacion
BEGIN SELECT RAISE(ABORT, 'Una anulación apuntada no cambia'); END;
CREATE TRIGGER pres_anulacion_sin_borrar BEFORE DELETE ON pres_anulacion
BEGIN SELECT RAISE(ABORT, 'Una anulación apuntada no se borra'); END;
