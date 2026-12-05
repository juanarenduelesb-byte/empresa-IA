-- Migración 0018: historia clínica común de salud y lo propio de fisio (C5, 05/12/2026).
-- La historia la reutilizan fisio, psicología y nutrición: valoración inicial (motivo, antecedentes, alergias,
-- medicación, hábitos, exploración y objetivos) por versiones, y la evolución de cada sesión en `nota_sesion`
-- con la escala de dolor de 0 a 10 (EVA). Nada se cambia ni se borra: lo nuevo es otra versión u otra nota.

CREATE TABLE historia_clinica (
    id              INTEGER PRIMARY KEY,
    cliente_id      INTEGER NOT NULL REFERENCES cliente(id),
    version         INTEGER NOT NULL CHECK (version >= 1),
    persona_id      INTEGER NOT NULL REFERENCES persona(id),
    momento         TEXT NOT NULL,
    motivo          TEXT CHECK (motivo IS NULL OR length(motivo) BETWEEN 1 AND 1000),
    antecedentes    TEXT CHECK (antecedentes IS NULL OR length(antecedentes) BETWEEN 1 AND 2000),
    alergias        TEXT CHECK (alergias IS NULL OR length(alergias) BETWEEN 1 AND 300),
    medicacion      TEXT CHECK (medicacion IS NULL OR length(medicacion) BETWEEN 1 AND 500),
    habitos         TEXT CHECK (habitos IS NULL OR length(habitos) BETWEEN 1 AND 1000),
    exploracion     TEXT CHECK (exploracion IS NULL OR length(exploracion) BETWEEN 1 AND 3000),
    objetivos       TEXT CHECK (objetivos IS NULL OR length(objetivos) BETWEEN 1 AND 1000),
    UNIQUE (cliente_id, version)
);
CREATE TRIGGER historia_sin_cambios BEFORE UPDATE ON historia_clinica
BEGIN SELECT RAISE(ABORT, 'La historia clínica no se modifica: guarda una versión nueva'); END;
CREATE TRIGGER historia_sin_borrar BEFORE DELETE ON historia_clinica
BEGIN SELECT RAISE(ABORT, 'La historia clínica no se borra'); END;

-- Escala de dolor de la sesión (0 = sin dolor, 10 = el peor imaginable). Vacía si no se midió.
ALTER TABLE nota_sesion ADD COLUMN dolor INTEGER CHECK (dolor IS NULL OR dolor BETWEEN 0 AND 10);

-- Biblioteca de ejercicios propia del centro. Se cambia (el plan ya entregado guarda su copia) y se retira,
-- pero no se borra.
CREATE TABLE ejercicio (
    id              INTEGER PRIMARY KEY,
    nombre          TEXT NOT NULL UNIQUE CHECK (length(nombre) BETWEEN 1 AND 80),
    zona            TEXT CHECK (zona IS NULL OR length(zona) BETWEEN 1 AND 40),
    descripcion     TEXT NOT NULL CHECK (length(descripcion) BETWEEN 1 AND 1000),
    series          INTEGER CHECK (series IS NULL OR series BETWEEN 1 AND 20),
    repeticiones    TEXT CHECK (repeticiones IS NULL OR length(repeticiones) BETWEEN 1 AND 40),
    activo          INTEGER NOT NULL DEFAULT 1 CHECK (activo IN (0, 1)),
    creado_por      INTEGER REFERENCES persona(id),
    creado_en       TEXT NOT NULL
);
CREATE TRIGGER ejercicio_sin_borrar BEFORE DELETE ON ejercicio
BEGIN SELECT RAISE(ABORT, 'Los ejercicios no se borran: se retiran'); END;

-- Plan de ejercicios entregado a un paciente: copia exacta de cada ejercicio tal como se le dio.
CREATE TABLE plan_ejercicios (
    id              INTEGER PRIMARY KEY,
    cliente_id      INTEGER NOT NULL REFERENCES cliente(id),
    persona_id      INTEGER NOT NULL REFERENCES persona(id),
    momento         TEXT NOT NULL,
    titulo          TEXT NOT NULL CHECK (length(titulo) BETWEEN 1 AND 80),
    indicaciones    TEXT CHECK (indicaciones IS NULL OR length(indicaciones) BETWEEN 1 AND 1000)
);
CREATE INDEX plan_ejercicios_cliente ON plan_ejercicios (cliente_id, momento);
CREATE TABLE plan_ejercicios_linea (
    id              INTEGER PRIMARY KEY,
    plan_id         INTEGER NOT NULL REFERENCES plan_ejercicios(id),
    orden           INTEGER NOT NULL,
    ejercicio_id    INTEGER NOT NULL REFERENCES ejercicio(id),
    nombre          TEXT NOT NULL,
    descripcion     TEXT NOT NULL,
    series          INTEGER CHECK (series IS NULL OR series BETWEEN 1 AND 20),
    repeticiones    TEXT CHECK (repeticiones IS NULL OR length(repeticiones) BETWEEN 1 AND 40),
    frecuencia      TEXT CHECK (frecuencia IS NULL OR length(frecuencia) BETWEEN 1 AND 60),
    nota            TEXT CHECK (nota IS NULL OR length(nota) BETWEEN 1 AND 300),
    UNIQUE (plan_id, orden)
);
CREATE TRIGGER plan_ejercicios_sin_cambios BEFORE UPDATE ON plan_ejercicios
BEGIN SELECT RAISE(ABORT, 'Un plan entregado no se modifica: haz uno nuevo'); END;
CREATE TRIGGER plan_ejercicios_sin_borrar BEFORE DELETE ON plan_ejercicios
BEGIN SELECT RAISE(ABORT, 'Los planes de ejercicios no se borran'); END;
CREATE TRIGGER plan_ejercicios_linea_sin_cambios BEFORE UPDATE ON plan_ejercicios_linea
BEGIN SELECT RAISE(ABORT, 'Un plan entregado no se modifica: haz uno nuevo'); END;
CREATE TRIGGER plan_ejercicios_linea_sin_borrar BEFORE DELETE ON plan_ejercicios_linea
BEGIN SELECT RAISE(ABORT, 'Los planes de ejercicios no se borran'); END;
