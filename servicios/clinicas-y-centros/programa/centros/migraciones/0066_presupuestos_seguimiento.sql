-- Migración 0066: seguimiento de los presupuestos (B3, 22/12/2026; PR3 y PR11 de
-- servicios/empresas-y-autonomos/TERMINADO.md). Cada contacto queda apuntado y no cambia. El programa no manda nada: deja
-- el mensaje preparado y apunta que la persona lo abrió para mandarlo.
CREATE TABLE pres_contacto (
    id          INTEGER PRIMARY KEY,
    version_id  INTEGER NOT NULL REFERENCES pres_version(id),
    tipo        TEXT NOT NULL CHECK (tipo IN ('envio', 'recordatorio', 'nota')),
    medio       TEXT CHECK (medio IS NULL OR medio IN ('whatsapp', 'correo', 'telefono', 'en_mano')),
    texto       TEXT CHECK (texto IS NULL OR length(texto) BETWEEN 1 AND 1000),
    momento     TEXT NOT NULL,
    persona_id  INTEGER NOT NULL REFERENCES persona(id),
    CHECK ((tipo = 'nota') = (medio IS NULL)),
    CHECK (tipo != 'nota' OR texto IS NOT NULL)
);
CREATE INDEX pres_contacto_version ON pres_contacto (version_id, momento, id);
CREATE TRIGGER pres_contacto_sin_cambios BEFORE UPDATE ON pres_contacto
BEGIN SELECT RAISE(ABORT, 'Lo apuntado en el seguimiento no cambia'); END;
CREATE TRIGGER pres_contacto_sin_borrar BEFORE DELETE ON pres_contacto
BEGIN SELECT RAISE(ABORT, 'Lo apuntado en el seguimiento no se borra'); END;

CREATE TABLE pres_ajustes (
    id                  INTEGER PRIMARY KEY CHECK (id = 1),
    dias_recordatorio   INTEGER NOT NULL CHECK (dias_recordatorio BETWEEN 1 AND 60)
);
