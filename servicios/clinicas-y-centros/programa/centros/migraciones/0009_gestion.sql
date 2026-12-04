-- Migración 0009: gestión desde la pantalla (B2, 04/12/2026).
-- Horario propio por persona, festivos y ausencias, plantillas de consentimiento del centro y textos de avisos.

-- Horario propio de una persona. Si no tiene filas, trabaja el horario del centro. Lo que vale cada día es lo
-- que se cruza con el horario del centro: nadie da citas con el centro cerrado.
CREATE TABLE horario_persona (
    id              INTEGER PRIMARY KEY,
    persona_id      INTEGER NOT NULL REFERENCES persona(id),
    dia_semana      INTEGER NOT NULL CHECK (dia_semana BETWEEN 0 AND 6),
    abre            TEXT NOT NULL,
    cierra          TEXT NOT NULL,
    CHECK (abre < cierra)
);
CREATE INDEX horario_persona_dia ON horario_persona (persona_id, dia_semana);

-- Días sin citas: festivo del centro (persona_id vacío) o ausencia de una persona (vacaciones, formación…).
CREATE TABLE festivo (
    id              INTEGER PRIMARY KEY,
    fecha           TEXT NOT NULL CHECK (length(fecha) = 10),
    persona_id      INTEGER REFERENCES persona(id),
    motivo          TEXT NOT NULL CHECK (length(motivo) BETWEEN 1 AND 80),
    creado_por      INTEGER NOT NULL REFERENCES persona(id),
    creado_en       TEXT NOT NULL
);
CREATE UNIQUE INDEX festivo_unico ON festivo (fecha, IFNULL(persona_id, 0));

-- Plantillas de consentimiento del centro. Una con el mismo nombre que una del programa la sustituye; una
-- nueva se añade a las del sector. Lo firmado guarda su texto y su versión, así que cambiar una plantilla
-- no toca nada de lo ya firmado.
CREATE TABLE plantilla_consentimiento (
    id                  INTEGER PRIMARY KEY,
    nombre              TEXT NOT NULL UNIQUE CHECK (length(nombre) BETWEEN 1 AND 80),
    version             TEXT NOT NULL,
    pide_explicacion    INTEGER NOT NULL DEFAULT 1 CHECK (pide_explicacion IN (0, 1)),
    parrafos            TEXT NOT NULL,
    activa              INTEGER NOT NULL DEFAULT 1 CHECK (activa IN (0, 1)),
    cambiada_por        INTEGER NOT NULL REFERENCES persona(id),
    cambiada_en         TEXT NOT NULL
);

-- Texto propio de cada aviso (vacío: el del programa).
ALTER TABLE aviso_config ADD COLUMN texto TEXT CHECK (texto IS NULL OR length(texto) BETWEEN 1 AND 500);
