-- rehace-tablas (ver db.py: se aplica con las claves ajenas apagadas y se comprueban todas antes de confirmar)
-- Migración 0023: ideas del informe del 05/12 (D5, 06/12/2026).
-- 1. Imagen en cada ejercicio de la biblioteca de fisio (JPEG, PNG o WebP en la carpeta de archivos, por su
--    huella SHA-256, como las fotos de las fichas). El plan entregado guarda la imagen que tenía el ejercicio al
--    darlo: cambiarla luego en la biblioteca no cambia lo entregado.
-- 2. Importar citas futuras y el historial de ventas del programa anterior. Las ventas antiguas NO son tickets de
--    la caja (no se facturan ni cuentan en el cierre ni en los informes de este programa): van a su propia tabla
--    y se ven en la ficha de cada cliente.

ALTER TABLE ejercicio ADD COLUMN imagen_sha256 TEXT
    CHECK (imagen_sha256 IS NULL OR length(imagen_sha256) = 64);
ALTER TABLE ejercicio ADD COLUMN imagen_mime TEXT
    CHECK (imagen_mime IS NULL OR imagen_mime IN ('image/jpeg', 'image/png', 'image/webp'));
ALTER TABLE plan_ejercicios_linea ADD COLUMN imagen_sha256 TEXT
    CHECK (imagen_sha256 IS NULL OR length(imagen_sha256) = 64);
ALTER TABLE plan_ejercicios_linea ADD COLUMN imagen_mime TEXT
    CHECK (imagen_mime IS NULL OR imagen_mime IN ('image/jpeg', 'image/png', 'image/webp'));

-- importacion e importacion_alta se rehacen para ampliar sus CHECK; importacion_alta apunta a importacion por
-- el nombre y no cambia.
CREATE TABLE importacion_nueva (
    id              INTEGER PRIMARY KEY,
    tipo            TEXT NOT NULL
                    CHECK (tipo IN ('clientes', 'servicios', 'productos', 'bonos', 'citas', 'ventas')),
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
                    CHECK (tabla IN ('cliente', 'servicio', 'producto', 'bono', 'cita', 'venta_importada')),
    ref_id          INTEGER NOT NULL,
    PRIMARY KEY (importacion_id, tabla, ref_id)
);
INSERT INTO importacion_alta_nueva SELECT importacion_id, tabla, ref_id FROM importacion_alta;
DROP TABLE importacion_alta;
ALTER TABLE importacion_alta_nueva RENAME TO importacion_alta;

-- Historial de ventas del programa anterior: solo consulta. No se cambia; se quita deshaciendo la importación.
CREATE TABLE venta_importada (
    id              INTEGER PRIMARY KEY,
    importacion_id  INTEGER NOT NULL REFERENCES importacion(id),
    cliente_id      INTEGER NOT NULL REFERENCES cliente(id),
    fecha           TEXT NOT NULL CHECK (fecha GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]'),
    concepto        TEXT NOT NULL CHECK (length(concepto) BETWEEN 1 AND 120),
    importe_cent    INTEGER NOT NULL CHECK (importe_cent BETWEEN 0 AND 10000000),
    profesional     TEXT CHECK (profesional IS NULL OR length(profesional) BETWEEN 1 AND 120),
    forma_pago      TEXT CHECK (forma_pago IS NULL OR length(forma_pago) BETWEEN 1 AND 40),
    documento       TEXT CHECK (documento IS NULL OR length(documento) BETWEEN 1 AND 40)
);
CREATE INDEX venta_importada_cliente ON venta_importada (cliente_id, fecha);
CREATE TRIGGER venta_importada_sin_cambios BEFORE UPDATE ON venta_importada
BEGIN SELECT RAISE(ABORT, 'El historial importado no se cambia: deshaz la importación y vuelve a importarlo'); END;
