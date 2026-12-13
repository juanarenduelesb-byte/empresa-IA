-- Migración 0037: Taller, tablero (T6, 13/12/2026; TA1 de TERMINADO.md, completo).
-- Se aplica a todos los centros, pero solo el taller usa esta columna y esta tabla: en los demás se quedan vacías.
--
-- - Quién lleva cada coche (`orden.responsable_id`): un mecánico o el jefe de taller. Cada cambio queda en
--   `orden_responsable` con quién lo cambió y cuándo; la base no deja cambiar el responsable sin apuntarlo antes en
--   esa historia (como el estado, migración 0032), ni cambiarlo en una orden entregada o anulada. La historia no se
--   cambia ni se borra. Que la persona sea mecánico o jefe de taller y esté activa lo comprueba `tablero_taller.py`.
-- - El tablero no guarda nada propio: se calcula de las órdenes, su historia y sus fotos.

ALTER TABLE orden ADD COLUMN responsable_id INTEGER REFERENCES persona(id);
CREATE INDEX orden_responsable_actual ON orden (responsable_id);

CREATE TABLE orden_responsable (
    id              INTEGER PRIMARY KEY,
    orden_id        INTEGER NOT NULL REFERENCES orden(id),
    persona_id      INTEGER REFERENCES persona(id),  -- NULL: se queda sin nadie
    por_id          INTEGER NOT NULL REFERENCES persona(id),
    momento         TEXT NOT NULL
);
CREATE INDEX orden_responsable_orden ON orden_responsable (orden_id, id);
CREATE TRIGGER orden_responsable_sin_cambios BEFORE UPDATE ON orden_responsable
BEGIN SELECT RAISE(ABORT, 'La historia de quién lleva el coche no se cambia'); END;
CREATE TRIGGER orden_responsable_sin_borrar BEFORE DELETE ON orden_responsable
BEGIN SELECT RAISE(ABORT, 'La historia de quién lleva el coche no se borra'); END;
CREATE TRIGGER orden_cambio_responsable BEFORE UPDATE OF responsable_id ON orden
WHEN NEW.responsable_id IS NOT OLD.responsable_id AND NOT EXISTS (
    SELECT 1 FROM orden_responsable WHERE id = (SELECT MAX(id) FROM orden_responsable WHERE orden_id = NEW.id)
    AND persona_id IS NEW.responsable_id)
BEGIN SELECT RAISE(ABORT, 'Quién lleva el coche cambia apuntándolo antes en su historia'); END;
CREATE TRIGGER orden_responsable_cerrada BEFORE UPDATE OF responsable_id ON orden
WHEN NEW.responsable_id IS NOT OLD.responsable_id AND OLD.estado IN ('entregado', 'anulada')
BEGIN SELECT RAISE(ABORT, 'La orden está cerrada: ya no cambia quién la lleva'); END;
