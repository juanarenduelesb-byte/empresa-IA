-- Migración 0078: Hostelería, registros de cocina (24/12/2026; HO12 a HO17 de servicios/hosteleria/TERMINADO.md).
-- Reglamento (CE) 852/2004, art. 5; RD 1021/2022, art. 4.1 y 20; RD 1086/2020, art. 30 (servicios/hosteleria/normativa.md).
-- El plan es del local y lo firma su responsable. Lo apuntado no se cambia ni se borra. Temperaturas en décimas de grado.

CREATE TABLE cocina_punto (
    id                  INTEGER PRIMARY KEY,
    nombre              TEXT NOT NULL UNIQUE COLLATE NOCASE CHECK (length(nombre) BETWEEN 2 AND 60),
    regla               TEXT NOT NULL,
    min_d               INTEGER CHECK (min_d IS NULL OR min_d BETWEEN -1000 AND 3000),
    max_d               INTEGER CHECK (max_d IS NULL OR max_d BETWEEN -1000 AND 3000),
    -- Hora tope de cada lectura del día (una o dos).
    hora_1              TEXT NOT NULL CHECK (length(hora_1) = 5),
    hora_2              TEXT CHECK (hora_2 IS NULL OR (length(hora_2) = 5 AND hora_2 > hora_1)),
    activo              INTEGER NOT NULL DEFAULT 1 CHECK (activo IN (0, 1)),
    CHECK (min_d IS NOT NULL OR max_d IS NOT NULL),
    CHECK (min_d IS NULL OR max_d IS NULL OR min_d < max_d)
);

CREATE TABLE cocina_lectura (
    id                  INTEGER PRIMARY KEY,
    punto_id            INTEGER NOT NULL REFERENCES cocina_punto(id),
    fecha               TEXT NOT NULL,
    turno               INTEGER NOT NULL CHECK (turno IN (1, 2)),
    valor_d             INTEGER NOT NULL CHECK (valor_d BETWEEN -1000 AND 3000),
    -- El límite que había ese día: si luego cambia el plan, lo apuntado se sigue entendiendo.
    min_d               INTEGER,
    max_d               INTEGER,
    fuera               INTEGER NOT NULL CHECK (fuera IN (0, 1)),
    nota                TEXT CHECK (nota IS NULL OR length(nota) <= 200),
    persona_id          INTEGER NOT NULL REFERENCES persona(id),
    momento             TEXT NOT NULL
);
CREATE INDEX cocina_lectura_dia ON cocina_lectura (fecha, punto_id, turno, id);

CREATE TABLE cocina_medida (
    lectura_id          INTEGER PRIMARY KEY REFERENCES cocina_lectura(id),
    texto               TEXT NOT NULL CHECK (length(texto) BETWEEN 3 AND 300),
    persona_id          INTEGER NOT NULL REFERENCES persona(id),
    momento             TEXT NOT NULL
);

-- Enfriar (de 60 °C a 10 °C en menos de dos horas) y recalentar (74 °C durante 15 segundos, en una hora).
CREATE TABLE cocina_proceso (
    id                  INTEGER PRIMARY KEY,
    tipo                TEXT NOT NULL CHECK (tipo IN ('enfriar', 'recalentar')),
    nombre              TEXT NOT NULL CHECK (length(nombre) BETWEEN 2 AND 80),
    inicio              TEXT NOT NULL,
    persona_id          INTEGER NOT NULL REFERENCES persona(id)
);
CREATE TABLE cocina_proceso_lectura (
    id                  INTEGER PRIMARY KEY,
    proceso_id          INTEGER NOT NULL REFERENCES cocina_proceso(id),
    valor_d             INTEGER NOT NULL CHECK (valor_d BETWEEN -1000 AND 3000),
    quince              INTEGER NOT NULL DEFAULT 0 CHECK (quince IN (0, 1)),
    persona_id          INTEGER NOT NULL REFERENCES persona(id),
    momento             TEXT NOT NULL
);
CREATE TABLE cocina_proceso_fin (
    proceso_id          INTEGER PRIMARY KEY REFERENCES cocina_proceso(id),
    resultado           TEXT NOT NULL CHECK (resultado IN ('bien', 'descartado')),
    nota                TEXT CHECK (nota IS NULL OR length(nota) <= 300),
    persona_id          INTEGER NOT NULL REFERENCES persona(id),
    momento             TEXT NOT NULL
);

CREATE TABLE limpieza_zona (
    id                  INTEGER PRIMARY KEY,
    nombre              TEXT NOT NULL UNIQUE COLLATE NOCASE CHECK (length(nombre) BETWEEN 2 AND 60),
    como                TEXT NOT NULL CHECK (length(como) BETWEEN 3 AND 300),
    cada_dias           INTEGER NOT NULL CHECK (cada_dias IN (1, 7, 30)),
    activo              INTEGER NOT NULL DEFAULT 1 CHECK (activo IN (0, 1))
);
CREATE TABLE limpieza_zona_hecha (
    id                  INTEGER PRIMARY KEY,
    zona_id             INTEGER NOT NULL REFERENCES limpieza_zona(id),
    fecha               TEXT NOT NULL,
    nota                TEXT CHECK (nota IS NULL OR length(nota) <= 200),
    persona_id          INTEGER NOT NULL REFERENCES persona(id),
    momento             TEXT NOT NULL,
    UNIQUE (zona_id, fecha)
);

CREATE TABLE comida_testigo (
    id                  INTEGER PRIMARY KEY,
    plato               TEXT NOT NULL CHECK (length(plato) BETWEEN 2 AND 80),
    motivo              TEXT NOT NULL CHECK (length(motivo) BETWEEN 3 AND 120),
    fecha               TEXT NOT NULL,
    gramos              INTEGER NOT NULL CHECK (gramos BETWEEN 100 AND 5000),
    donde               TEXT NOT NULL CHECK (donde IN ('nevera', 'congelador')),
    guardar_hasta       TEXT NOT NULL,
    persona_id          INTEGER NOT NULL REFERENCES persona(id),
    momento             TEXT NOT NULL
);
CREATE TABLE comida_testigo_tirada (
    testigo_id          INTEGER PRIMARY KEY REFERENCES comida_testigo(id),
    persona_id          INTEGER NOT NULL REFERENCES persona(id),
    momento             TEXT NOT NULL
);

-- El plan firmado por el responsable: una copia entera cada vez.
CREATE TABLE cocina_plan (
    numero              INTEGER PRIMARY KEY,
    responsable         TEXT NOT NULL CHECK (length(responsable) BETWEEN 3 AND 80),
    persona_id          INTEGER NOT NULL REFERENCES persona(id),
    momento             TEXT NOT NULL,
    contenido           TEXT NOT NULL,
    huella              TEXT NOT NULL CHECK (length(huella) = 64)
);
CREATE TRIGGER cocina_lectura_sin_cambios BEFORE UPDATE ON cocina_lectura
BEGIN SELECT RAISE(ABORT, 'Lo apuntado en cocina no se cambia: se apunta otra vez, con una nota'); END;
CREATE TRIGGER cocina_lectura_sin_borrar BEFORE DELETE ON cocina_lectura
BEGIN SELECT RAISE(ABORT, 'Lo apuntado en cocina no se borra'); END;
CREATE TRIGGER cocina_medida_sin_cambios BEFORE UPDATE ON cocina_medida
BEGIN SELECT RAISE(ABORT, 'Lo apuntado en cocina no se cambia: se apunta otra vez, con una nota'); END;
CREATE TRIGGER cocina_medida_sin_borrar BEFORE DELETE ON cocina_medida
BEGIN SELECT RAISE(ABORT, 'Lo apuntado en cocina no se borra'); END;
CREATE TRIGGER cocina_proceso_sin_cambios BEFORE UPDATE ON cocina_proceso
BEGIN SELECT RAISE(ABORT, 'Lo apuntado en cocina no se cambia: se apunta otra vez, con una nota'); END;
CREATE TRIGGER cocina_proceso_sin_borrar BEFORE DELETE ON cocina_proceso
BEGIN SELECT RAISE(ABORT, 'Lo apuntado en cocina no se borra'); END;
CREATE TRIGGER cocina_proceso_lectura_sin_cambios BEFORE UPDATE ON cocina_proceso_lectura
BEGIN SELECT RAISE(ABORT, 'Lo apuntado en cocina no se cambia: se apunta otra vez, con una nota'); END;
CREATE TRIGGER cocina_proceso_lectura_sin_borrar BEFORE DELETE ON cocina_proceso_lectura
BEGIN SELECT RAISE(ABORT, 'Lo apuntado en cocina no se borra'); END;
CREATE TRIGGER cocina_proceso_fin_sin_cambios BEFORE UPDATE ON cocina_proceso_fin
BEGIN SELECT RAISE(ABORT, 'Lo apuntado en cocina no se cambia: se apunta otra vez, con una nota'); END;
CREATE TRIGGER cocina_proceso_fin_sin_borrar BEFORE DELETE ON cocina_proceso_fin
BEGIN SELECT RAISE(ABORT, 'Lo apuntado en cocina no se borra'); END;
CREATE TRIGGER limpieza_zona_hecha_sin_cambios BEFORE UPDATE ON limpieza_zona_hecha
BEGIN SELECT RAISE(ABORT, 'Lo apuntado en cocina no se cambia: se apunta otra vez, con una nota'); END;
CREATE TRIGGER limpieza_zona_hecha_sin_borrar BEFORE DELETE ON limpieza_zona_hecha
BEGIN SELECT RAISE(ABORT, 'Lo apuntado en cocina no se borra'); END;
CREATE TRIGGER comida_testigo_sin_cambios BEFORE UPDATE ON comida_testigo
BEGIN SELECT RAISE(ABORT, 'Lo apuntado en cocina no se cambia: se apunta otra vez, con una nota'); END;
CREATE TRIGGER comida_testigo_sin_borrar BEFORE DELETE ON comida_testigo
BEGIN SELECT RAISE(ABORT, 'Lo apuntado en cocina no se borra'); END;
CREATE TRIGGER comida_testigo_tirada_sin_cambios BEFORE UPDATE ON comida_testigo_tirada
BEGIN SELECT RAISE(ABORT, 'Lo apuntado en cocina no se cambia: se apunta otra vez, con una nota'); END;
CREATE TRIGGER comida_testigo_tirada_sin_borrar BEFORE DELETE ON comida_testigo_tirada
BEGIN SELECT RAISE(ABORT, 'Lo apuntado en cocina no se borra'); END;
CREATE TRIGGER cocina_plan_sin_cambios BEFORE UPDATE ON cocina_plan
BEGIN SELECT RAISE(ABORT, 'Lo apuntado en cocina no se cambia: se apunta otra vez, con una nota'); END;
CREATE TRIGGER cocina_plan_sin_borrar BEFORE DELETE ON cocina_plan
BEGIN SELECT RAISE(ABORT, 'Lo apuntado en cocina no se borra'); END;
