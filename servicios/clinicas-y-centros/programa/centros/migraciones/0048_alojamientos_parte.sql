-- Migración 0048: Alojamientos II, parte de viajeros (A2, 14/12/2026; AL1, AL2, AL9, AL10 y AL13 de
-- servicios/oficios/TERMINADO.md). RD 933/2021, releído en el BOE el 14/12/2026
-- (https://www.boe.es/buscar/act.php?id=BOE-A-2021-17461, sin modificaciones).
--
-- - `viajero`: un parte por persona de la reserva con los datos del anexo I A.3 (profesional) o B.3 (no
--   profesional). El número de documento (A.3.e, B.3.e) y el número de soporte (A.3.f, solo profesional) van
--   **cifrados** con la clave del centro (D-042), porque la base aún no lo está. Los menores de 14 llevan al adulto
--   que los acompaña (art. 4.2); si alguno es menor de edad, el parentesco (A.3.o, B.3.n). «Documento visto» es el
--   art. 4.3. Lo que el viajero no tiene (segundo apellido, sexo, teléfonos o correo) lo marca recepción como «no
--   consta»: el RD no dice qué hacer entonces y no se inventa. No se borran a mano: la
--   conservación de tres años (art. 5.3) llega con AL12.
-- - `reserva_pago`: los datos del pago (A.4.d, B.4.c) **sin el número de la tarjeta** (pregunta 20.a de docs/21): la
--   identificación del medio y la caducidad van cifradas en un solo campo.
-- - `reserva_llegada`: cuándo llegaron de verdad (art. 6.3 b, «al inicio de los servicios contratados»).
-- - `parte_comunicado`: cuándo se comunicó cada momento del art. 6.3 (al reservar, cambiar o anular, y al llegar),
--   apuntado a mano con el justificante que dé la plataforma. Nada se envía desde el programa.

CREATE TABLE viajero (
    id                  INTEGER PRIMARY KEY,
    reserva_id          INTEGER NOT NULL REFERENCES reserva(id),
    orden               INTEGER NOT NULL CHECK (orden BETWEEN 1 AND 50),
    nombre              TEXT CHECK (nombre IS NULL OR length(nombre) BETWEEN 1 AND 60),
    apellido1           TEXT CHECK (apellido1 IS NULL OR length(apellido1) BETWEEN 1 AND 60),
    apellido2           TEXT CHECK (apellido2 IS NULL OR length(apellido2) BETWEEN 1 AND 60),
    sexo                TEXT CHECK (sexo IS NULL OR sexo IN ('mujer', 'hombre')),
    documento_cifrado   TEXT CHECK (documento_cifrado IS NULL OR documento_cifrado GLOB 'cifrado:v1:*'),
    soporte_cifrado     TEXT CHECK (soporte_cifrado IS NULL OR soporte_cifrado GLOB 'cifrado:v1:*'),
    tipo_documento      TEXT CHECK (tipo_documento IS NULL OR tipo_documento IN ('dni', 'pasaporte', 'tie')),
    nacionalidad        TEXT CHECK (nacionalidad IS NULL OR length(nacionalidad) BETWEEN 1 AND 60),
    fecha_nacimiento    TEXT CHECK (fecha_nacimiento IS NULL
                                    OR fecha_nacimiento GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]'),
    residencia_direccion TEXT CHECK (residencia_direccion IS NULL OR length(residencia_direccion) BETWEEN 1 AND 200),
    residencia_localidad TEXT CHECK (residencia_localidad IS NULL OR length(residencia_localidad) BETWEEN 1 AND 80),
    residencia_pais     TEXT CHECK (residencia_pais IS NULL OR length(residencia_pais) BETWEEN 1 AND 60),
    telefono_fijo       TEXT CHECK (telefono_fijo IS NULL OR length(telefono_fijo) BETWEEN 1 AND 30),
    telefono_movil      TEXT CHECK (telefono_movil IS NULL OR length(telefono_movil) BETWEEN 1 AND 30),
    correo              TEXT CHECK (correo IS NULL OR length(correo) BETWEEN 3 AND 120),
    acompanante_id      INTEGER REFERENCES viajero(id),
    parentesco          TEXT CHECK (parentesco IS NULL OR length(parentesco) BETWEEN 1 AND 40),
    -- Campos que el viajero no tiene (segundo apellido, sexo, teléfonos, correo), marcados por recepción: lista JSON.
    no_consta           TEXT NOT NULL DEFAULT '[]' CHECK (json_valid(no_consta) AND json_type(no_consta) = 'array'),
    documento_visto     TEXT,   -- momento en que recepción vio el documento (art. 4.3); NULL si no
    documento_visto_por INTEGER REFERENCES persona(id),
    persona_id          INTEGER NOT NULL REFERENCES persona(id),
    actualizado         TEXT NOT NULL,
    UNIQUE (reserva_id, orden),
    CHECK ((documento_visto IS NULL) = (documento_visto_por IS NULL)),
    CHECK (acompanante_id IS NULL OR acompanante_id != id)
);
CREATE INDEX viajero_reserva ON viajero (reserva_id);
CREATE TRIGGER viajero_sin_borrar BEFORE DELETE ON viajero
BEGIN SELECT RAISE(ABORT, 'Los partes de los viajeros no se borran a mano (RD 933/2021, art. 5.3)'); END;
CREATE TRIGGER viajero_reserva_anulada BEFORE INSERT ON viajero
WHEN (SELECT estado FROM reserva WHERE id = NEW.reserva_id) = 'anulada'
BEGIN SELECT RAISE(ABORT, 'Una reserva anulada no lleva viajeros nuevos'); END;
CREATE TRIGGER viajero_mismo_parte BEFORE UPDATE OF reserva_id, orden ON viajero
WHEN NEW.reserva_id != OLD.reserva_id OR NEW.orden != OLD.orden
BEGIN SELECT RAISE(ABORT, 'Un viajero no cambia de reserva'); END;
-- El adulto que acompaña es de la misma reserva.
CREATE TRIGGER viajero_acompanante_misma_reserva BEFORE INSERT ON viajero
WHEN NEW.acompanante_id IS NOT NULL
     AND (SELECT reserva_id FROM viajero WHERE id = NEW.acompanante_id) IS NOT NEW.reserva_id
BEGIN SELECT RAISE(ABORT, 'El adulto que acompaña tiene que ser de la misma reserva'); END;
CREATE TRIGGER viajero_acompanante_misma_reserva_cambio BEFORE UPDATE OF acompanante_id ON viajero
WHEN NEW.acompanante_id IS NOT NULL
     AND (SELECT reserva_id FROM viajero WHERE id = NEW.acompanante_id) IS NOT NEW.reserva_id
BEGIN SELECT RAISE(ABORT, 'El adulto que acompaña tiene que ser de la misma reserva'); END;

CREATE TABLE reserva_pago (
    reserva_id          INTEGER PRIMARY KEY REFERENCES reserva(id),
    tipo                TEXT NOT NULL CHECK (tipo IN ('efectivo', 'tarjeta', 'plataforma', 'transferencia', 'otro')),
    medio_cifrado       TEXT CHECK (medio_cifrado IS NULL OR medio_cifrado GLOB 'cifrado:v1:*'),
    titular             TEXT CHECK (titular IS NULL OR length(titular) BETWEEN 1 AND 120),
    fecha               TEXT CHECK (fecha IS NULL OR fecha GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]'),
    persona_id          INTEGER NOT NULL REFERENCES persona(id),
    actualizado         TEXT NOT NULL
);
CREATE TRIGGER reserva_pago_sin_borrar BEFORE DELETE ON reserva_pago
BEGIN SELECT RAISE(ABORT, 'Los datos del pago no se borran a mano'); END;

CREATE TABLE reserva_llegada (
    reserva_id          INTEGER PRIMARY KEY REFERENCES reserva(id),
    momento             TEXT NOT NULL,
    persona_id          INTEGER NOT NULL REFERENCES persona(id)
);
CREATE TRIGGER reserva_llegada_fija BEFORE UPDATE ON reserva_llegada
BEGIN SELECT RAISE(ABORT, 'La llegada apuntada no se cambia'); END;
CREATE TRIGGER reserva_llegada_sin_borrar BEFORE DELETE ON reserva_llegada
BEGIN SELECT RAISE(ABORT, 'La llegada apuntada no se borra'); END;
CREATE TRIGGER reserva_llegada_confirmada BEFORE INSERT ON reserva_llegada
WHEN (SELECT estado FROM reserva WHERE id = NEW.reserva_id) IS NOT 'confirmada'
BEGIN SELECT RAISE(ABORT, 'Solo llega una reserva confirmada'); END;

-- Cada momento del art. 6.3 se identifica por la reserva y la versión de su historia (alta, cambio o anulación, de
-- `reserva_cambio`), o por la llegada (version = 0).
CREATE TABLE parte_comunicado (
    id                  INTEGER PRIMARY KEY,
    reserva_id          INTEGER NOT NULL REFERENCES reserva(id),
    version             INTEGER NOT NULL CHECK (version >= 0),
    momento             TEXT NOT NULL,
    justificante        TEXT CHECK (justificante IS NULL OR length(justificante) BETWEEN 1 AND 120),
    persona_id          INTEGER NOT NULL REFERENCES persona(id),
    UNIQUE (reserva_id, version)
);
CREATE TRIGGER parte_comunicado_fijo BEFORE UPDATE ON parte_comunicado
BEGIN SELECT RAISE(ABORT, 'Una comunicación apuntada no se cambia'); END;
CREATE TRIGGER parte_comunicado_sin_borrar BEFORE DELETE ON parte_comunicado
BEGIN SELECT RAISE(ABORT, 'Una comunicación apuntada no se borra'); END;
