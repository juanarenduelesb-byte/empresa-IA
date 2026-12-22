-- Migración 0065: el logo de los presupuestos (B2, 22/12/2026; PR2 de servicios/empresas-y-autonomos/TERMINADO.md).
-- Un solo logo, en JPEG (la pantalla lo convierte antes de mandarlo): el PDF lo mete tal cual, sin librería de imágenes.
CREATE TABLE pres_logo (
    id          INTEGER PRIMARY KEY CHECK (id = 1),
    jpeg        BLOB NOT NULL CHECK (length(jpeg) BETWEEN 100 AND 600000),
    ancho       INTEGER NOT NULL CHECK (ancho BETWEEN 1 AND 2000),
    alto        INTEGER NOT NULL CHECK (alto BETWEEN 1 AND 2000),
    cambiado    TEXT NOT NULL
);
