-- rehace-tablas (ver db.py: se aplica con las claves ajenas apagadas y se comprueban todas antes de confirmar)
-- Migración 0033: Taller, ficha del vehículo e importar vehículos (T2, 12/12/2026; TA10 de TERMINADO.md).
-- 1. Kilómetros de cada vehículo: cada lectura es una fila que no se cambia ni se borra (como el peso de los
--    animales); una mal apuntada se corrige con otra que dice cuál corrige. Vienen de la ficha («a mano»), de una
--    importación o de la recepción de una orden (T3).
-- 2. Importar vehículos: importacion e importacion_alta se rehacen para ampliar sus CHECK (como en la 0023).
-- 3. Un vehículo sigue sin poder borrarse, salvo al deshacer la importación que lo dio de alta si aún no tiene
--    ninguna orden: entonces se quitan con él su primer dueño y sus kilómetros importados (lo que se haya apuntado
--    después en el programa lo hace «usado» y se queda; lo comprueba `importar.deshacer`).

CREATE TABLE importacion_nueva (
    id              INTEGER PRIMARY KEY,
    tipo            TEXT NOT NULL
                    CHECK (tipo IN ('clientes', 'servicios', 'productos', 'bonos', 'citas', 'ventas', 'vehiculos')),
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
                    CHECK (tabla IN ('cliente', 'servicio', 'producto', 'bono', 'cita', 'venta_importada', 'vehiculo')),
    ref_id          INTEGER NOT NULL,
    PRIMARY KEY (importacion_id, tabla, ref_id)
);
INSERT INTO importacion_alta_nueva SELECT importacion_id, tabla, ref_id FROM importacion_alta;
DROP TABLE importacion_alta;
ALTER TABLE importacion_alta_nueva RENAME TO importacion_alta;

CREATE TABLE vehiculo_km (
    id              INTEGER PRIMARY KEY,
    vehiculo_id     INTEGER NOT NULL REFERENCES vehiculo(id),
    km              INTEGER NOT NULL CHECK (km BETWEEN 0 AND 3000000),
    fecha           TEXT NOT NULL CHECK (fecha GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]'),
    origen          TEXT NOT NULL CHECK (origen IN ('a_mano', 'importado', 'orden')),
    orden_id        INTEGER REFERENCES orden(id),
    persona_id      INTEGER NOT NULL REFERENCES persona(id),
    nota            TEXT CHECK (nota IS NULL OR length(nota) BETWEEN 1 AND 300),
    corrige_id      INTEGER REFERENCES vehiculo_km(id),
    momento         TEXT NOT NULL,
    CHECK ((origen = 'orden') = (orden_id IS NOT NULL))
);
CREATE INDEX vehiculo_km_vehiculo ON vehiculo_km (vehiculo_id, fecha, id);
CREATE UNIQUE INDEX vehiculo_km_una_correccion ON vehiculo_km (corrige_id) WHERE corrige_id IS NOT NULL;
CREATE TRIGGER vehiculo_km_sin_cambios BEFORE UPDATE ON vehiculo_km
BEGIN SELECT RAISE(ABORT, 'Los kilómetros apuntados no se cambian: se corrigen con otra lectura'); END;

-- Borrar un vehículo (y su historia de dueños y sus kilómetros) solo vale al deshacer su importación, si no tiene
-- órdenes. Los mensajes son los de la 0032.
DROP TRIGGER vehiculo_sin_borrar;
CREATE TRIGGER vehiculo_sin_borrar BEFORE DELETE ON vehiculo
WHEN NOT (EXISTS (SELECT 1 FROM importacion_alta ia JOIN importacion i ON i.id = ia.importacion_id
                  WHERE ia.tabla = 'vehiculo' AND ia.ref_id = OLD.id AND i.deshecha_en IS NULL)
          AND NOT EXISTS (SELECT 1 FROM orden WHERE vehiculo_id = OLD.id))
BEGIN SELECT RAISE(ABORT, 'Los vehículos no se borran: se dan de baja'); END;

DROP TRIGGER vehiculo_dueno_sin_borrar;
CREATE TRIGGER vehiculo_dueno_sin_borrar BEFORE DELETE ON vehiculo_dueno
WHEN NOT (EXISTS (SELECT 1 FROM importacion_alta ia JOIN importacion i ON i.id = ia.importacion_id
                  WHERE ia.tabla = 'vehiculo' AND ia.ref_id = OLD.vehiculo_id AND i.deshecha_en IS NULL)
          AND NOT EXISTS (SELECT 1 FROM orden WHERE vehiculo_id = OLD.vehiculo_id))
BEGIN SELECT RAISE(ABORT, 'La historia de dueños no se borra'); END;

CREATE TRIGGER vehiculo_km_sin_borrar BEFORE DELETE ON vehiculo_km
WHEN NOT (OLD.origen = 'importado'
          AND EXISTS (SELECT 1 FROM importacion_alta ia JOIN importacion i ON i.id = ia.importacion_id
                      WHERE ia.tabla = 'vehiculo' AND ia.ref_id = OLD.vehiculo_id AND i.deshecha_en IS NULL)
          AND NOT EXISTS (SELECT 1 FROM orden WHERE vehiculo_id = OLD.vehiculo_id))
BEGIN SELECT RAISE(ABORT, 'Los kilómetros apuntados no se borran: se corrigen con otra lectura'); END;
