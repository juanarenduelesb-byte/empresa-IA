-- rehace-tablas (ver db.py: se aplica con las claves ajenas apagadas y se comprueban todas antes de confirmar)
-- Migración 0089: importar la carta y los ingredientes de un bar desde un archivo (N2, 27/12/2026). El primer día, un
-- restaurante tenía que escribir a mano cada plato y cada ingrediente. Se amplían los CHECK de importacion e
-- importacion_alta, como en la 0045 (ahí se explica legacy_alter_table).
PRAGMA legacy_alter_table = ON;
CREATE TABLE importacion_nueva (
    id              INTEGER PRIMARY KEY,
    tipo            TEXT NOT NULL
                    CHECK (tipo IN ('clientes', 'servicios', 'productos', 'bonos', 'citas', 'ventas', 'vehiculos',
                                    'partidas', 'platos', 'ingredientes')),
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
INSERT INTO importacion_nueva SELECT id, tipo, archivo, hoja, persona_id, momento, filas, creadas, repetidas, errores,
    deshecha_en, deshecha_por, quitadas, se_quedan FROM importacion;
DROP TABLE importacion;
ALTER TABLE importacion_nueva RENAME TO importacion;

CREATE TABLE importacion_alta_nueva (
    importacion_id  INTEGER NOT NULL REFERENCES importacion(id),
    tabla           TEXT NOT NULL
                    CHECK (tabla IN ('cliente', 'servicio', 'producto', 'bono', 'cita', 'venta_importada', 'vehiculo',
                                     'partida', 'plato', 'ingrediente')),
    ref_id          INTEGER NOT NULL,
    PRIMARY KEY (importacion_id, tabla, ref_id)
);
INSERT INTO importacion_alta_nueva SELECT importacion_id, tabla, ref_id FROM importacion_alta;
DROP TABLE importacion_alta;
ALTER TABLE importacion_alta_nueva RENAME TO importacion_alta;
PRAGMA legacy_alter_table = OFF;
