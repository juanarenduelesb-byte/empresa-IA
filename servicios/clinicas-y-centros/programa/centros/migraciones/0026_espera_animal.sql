-- Migración 0026: repaso del 07/12/2026. En veterinaria cada cita es de un animal (V1), pero la lista de espera
-- daba la cita sin animal: sin sus alergias en la cita ni su autorización de cirugía. El apunte de la lista
-- dice ahora de qué animal es (en los demás sectores se queda vacío), y la base comprueba que es del cliente.

ALTER TABLE espera ADD COLUMN animal_id INTEGER REFERENCES animal(id);

CREATE TRIGGER espera_animal_del_cliente BEFORE INSERT ON espera
WHEN NEW.animal_id IS NOT NULL
     AND NOT EXISTS (SELECT 1 FROM animal WHERE id = NEW.animal_id AND cliente_id = NEW.cliente_id)
BEGIN SELECT RAISE(ABORT, 'Ese animal no es de este cliente'); END;
CREATE TRIGGER espera_animal_del_cliente_cambio BEFORE UPDATE OF animal_id, cliente_id ON espera
WHEN NEW.animal_id IS NOT NULL
     AND NOT EXISTS (SELECT 1 FROM animal WHERE id = NEW.animal_id AND cliente_id = NEW.cliente_id)
BEGIN SELECT RAISE(ABORT, 'Ese animal no es de este cliente'); END;
