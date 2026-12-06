-- Migración 0024: Veterinaria I (V1, VE1 y VE2, 06/12/2026).
-- El cliente (dueño) tiene sus animales. Cada animal lleva su especie, raza, sexo, nacimiento, chip, alergias,
-- su peso por fechas (como las mediciones de nutrición: no se cambia ni se borra, se corrige con otro) y su
-- historia clínica por versiones (los mismos apartados que la historia común de fisio). Cada cita puede ser de un
-- animal, que tiene que ser del mismo dueño. Los animales no se borran: se dan de baja con su motivo.
-- Cartilla: pautas del centro (vacunas y desparasitaciones con su intervalo, que pone cada clínica) y dosis
-- puestas a cada animal con la próxima fecha calculada. Las dosis tampoco se cambian ni se borran.

CREATE TABLE animal (
    id                  INTEGER PRIMARY KEY,
    cliente_id          INTEGER NOT NULL REFERENCES cliente(id),
    nombre              TEXT NOT NULL CHECK (length(nombre) BETWEEN 1 AND 60),
    especie             TEXT NOT NULL CHECK (especie IN ('perro', 'gato', 'conejo', 'huron', 'ave', 'roedor',
                                                          'reptil', 'otra')),
    raza                TEXT CHECK (raza IS NULL OR length(raza) BETWEEN 1 AND 60),
    sexo                TEXT CHECK (sexo IS NULL OR sexo IN ('macho', 'hembra')),
    esterilizado        INTEGER NOT NULL DEFAULT 0 CHECK (esterilizado IN (0, 1)),
    fecha_nacimiento    TEXT CHECK (fecha_nacimiento IS NULL
                                    OR fecha_nacimiento GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]'),
    nacimiento_aprox    INTEGER NOT NULL DEFAULT 0 CHECK (nacimiento_aprox IN (0, 1)),
    chip                TEXT UNIQUE CHECK (chip IS NULL OR (length(chip) = 15 AND chip NOT GLOB '*[^0-9]*')),
    color               TEXT CHECK (color IS NULL OR length(color) BETWEEN 1 AND 60),
    alergias            TEXT CHECK (alergias IS NULL OR length(alergias) BETWEEN 1 AND 300),
    notas               TEXT CHECK (notas IS NULL OR length(notas) BETWEEN 1 AND 1000),
    baja                TEXT CHECK (baja IS NULL OR baja IN ('fallecido', 'otro_dueno', 'no_viene')),
    baja_fecha          TEXT,
    creado              TEXT NOT NULL,
    CHECK ((baja IS NULL) = (baja_fecha IS NULL))
);
CREATE INDEX animal_cliente ON animal (cliente_id);
CREATE TRIGGER animal_sin_borrar BEFORE DELETE ON animal
BEGIN SELECT RAISE(ABORT, 'Los animales no se borran: se dan de baja'); END;
CREATE TRIGGER animal_mismo_dueno BEFORE UPDATE OF cliente_id ON animal
BEGIN SELECT RAISE(ABORT, 'Un animal no cambia de dueño en su ficha: dalo de baja y dalo de alta con el nuevo'); END;

CREATE TABLE peso_animal (
    id              INTEGER PRIMARY KEY,
    animal_id       INTEGER NOT NULL REFERENCES animal(id),
    persona_id      INTEGER NOT NULL REFERENCES persona(id),
    cita_id         INTEGER REFERENCES cita(id),
    fecha           TEXT NOT NULL CHECK (fecha GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]'),
    momento         TEXT NOT NULL,
    peso_kg         REAL NOT NULL CHECK (peso_kg BETWEEN 0.01 AND 150),
    nota            TEXT CHECK (nota IS NULL OR length(nota) BETWEEN 1 AND 300),
    corrige_id      INTEGER REFERENCES peso_animal(id)
);
CREATE INDEX peso_animal_animal ON peso_animal (animal_id, fecha);
CREATE TRIGGER peso_animal_sin_cambios BEFORE UPDATE ON peso_animal
BEGIN SELECT RAISE(ABORT, 'Un peso no se modifica: apunta otro que lo corrija'); END;
CREATE TRIGGER peso_animal_sin_borrar BEFORE DELETE ON peso_animal
BEGIN SELECT RAISE(ABORT, 'Los pesos no se borran'); END;

-- Historia clínica del animal: los mismos apartados que `historia_clinica` (0018), por versiones.
CREATE TABLE historia_animal (
    id              INTEGER PRIMARY KEY,
    animal_id       INTEGER NOT NULL REFERENCES animal(id),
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
    UNIQUE (animal_id, version)
);
CREATE TRIGGER historia_animal_sin_cambios BEFORE UPDATE ON historia_animal
BEGIN SELECT RAISE(ABORT, 'La historia clínica no se modifica: guarda una versión nueva'); END;
CREATE TRIGGER historia_animal_sin_borrar BEFORE DELETE ON historia_animal
BEGIN SELECT RAISE(ABORT, 'La historia clínica no se borra'); END;

-- La cita es de un animal del mismo dueño (en los demás sectores se queda vacío).
ALTER TABLE cita ADD COLUMN animal_id INTEGER REFERENCES animal(id);
CREATE TRIGGER cita_animal_del_cliente BEFORE INSERT ON cita
WHEN NEW.animal_id IS NOT NULL
     AND NOT EXISTS (SELECT 1 FROM animal WHERE id = NEW.animal_id AND cliente_id = NEW.cliente_id)
BEGIN SELECT RAISE(ABORT, 'Ese animal no es de este cliente'); END;
CREATE TRIGGER cita_animal_del_cliente_cambio BEFORE UPDATE OF animal_id, cliente_id ON cita
WHEN NEW.animal_id IS NOT NULL
     AND NOT EXISTS (SELECT 1 FROM animal WHERE id = NEW.animal_id AND cliente_id = NEW.cliente_id)
BEGIN SELECT RAISE(ABORT, 'Ese animal no es de este cliente'); END;

-- Pautas de la cartilla: qué se pone, a qué especies y cada cuántos días toca la siguiente. Las pone cada clínica
-- (el perfil trae ejemplos marcados como tales). Se cambian y se retiran, no se borran.
CREATE TABLE pauta_dosis (
    id              INTEGER PRIMARY KEY,
    nombre          TEXT NOT NULL UNIQUE CHECK (length(nombre) BETWEEN 1 AND 80),
    tipo            TEXT NOT NULL CHECK (tipo IN ('vacuna', 'desparasitacion_interna', 'desparasitacion_externa')),
    especies        TEXT NOT NULL CHECK (json_valid(especies)),
    intervalo_dias  INTEGER NOT NULL CHECK (intervalo_dias BETWEEN 7 AND 1825),
    intervalo_ejemplo INTEGER NOT NULL DEFAULT 0 CHECK (intervalo_ejemplo IN (0, 1)),
    activa          INTEGER NOT NULL DEFAULT 1 CHECK (activa IN (0, 1))
);
CREATE TRIGGER pauta_dosis_sin_borrar BEFORE DELETE ON pauta_dosis
BEGIN SELECT RAISE(ABORT, 'Las pautas no se borran: se retiran'); END;

CREATE TABLE dosis (
    id              INTEGER PRIMARY KEY,
    animal_id       INTEGER NOT NULL REFERENCES animal(id),
    pauta_id        INTEGER NOT NULL REFERENCES pauta_dosis(id),
    persona_id      INTEGER NOT NULL REFERENCES persona(id),
    cita_id         INTEGER REFERENCES cita(id),
    fecha           TEXT NOT NULL CHECK (fecha GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]'),
    momento         TEXT NOT NULL,
    producto        TEXT CHECK (producto IS NULL OR length(producto) BETWEEN 1 AND 80),
    lote            TEXT CHECK (lote IS NULL OR length(lote) BETWEEN 1 AND 40),
    proxima         TEXT CHECK (proxima IS NULL OR proxima GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]'),
    nota            TEXT CHECK (nota IS NULL OR length(nota) BETWEEN 1 AND 300),
    corrige_id      INTEGER REFERENCES dosis(id),
    CHECK (proxima IS NULL OR proxima > fecha)
);
CREATE INDEX dosis_animal ON dosis (animal_id, fecha);
CREATE INDEX dosis_proxima ON dosis (proxima);
CREATE TRIGGER dosis_sin_cambios BEFORE UPDATE ON dosis
BEGIN SELECT RAISE(ABORT, 'Una dosis apuntada no se modifica: apunta otra que la corrija'); END;
CREATE TRIGGER dosis_sin_borrar BEFORE DELETE ON dosis
BEGIN SELECT RAISE(ABORT, 'Las dosis no se borran'); END;

-- Quién avisó al dueño de que le toca la próxima dosis, y cuándo (lo manda la persona por WhatsApp: nada sale
-- solo). Sirve para no avisar dos veces.
CREATE TABLE aviso_dosis (
    id              INTEGER PRIMARY KEY,
    dosis_id        INTEGER NOT NULL REFERENCES dosis(id),
    persona_id      INTEGER NOT NULL REFERENCES persona(id),
    momento         TEXT NOT NULL
);
CREATE INDEX aviso_dosis_dosis ON aviso_dosis (dosis_id);
CREATE TRIGGER aviso_dosis_sin_cambios BEFORE UPDATE ON aviso_dosis
BEGIN SELECT RAISE(ABORT, 'Un aviso apuntado no se modifica'); END;
CREATE TRIGGER aviso_dosis_sin_borrar BEFORE DELETE ON aviso_dosis
BEGIN SELECT RAISE(ABORT, 'Los avisos no se borran'); END;
