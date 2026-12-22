-- Migración 0071: Taller, la pieza que sale del almacén baja del stock (repaso del 22/12/2026; TA14). Hasta hoy la
-- orden decía «Del almacén», pero las existencias no cambiaban: el aviso de «por debajo del mínimo» no llegaba nunca.
-- Una fila por pieza montada, con lo que se descontó (menos de lo montado si el stock decía que no había tanto). Así,
-- si el coche vuelve al taller y otra vez a «listo», no se descuenta dos veces. No cambia ni se borra.
CREATE TABLE orden_pieza_stock (
    trabajo_id  INTEGER PRIMARY KEY REFERENCES orden_trabajo(id),
    producto_id INTEGER NOT NULL REFERENCES producto(id),
    cantidad    INTEGER NOT NULL CHECK (cantidad > 0),
    descontado  INTEGER NOT NULL CHECK (descontado BETWEEN 0 AND cantidad),
    persona_id  INTEGER NOT NULL REFERENCES persona(id),
    momento     TEXT NOT NULL
);
CREATE TRIGGER orden_pieza_stock_sin_cambios BEFORE UPDATE ON orden_pieza_stock
BEGIN SELECT RAISE(ABORT, 'Lo que salió del almacén no cambia: se ajusta con un recuento'); END;
CREATE TRIGGER orden_pieza_stock_sin_borrar BEFORE DELETE ON orden_pieza_stock
BEGIN SELECT RAISE(ABORT, 'Lo que salió del almacén no se borra: se ajusta con un recuento'); END;
