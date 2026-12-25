-- Migración 0082: Hostelería, ventas del TPV traídas de un archivo (25/12/2026; HO10 de servicios/hosteleria/TERMINADO.md).
-- El cierre del día sale del TPV en CSV o Excel: qué platos y cuántos. Aquí no se cobra ni se factura nada.
-- Un día solo puede estar una vez: si se trajo mal, se deshace y se vuelve a traer.

CREATE TABLE venta_archivo (
    id                  INTEGER PRIMARY KEY,
    nombre              TEXT NOT NULL CHECK (length(nombre) <= 200),
    huella              TEXT NOT NULL CHECK (length(huella) = 64),
    persona_id          INTEGER NOT NULL REFERENCES persona(id),
    momento             TEXT NOT NULL
);
CREATE TABLE venta_archivo_deshecho (
    archivo_id          INTEGER PRIMARY KEY REFERENCES venta_archivo(id),
    persona_id          INTEGER NOT NULL REFERENCES persona(id),
    momento             TEXT NOT NULL
);
CREATE TABLE venta_dia (
    id                  INTEGER PRIMARY KEY,
    archivo_id          INTEGER NOT NULL REFERENCES venta_archivo(id),
    fecha               TEXT NOT NULL,
    -- Como lo llama el TPV. Sin plato: no descuenta nada (bebidas, pan, suplementos).
    nombre              TEXT NOT NULL,
    plato_id            INTEGER REFERENCES plato(id),
    unidades_d          INTEGER NOT NULL CHECK (unidades_d BETWEEN 0 AND 10000000),
    importe_cent        INTEGER
);
CREATE INDEX venta_dia_fecha ON venta_dia (fecha, archivo_id);

-- Cómo se llama cada plato en el TPV: se dice una vez y vale para los siguientes archivos.
CREATE TABLE venta_nombre (
    clave               TEXT PRIMARY KEY,
    plato_id            INTEGER REFERENCES plato(id),
    persona_id          INTEGER NOT NULL REFERENCES persona(id),
    momento             TEXT NOT NULL
);

ALTER TABLE almacen_movimiento ADD COLUMN venta_archivo_id INTEGER REFERENCES venta_archivo(id);

CREATE TRIGGER venta_archivo_sin_cambios BEFORE UPDATE ON venta_archivo
BEGIN SELECT RAISE(ABORT, 'Lo traído del TPV no se cambia: se deshace'); END;
CREATE TRIGGER venta_archivo_sin_borrar BEFORE DELETE ON venta_archivo
BEGIN SELECT RAISE(ABORT, 'Lo traído del TPV no se borra: se deshace'); END;
CREATE TRIGGER venta_dia_sin_cambios BEFORE UPDATE ON venta_dia
BEGIN SELECT RAISE(ABORT, 'Lo traído del TPV no se cambia: se deshace'); END;
CREATE TRIGGER venta_dia_sin_borrar BEFORE DELETE ON venta_dia
BEGIN SELECT RAISE(ABORT, 'Lo traído del TPV no se borra: se deshace'); END;
CREATE TRIGGER venta_archivo_deshecho_sin_cambios BEFORE UPDATE ON venta_archivo_deshecho
BEGIN SELECT RAISE(ABORT, 'Lo traído del TPV no se cambia'); END;
CREATE TRIGGER venta_archivo_deshecho_sin_borrar BEFORE DELETE ON venta_archivo_deshecho
BEGIN SELECT RAISE(ABORT, 'Lo traído del TPV no se borra'); END;
