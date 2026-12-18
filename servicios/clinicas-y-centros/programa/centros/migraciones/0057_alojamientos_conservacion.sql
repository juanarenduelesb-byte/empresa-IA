-- Migración 0057: Alojamientos, conservación del parte (A6, 18/12/2026; AL12 de servicios/oficios/TERMINADO.md).
-- Normas releídas en el BOE el 18/12/2026 (copia literal en servicios/oficios/alojamientos/normativa.md, §1 ter):
--
-- - RD 933/2021, art. 5.3: «Los datos del registro informático deberán conservarse durante un plazo de tres años a
--   contar desde la finalización del servicio o prestación contratada.» Art. 5.4: el no profesional queda exceptuado
--   del registro y de la conservación.
-- - Reglamento (UE) 2016/679, art. 5.1.e: datos «mantenidos […] durante no más tiempo del necesario».
-- - Ley Orgánica 3/2018, art. 32: al suprimir, el responsable «estará obligado a bloquear los datos»; el bloqueo
--   impide su tratamiento, «incluyendo su visualización», salvo para jueces, Fiscalía y autoridades, y «solo por el
--   plazo de prescripción»; después, «destrucción». Si el sistema no permite bloquear, «copiado seguro» con evidencia
--   de «la fecha del bloqueo y la no manipulación» (32.4).
--
-- Por eso, pasado el plazo, el programa **propone** (nunca lo hace solo) y el dueño confirma:
-- 1. **Bloquear**: los datos de los viajeros y del pago de la reserva salen de `viajero` y `reserva_pago` y quedan en
--    `parte_bloqueo`, cifrados con la clave del centro y con su huella SHA-256 (la «no manipulación» del 32.4). El
--    programa ya no los enseña: solo se abren para una autoridad, con quién la pide y por qué (`parte_bloqueo_acceso`).
-- 2. **Destruir**, pasado el plazo de prescripción (propuesta: tres años, LO 3/2018, art. 72.1; lo confirma el abogado):
--    se borra la copia cifrada y queda solo el rastro (cuándo, quién, la huella).
-- La reserva (fechas, número, precio) se queda: es de la contabilidad y su plazo no es este.

-- Los partes y el pago siguen sin borrarse a mano; solo se quitan dentro del bloqueo, con su fila ya escrita.
DROP TRIGGER viajero_sin_borrar;
CREATE TRIGGER viajero_sin_borrar BEFORE DELETE ON viajero
WHEN NOT EXISTS (SELECT 1 FROM parte_bloqueo WHERE reserva_id = OLD.reserva_id)
BEGIN SELECT RAISE(ABORT, 'Los partes de los viajeros no se borran a mano (RD 933/2021, art. 5.3)'); END;
DROP TRIGGER reserva_pago_sin_borrar;
CREATE TRIGGER reserva_pago_sin_borrar BEFORE DELETE ON reserva_pago
WHEN NOT EXISTS (SELECT 1 FROM parte_bloqueo WHERE reserva_id = OLD.reserva_id)
BEGIN SELECT RAISE(ABORT, 'Los datos del pago no se borran a mano'); END;

CREATE TABLE parte_bloqueo (
    reserva_id          INTEGER PRIMARY KEY REFERENCES reserva(id),
    motivo              TEXT NOT NULL CHECK (length(motivo) BETWEEN 1 AND 300),
    viajeros            INTEGER NOT NULL CHECK (viajeros >= 0),
    con_pago            INTEGER NOT NULL CHECK (con_pago IN (0, 1)),
    -- La copia: JSON con las filas de `viajero` y `reserva_pago`, cifrado con la clave del centro. NULL al destruir.
    copia_cifrada       TEXT CHECK (copia_cifrada IS NULL OR copia_cifrada GLOB 'cifrado:v1:*'),
    huella              TEXT NOT NULL CHECK (length(huella) = 64 AND huella NOT GLOB '*[^0-9a-f]*'),
    bloqueado           TEXT NOT NULL,
    bloqueado_por       INTEGER NOT NULL REFERENCES persona(id),
    destruir_desde      TEXT NOT NULL CHECK (destruir_desde GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]'),
    destruido           TEXT,
    destruido_por       INTEGER REFERENCES persona(id),
    CHECK ((destruido IS NULL) = (destruido_por IS NULL)),
    CHECK ((destruido IS NULL) = (copia_cifrada IS NOT NULL))
);
CREATE TRIGGER parte_bloqueo_sin_borrar BEFORE DELETE ON parte_bloqueo
BEGIN SELECT RAISE(ABORT, 'El rastro del bloqueo no se borra (LO 3/2018, art. 32.4)'); END;
-- Lo único que cambia de un bloqueo es destruir su copia, una vez y no antes de su fecha.
CREATE TRIGGER parte_bloqueo_fijo BEFORE UPDATE ON parte_bloqueo
WHEN OLD.destruido IS NOT NULL OR NEW.destruido IS NULL OR NEW.copia_cifrada IS NOT NULL
     OR NEW.reserva_id != OLD.reserva_id OR NEW.motivo != OLD.motivo OR NEW.viajeros != OLD.viajeros
     OR NEW.con_pago != OLD.con_pago OR NEW.huella != OLD.huella OR NEW.bloqueado != OLD.bloqueado
     OR NEW.bloqueado_por != OLD.bloqueado_por OR NEW.destruir_desde != OLD.destruir_desde
     OR substr(NEW.destruido, 1, 10) < OLD.destruir_desde
BEGIN SELECT RAISE(ABORT, 'Un bloqueo no se cambia: solo se destruye su copia, una vez y desde su fecha'); END;
-- Una reserva con el parte bloqueado no vuelve a llevar viajeros ni pago.
CREATE TRIGGER viajero_parte_bloqueado BEFORE INSERT ON viajero
WHEN EXISTS (SELECT 1 FROM parte_bloqueo WHERE reserva_id = NEW.reserva_id)
BEGIN SELECT RAISE(ABORT, 'El parte de esa reserva está bloqueado (LO 3/2018, art. 32)'); END;
CREATE TRIGGER reserva_pago_parte_bloqueado BEFORE INSERT ON reserva_pago
WHEN EXISTS (SELECT 1 FROM parte_bloqueo WHERE reserva_id = NEW.reserva_id)
BEGIN SELECT RAISE(ABORT, 'El parte de esa reserva está bloqueado (LO 3/2018, art. 32)'); END;

-- Art. 32.2: los datos bloqueados solo se ponen a disposición de jueces, Fiscalía o autoridades. Cada apertura queda.
CREATE TABLE parte_bloqueo_acceso (
    id                  INTEGER PRIMARY KEY,
    reserva_id          INTEGER NOT NULL REFERENCES parte_bloqueo(reserva_id),
    autoridad           TEXT NOT NULL CHECK (length(autoridad) BETWEEN 3 AND 120),
    motivo              TEXT NOT NULL CHECK (length(motivo) BETWEEN 3 AND 300),
    momento             TEXT NOT NULL,
    persona_id          INTEGER NOT NULL REFERENCES persona(id)
);
CREATE TRIGGER parte_bloqueo_acceso_fijo BEFORE UPDATE ON parte_bloqueo_acceso
BEGIN SELECT RAISE(ABORT, 'Una apertura apuntada no se cambia'); END;
CREATE TRIGGER parte_bloqueo_acceso_sin_borrar BEFORE DELETE ON parte_bloqueo_acceso
BEGIN SELECT RAISE(ABORT, 'Una apertura apuntada no se borra'); END;
