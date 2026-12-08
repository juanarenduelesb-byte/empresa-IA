-- Migración 0021: Nutrición I (D3, NU1 y NU2, 06/12/2026).
-- Mediciones: peso, talla, grasa, músculo y perímetros de cada consulta. No se cambian ni se borran: si una
-- está mal, se apunta otra que la corrige (como las notas de sesión). El IMC y su tramo se calculan en código.
-- Objetivo: cada vez que cambia se guarda uno nuevo; vale el último.
-- Planes de dieta: plantillas del centro (se cambian y se retiran, no se borran) y planes entregados con copia
-- exacta del menú semanal, como los planes de ejercicios de fisio y las tareas de psicología.

CREATE TABLE medicion (
    id              INTEGER PRIMARY KEY,
    cliente_id      INTEGER NOT NULL REFERENCES cliente(id),
    persona_id      INTEGER NOT NULL REFERENCES persona(id),
    cita_id         INTEGER REFERENCES cita(id),
    fecha           TEXT NOT NULL CHECK (fecha GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]'),
    momento         TEXT NOT NULL,
    talla_cm        REAL CHECK (talla_cm IS NULL OR talla_cm BETWEEN 40 AND 250),
    peso_kg         REAL CHECK (peso_kg IS NULL OR peso_kg BETWEEN 2 AND 400),
    grasa_pct       REAL CHECK (grasa_pct IS NULL OR grasa_pct BETWEEN 2 AND 75),
    musculo_kg      REAL CHECK (musculo_kg IS NULL OR musculo_kg BETWEEN 1 AND 150),
    cintura_cm      REAL CHECK (cintura_cm IS NULL OR cintura_cm BETWEEN 20 AND 250),
    cadera_cm       REAL CHECK (cadera_cm IS NULL OR cadera_cm BETWEEN 20 AND 250),
    brazo_cm        REAL CHECK (brazo_cm IS NULL OR brazo_cm BETWEEN 5 AND 100),
    muslo_cm        REAL CHECK (muslo_cm IS NULL OR muslo_cm BETWEEN 10 AND 150),
    nota            TEXT CHECK (nota IS NULL OR length(nota) BETWEEN 1 AND 300),
    corrige_id      INTEGER REFERENCES medicion(id),
    CHECK (COALESCE(peso_kg, grasa_pct, musculo_kg, cintura_cm, cadera_cm, brazo_cm, muslo_cm) IS NOT NULL)
);
CREATE INDEX medicion_cliente ON medicion (cliente_id, fecha);
CREATE TRIGGER medicion_sin_cambios BEFORE UPDATE ON medicion
BEGIN SELECT RAISE(ABORT, 'Una medición no se modifica: apunta otra que la corrija'); END;
CREATE TRIGGER medicion_sin_borrar BEFORE DELETE ON medicion
BEGIN SELECT RAISE(ABORT, 'Las mediciones no se borran'); END;

CREATE TABLE objetivo_nutricion (
    id              INTEGER PRIMARY KEY,
    cliente_id      INTEGER NOT NULL REFERENCES cliente(id),
    persona_id      INTEGER NOT NULL REFERENCES persona(id),
    momento         TEXT NOT NULL,
    peso_kg         REAL CHECK (peso_kg IS NULL OR peso_kg BETWEEN 2 AND 400),
    grasa_pct       REAL CHECK (grasa_pct IS NULL OR grasa_pct BETWEEN 2 AND 75),
    cintura_cm      REAL CHECK (cintura_cm IS NULL OR cintura_cm BETWEEN 20 AND 250),
    para_fecha      TEXT CHECK (para_fecha IS NULL OR para_fecha GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]'),
    texto           TEXT CHECK (texto IS NULL OR length(texto) BETWEEN 1 AND 300)
);
CREATE INDEX objetivo_nutricion_cliente ON objetivo_nutricion (cliente_id, momento);
CREATE TRIGGER objetivo_sin_cambios BEFORE UPDATE ON objetivo_nutricion
BEGIN SELECT RAISE(ABORT, 'Un objetivo no se modifica: pon otro'); END;
CREATE TRIGGER objetivo_sin_borrar BEFORE DELETE ON objetivo_nutricion
BEGIN SELECT RAISE(ABORT, 'Los objetivos no se borran'); END;

-- Menú semanal guardado como JSON: {"Lunes": {"Desayuno": "…", …}, …}. Lo valida el código.
CREATE TABLE dieta_plantilla (
    id              INTEGER PRIMARY KEY,
    titulo          TEXT NOT NULL UNIQUE CHECK (length(titulo) BETWEEN 1 AND 80),
    indicaciones    TEXT CHECK (indicaciones IS NULL OR length(indicaciones) BETWEEN 1 AND 1500),
    menu            TEXT NOT NULL CHECK (json_valid(menu)),
    activa          INTEGER NOT NULL DEFAULT 1 CHECK (activa IN (0, 1)),
    creada_por      INTEGER REFERENCES persona(id),
    creada_en       TEXT NOT NULL
);
CREATE TRIGGER dieta_plantilla_sin_borrar BEFORE DELETE ON dieta_plantilla
BEGIN SELECT RAISE(ABORT, 'Las plantillas de dieta no se borran: se retiran'); END;

CREATE TABLE plan_dieta (
    id              INTEGER PRIMARY KEY,
    cliente_id      INTEGER NOT NULL REFERENCES cliente(id),
    persona_id      INTEGER NOT NULL REFERENCES persona(id),
    plantilla_id    INTEGER REFERENCES dieta_plantilla(id),
    momento         TEXT NOT NULL,
    titulo          TEXT NOT NULL CHECK (length(titulo) BETWEEN 1 AND 80),
    indicaciones    TEXT CHECK (indicaciones IS NULL OR length(indicaciones) BETWEEN 1 AND 1500),
    menu            TEXT NOT NULL CHECK (json_valid(menu))
);
CREATE INDEX plan_dieta_cliente ON plan_dieta (cliente_id, momento);
CREATE TRIGGER plan_dieta_sin_cambios BEFORE UPDATE ON plan_dieta
BEGIN SELECT RAISE(ABORT, 'Un plan de dieta entregado no se modifica: haz otro'); END;
CREATE TRIGGER plan_dieta_sin_borrar BEFORE DELETE ON plan_dieta
BEGIN SELECT RAISE(ABORT, 'Los planes de dieta no se borran'); END;
