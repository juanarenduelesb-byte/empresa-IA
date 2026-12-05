-- Importar y exportar (C1, N22): cada importación con lo que dio de alta, para poder deshacerla, y cada
-- exportación del centro (quién se llevó los datos y cuándo; no se cambia ni se borra).
CREATE TABLE importacion (
    id              INTEGER PRIMARY KEY,
    tipo            TEXT NOT NULL CHECK (tipo IN ('clientes', 'servicios', 'productos', 'bonos')),
    archivo         TEXT NOT NULL,
    hoja            TEXT,
    persona_id      INTEGER NOT NULL REFERENCES persona(id),
    momento         TEXT NOT NULL,
    filas           INTEGER NOT NULL,
    creadas         INTEGER NOT NULL,
    repetidas       INTEGER NOT NULL,
    errores         INTEGER NOT NULL,
    deshecha_en     TEXT,
    deshecha_por    INTEGER REFERENCES persona(id),
    quitadas        INTEGER,
    se_quedan       INTEGER
);

-- Lo que dio de alta cada importación (sin clave ajena a propósito: deshacer borra la fila de destino).
CREATE TABLE importacion_alta (
    importacion_id  INTEGER NOT NULL REFERENCES importacion(id),
    tabla           TEXT NOT NULL CHECK (tabla IN ('cliente', 'servicio', 'producto', 'bono')),
    ref_id          INTEGER NOT NULL,
    PRIMARY KEY (importacion_id, tabla, ref_id)
);

CREATE TABLE exportacion (
    id              INTEGER PRIMARY KEY,
    persona_id      INTEGER NOT NULL REFERENCES persona(id),
    momento         TEXT NOT NULL,
    tamano          INTEGER NOT NULL,
    clientes        INTEGER NOT NULL
);
CREATE TRIGGER exportacion_sin_cambios BEFORE UPDATE ON exportacion
BEGIN SELECT RAISE(ABORT, 'El registro de exportaciones no se modifica'); END;
CREATE TRIGGER exportacion_sin_borrar BEFORE DELETE ON exportacion
BEGIN SELECT RAISE(ABORT, 'El registro de exportaciones no se borra'); END;
