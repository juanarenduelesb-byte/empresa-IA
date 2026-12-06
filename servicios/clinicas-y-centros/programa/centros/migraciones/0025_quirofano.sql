-- Migración 0025: Veterinaria II (V2, VE3, 06/12/2026).
-- 1. Quirófano: una sala marcada como quirófano solo se reserva para los servicios marcados como de quirófano
--    (cirugías), y nunca dos veces a la vez. El programa ya lo comprueba al dar y mover citas; estos disparadores
--    lo impiden también en la base, aunque algo se saltara esa comprobación.
-- 2. Autorización de cirugía y anestesia: se firma para una cita concreta (una intervención) y un animal. El
--    consentimiento guarda la cita y el animal; en los demás sectores se quedan vacíos.

ALTER TABLE sala ADD COLUMN quirofano INTEGER NOT NULL DEFAULT 0 CHECK (quirofano IN (0, 1));
ALTER TABLE servicio ADD COLUMN quirofano INTEGER NOT NULL DEFAULT 0 CHECK (quirofano IN (0, 1));

CREATE TRIGGER cita_quirofano_libre BEFORE INSERT ON cita
WHEN NEW.sala_id IS NOT NULL AND NEW.estado IN ('pendiente', 'hecha', 'no_vino')
 AND (SELECT quirofano FROM sala WHERE id = NEW.sala_id) = 1
 AND EXISTS (SELECT 1 FROM cita c WHERE c.sala_id = NEW.sala_id AND c.estado IN ('pendiente', 'hecha', 'no_vino')
             AND c.inicio < NEW.fin AND NEW.inicio < c.fin)
BEGIN SELECT RAISE(ABORT, 'El quirófano ya está reservado a esa hora'); END;

CREATE TRIGGER cita_quirofano_libre_cambio BEFORE UPDATE OF inicio, fin, sala_id, estado ON cita
WHEN NEW.sala_id IS NOT NULL AND NEW.estado IN ('pendiente', 'hecha', 'no_vino')
 AND (SELECT quirofano FROM sala WHERE id = NEW.sala_id) = 1
 AND EXISTS (SELECT 1 FROM cita c WHERE c.sala_id = NEW.sala_id AND c.id <> NEW.id
             AND c.estado IN ('pendiente', 'hecha', 'no_vino') AND c.inicio < NEW.fin AND NEW.inicio < c.fin)
BEGIN SELECT RAISE(ABORT, 'El quirófano ya está reservado a esa hora'); END;

ALTER TABLE consentimiento ADD COLUMN cita_id INTEGER REFERENCES cita(id);
ALTER TABLE consentimiento ADD COLUMN animal_id INTEGER REFERENCES animal(id);
CREATE INDEX consentimiento_cita ON consentimiento (cita_id);

-- Clínicas veterinarias que ya existían: su quirófano y las cirugías de ejemplo (con precio de ejemplo).
INSERT OR IGNORE INTO sala (nombre, quirofano)
SELECT 'Quirófano', 1 FROM centro WHERE sector = 'veterinaria'
   AND NOT EXISTS (SELECT 1 FROM sala WHERE quirofano = 1);
INSERT OR IGNORE INTO servicio (nombre, duracion_min, precio_cent, necesita_sala, precio_ejemplo, consentimiento,
                                quirofano)
SELECT x.nombre, x.duracion, x.precio, 1, 1, 'Cirugía y anestesia', 1
  FROM (SELECT 'Esterilización' AS nombre, 90 AS duracion, 18000 AS precio
        UNION ALL SELECT 'Cirugía menor', 45, 12000
        UNION ALL SELECT 'Limpieza dental con anestesia', 60, 15000) x
 WHERE (SELECT sector FROM centro) = 'veterinaria';
