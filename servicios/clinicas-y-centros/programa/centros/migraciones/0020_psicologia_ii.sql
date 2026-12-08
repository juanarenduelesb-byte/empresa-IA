-- Migración 0020: Psicología II (D2, PS2 a PS4, 06/12/2026).
-- Videollamada: cada profesional pone su enlace (una sala fija de un servicio externo) y los servicios online
-- lo llevan en la cita y en el recordatorio. El programa no conecta con ningún servicio: solo guarda el enlace.
-- Tareas para el paciente: plantillas del centro y tareas entregadas (copia exacta, como los planes de fisio).
-- Consentimientos de menores: firman los dos progenitores o uno con el motivo por el que no firma el otro.

ALTER TABLE persona ADD COLUMN enlace_video TEXT
    CHECK (enlace_video IS NULL OR (length(enlace_video) BETWEEN 12 AND 300 AND enlace_video LIKE 'https://%'));

-- Servicio que se hace por videollamada (sin sala, con el enlace de quien atiende).
ALTER TABLE servicio ADD COLUMN online INTEGER NOT NULL DEFAULT 0 CHECK (online IN (0, 1));
-- Centros de psicología que ya existían: su sesión online de ejemplo pasa a ser online.
UPDATE servicio SET online = 1
 WHERE nombre = 'Sesión online' AND necesita_sala = 0 AND (SELECT sector FROM centro) = 'psicologia';

-- Plantillas de tareas del centro (registro de pensamientos, actividades agradables…). Se cambian y se retiran,
-- pero no se borran: lo ya entregado guarda su copia.
CREATE TABLE tarea_plantilla (
    id              INTEGER PRIMARY KEY,
    titulo          TEXT NOT NULL UNIQUE CHECK (length(titulo) BETWEEN 1 AND 80),
    instrucciones   TEXT NOT NULL CHECK (length(instrucciones) BETWEEN 1 AND 2000),
    activa          INTEGER NOT NULL DEFAULT 1 CHECK (activa IN (0, 1)),
    creada_por      INTEGER REFERENCES persona(id),
    creada_en       TEXT NOT NULL
);
CREATE TRIGGER tarea_plantilla_sin_borrar BEFORE DELETE ON tarea_plantilla
BEGIN SELECT RAISE(ABORT, 'Las plantillas de tareas no se borran: se retiran'); END;

-- Tarea entregada a un paciente: copia exacta de lo que se le dio. No se cambia ni se borra.
CREATE TABLE tarea_paciente (
    id              INTEGER PRIMARY KEY,
    cliente_id      INTEGER NOT NULL REFERENCES cliente(id),
    persona_id      INTEGER NOT NULL REFERENCES persona(id),
    plantilla_id    INTEGER REFERENCES tarea_plantilla(id),
    momento         TEXT NOT NULL,
    titulo          TEXT NOT NULL CHECK (length(titulo) BETWEEN 1 AND 80),
    instrucciones   TEXT NOT NULL CHECK (length(instrucciones) BETWEEN 1 AND 2000),
    para_cuando     TEXT CHECK (para_cuando IS NULL OR length(para_cuando) BETWEEN 1 AND 60)
);
CREATE INDEX tarea_paciente_cliente ON tarea_paciente (cliente_id, momento);
CREATE TRIGGER tarea_paciente_sin_cambios BEFORE UPDATE ON tarea_paciente
BEGIN SELECT RAISE(ABORT, 'Una tarea entregada no se modifica: entrega otra'); END;
CREATE TRIGGER tarea_paciente_sin_borrar BEFORE DELETE ON tarea_paciente
BEGIN SELECT RAISE(ABORT, 'Las tareas entregadas no se borran'); END;

-- Firmas de los progenitores (o tutores) en un consentimiento de menores. La primera firma es también la del
-- consentimiento; la segunda, si la hay, va aquí con su huella, que además sale en el texto firmado.
CREATE TABLE consentimiento_firmante (
    consentimiento_id   INTEGER NOT NULL REFERENCES consentimiento(id),
    orden               INTEGER NOT NULL CHECK (orden IN (1, 2)),
    nombre              TEXT NOT NULL CHECK (length(nombre) BETWEEN 1 AND 120),
    relacion            TEXT NOT NULL CHECK (length(relacion) BETWEEN 1 AND 40),
    firma_png           BLOB NOT NULL,
    firma_sha256        TEXT NOT NULL,
    PRIMARY KEY (consentimiento_id, orden)
);
CREATE TRIGGER firmante_sin_cambios BEFORE UPDATE ON consentimiento_firmante
BEGIN SELECT RAISE(ABORT, 'Un consentimiento firmado no se modifica'); END;
CREATE TRIGGER firmante_sin_borrar BEFORE DELETE ON consentimiento_firmante
BEGIN SELECT RAISE(ABORT, 'Un consentimiento firmado no se borra'); END;
