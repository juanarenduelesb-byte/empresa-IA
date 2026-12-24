-- rehace-tablas (ver db.py: se aplica con las claves ajenas apagadas y se comprueban todas antes de confirmar)
-- Migración 0076: repaso del 24/12/2026. Cuando un animal cambia de dueño, el programa pide darlo de baja («Ha cambiado
-- de dueño») y darlo de alta con el nuevo, pero el chip era único en toda la tabla: con su chip, el alta fallaba
-- siempre. El chip sigue sin repetirse entre los animales de la clínica; solo deja de contar el de esas bajas.
-- `animal` se rehace para quitar el UNIQUE de la columna. Los disparadores de cita y de la lista de espera la nombran:
-- con legacy_alter_table, SQLite no los comprueba al renombrar (como en 0045 y 0055).

PRAGMA legacy_alter_table = ON;
CREATE TABLE animal_nueva (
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
    chip                TEXT CHECK (chip IS NULL OR (length(chip) = 15 AND chip NOT GLOB '*[^0-9]*')),
    color               TEXT CHECK (color IS NULL OR length(color) BETWEEN 1 AND 60),
    alergias            TEXT CHECK (alergias IS NULL OR length(alergias) BETWEEN 1 AND 300),
    notas               TEXT CHECK (notas IS NULL OR length(notas) BETWEEN 1 AND 1000),
    baja                TEXT CHECK (baja IS NULL OR baja IN ('fallecido', 'otro_dueno', 'no_viene')),
    baja_fecha          TEXT,
    creado              TEXT NOT NULL,
    CHECK ((baja IS NULL) = (baja_fecha IS NULL))
);
INSERT INTO animal_nueva (id, cliente_id, nombre, especie, raza, sexo, esterilizado, fecha_nacimiento, nacimiento_aprox,
    chip, color, alergias, notas, baja, baja_fecha, creado)
SELECT id, cliente_id, nombre, especie, raza, sexo, esterilizado, fecha_nacimiento, nacimiento_aprox,
    chip, color, alergias, notas, baja, baja_fecha, creado FROM animal;
DROP TABLE animal;
ALTER TABLE animal_nueva RENAME TO animal;
PRAGMA legacy_alter_table = OFF;

CREATE INDEX animal_cliente ON animal (cliente_id);
CREATE UNIQUE INDEX animal_chip ON animal (chip) WHERE chip IS NOT NULL AND (baja IS NULL OR baja <> 'otro_dueno');
CREATE TRIGGER animal_sin_borrar BEFORE DELETE ON animal
BEGIN SELECT RAISE(ABORT, 'Los animales no se borran: se dan de baja'); END;
CREATE TRIGGER animal_mismo_dueno BEFORE UPDATE OF cliente_id ON animal
BEGIN SELECT RAISE(ABORT, 'Un animal no cambia de dueño en su ficha: dalo de baja y dalo de alta con el nuevo'); END;
