-- Migración 0012: Dental terminado (B5, 04/12/2026).
-- Firma de aceptación del presupuesto en la tablet y consentimientos que piden los tratamientos dentales.

-- Aceptación firmada de un presupuesto: el documento exacto que se firma (centro, paciente, número, líneas
-- aceptadas y no aceptadas, totales), su huella SHA-256, la imagen de la firma y su huella, fecha, hora y quién
-- la recogió. Una por plan. No se cambia ni se borra: si el paciente cambia de idea, se hace un plan nuevo.
CREATE TABLE presupuesto_aceptacion (
    id                  INTEGER PRIMARY KEY,
    plan_id             INTEGER NOT NULL UNIQUE REFERENCES plan_tratamiento(id),
    documento           TEXT NOT NULL,
    documento_sha256    TEXT NOT NULL CHECK (length(documento_sha256) = 64),
    firma_png           BLOB NOT NULL,
    firma_sha256        TEXT NOT NULL CHECK (length(firma_sha256) = 64),
    firmado_en          TEXT NOT NULL,
    persona_id          INTEGER NOT NULL REFERENCES persona(id)
);
CREATE TRIGGER presupuesto_aceptacion_sin_cambios BEFORE UPDATE ON presupuesto_aceptacion
BEGIN SELECT RAISE(ABORT, 'Una aceptación firmada no se modifica: haz un plan nuevo'); END;
CREATE TRIGGER presupuesto_aceptacion_sin_borrar BEFORE DELETE ON presupuesto_aceptacion
BEGIN SELECT RAISE(ABORT, 'Una aceptación firmada no se borra'); END;

-- Clínicas que ya existían: los tratamientos de ejemplo piden su consentimiento (la cita avisa si falta).
UPDATE servicio SET consentimiento = 'Extracción'
 WHERE nombre = 'Extracción simple' AND consentimiento IS NULL AND (SELECT sector FROM centro) = 'dental';
UPDATE servicio SET consentimiento = nombre
 WHERE nombre IN ('Implante', 'Endodoncia', 'Blanqueamiento') AND consentimiento IS NULL
   AND (SELECT sector FROM centro) = 'dental';
