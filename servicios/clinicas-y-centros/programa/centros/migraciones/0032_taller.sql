-- Migración 0032: Taller I, base (T1, 11/12/2026). Perfil `taller` del programa de centros (D-051).
-- Se aplica a todos los centros, pero solo el taller usa estas tablas: en los demás sectores se quedan vacías.
--
-- - Servicios con sus horas de mano de obra (en décimas de hora: 5 = media hora) y precio por hora del taller.
-- - Vehículos: matrícula o bastidor (en mayúsculas y sin espacios ni guiones; el formato no se comprueba porque no
--   se ha leído la norma de matriculación), marca, modelo, fechas de próxima ITV y revisión apuntadas a mano (el
--   programa no las calcula: no se ha leído la norma de la ITV). No se borran: se dan de baja con su motivo.
-- - El dueño puede cambiar sin perder la historia del coche: cada dueño queda en `vehiculo_dueno` (no se cambia ni
--   se borra) y la ficha solo cambia de dueño si antes se ha apuntado ahí.
-- - Órdenes de reparación con su estado. Cada cambio de estado queda en `orden_estado` (quién, cuándo, de qué a
--   qué); la orden solo cambia de estado si antes se ha apuntado ahí. Las órdenes no se borran: se anulan.
-- - Trabajos de cada orden (propuesto, aceptado o rechazado), con sus horas y su precio de mano de obra.
-- El contenido legal del presupuesto y del resguardo (RD 1457/1986) llega con T4, en su propia migración.

ALTER TABLE servicio ADD COLUMN mano_obra_decimas INTEGER
    CHECK (mano_obra_decimas IS NULL OR mano_obra_decimas BETWEEN 1 AND 400);
ALTER TABLE centro ADD COLUMN precio_hora_cent INTEGER
    CHECK (precio_hora_cent IS NULL OR precio_hora_cent BETWEEN 1 AND 100000);

CREATE TABLE vehiculo (
    id                  INTEGER PRIMARY KEY,
    cliente_id          INTEGER NOT NULL REFERENCES cliente(id),
    matricula           TEXT UNIQUE CHECK (matricula IS NULL OR (length(matricula) BETWEEN 1 AND 12
                                                                 AND matricula NOT GLOB '*[^A-Z0-9]*')),
    bastidor            TEXT UNIQUE CHECK (bastidor IS NULL OR (length(bastidor) BETWEEN 1 AND 20
                                                               AND bastidor NOT GLOB '*[^A-Z0-9]*')),
    marca               TEXT NOT NULL CHECK (length(marca) BETWEEN 1 AND 40),
    modelo              TEXT NOT NULL CHECK (length(modelo) BETWEEN 1 AND 60),
    version             TEXT CHECK (version IS NULL OR length(version) BETWEEN 1 AND 60),
    combustible         TEXT CHECK (combustible IS NULL OR combustible IN ('gasolina', 'diesel', 'hibrido',
                                                                           'electrico', 'glp', 'otro')),
    anio                INTEGER CHECK (anio IS NULL OR anio BETWEEN 1900 AND 2100),
    color               TEXT CHECK (color IS NULL OR length(color) BETWEEN 1 AND 40),
    proxima_itv         TEXT CHECK (proxima_itv IS NULL
                                    OR proxima_itv GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]'),
    proxima_revision    TEXT CHECK (proxima_revision IS NULL
                                    OR proxima_revision GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]'),
    notas               TEXT CHECK (notas IS NULL OR length(notas) BETWEEN 1 AND 1000),
    baja                TEXT CHECK (baja IS NULL OR baja IN ('vendido', 'desguace', 'no_viene')),
    baja_fecha          TEXT,
    creado              TEXT NOT NULL,
    CHECK (matricula IS NOT NULL OR bastidor IS NOT NULL),
    CHECK ((baja IS NULL) = (baja_fecha IS NULL))
);
CREATE INDEX vehiculo_cliente ON vehiculo (cliente_id);
CREATE TRIGGER vehiculo_sin_borrar BEFORE DELETE ON vehiculo
BEGIN SELECT RAISE(ABORT, 'Los vehículos no se borran: se dan de baja'); END;

-- Dueños de cada vehículo, del primero al actual. El primero se apunta al dar de alta el coche.
CREATE TABLE vehiculo_dueno (
    id              INTEGER PRIMARY KEY,
    vehiculo_id     INTEGER NOT NULL REFERENCES vehiculo(id),
    cliente_id      INTEGER NOT NULL REFERENCES cliente(id),
    desde           TEXT NOT NULL CHECK (desde GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]'),
    persona_id      INTEGER REFERENCES persona(id),
    momento         TEXT NOT NULL
);
CREATE INDEX vehiculo_dueno_vehiculo ON vehiculo_dueno (vehiculo_id, id);
CREATE TRIGGER vehiculo_dueno_sin_cambios BEFORE UPDATE ON vehiculo_dueno
BEGIN SELECT RAISE(ABORT, 'La historia de dueños no se cambia'); END;
CREATE TRIGGER vehiculo_dueno_sin_borrar BEFORE DELETE ON vehiculo_dueno
BEGIN SELECT RAISE(ABORT, 'La historia de dueños no se borra'); END;
CREATE TRIGGER vehiculo_cambio_dueno BEFORE UPDATE OF cliente_id ON vehiculo
WHEN NEW.cliente_id != OLD.cliente_id AND NEW.cliente_id IS NOT (
    SELECT cliente_id FROM vehiculo_dueno WHERE vehiculo_id = NEW.id ORDER BY id DESC LIMIT 1)
BEGIN SELECT RAISE(ABORT, 'Un vehículo cambia de dueño apuntándolo antes en su historia de dueños'); END;

-- Órdenes de reparación. Estados (T5 hace las pantallas y los pasos permitidos):
--   recepcion → esperando_aceptacion → en_taller ⇄ esperando_piezas → listo → entregado; anulada desde cualquiera
--   que no esté entregada.
CREATE TABLE orden (
    id                  INTEGER PRIMARY KEY,
    numero              TEXT NOT NULL UNIQUE CHECK (numero GLOB 'OR-[0-9][0-9][0-9][0-9]-[0-9]*'),
    vehiculo_id         INTEGER NOT NULL REFERENCES vehiculo(id),
    cliente_id          INTEGER NOT NULL REFERENCES cliente(id),
    cita_id             INTEGER REFERENCES cita(id),
    estado              TEXT NOT NULL DEFAULT 'recepcion'
                        CHECK (estado IN ('recepcion', 'esperando_aceptacion', 'en_taller', 'esperando_piezas',
                                          'listo', 'entregado', 'anulada')),
    km_entrada          INTEGER CHECK (km_entrada IS NULL OR km_entrada BETWEEN 0 AND 3000000),
    combustible_cuartos INTEGER CHECK (combustible_cuartos IS NULL OR combustible_cuartos BETWEEN 0 AND 4),
    motivo              TEXT CHECK (motivo IS NULL OR length(motivo) BETWEEN 1 AND 1000),
    entrada             TEXT NOT NULL,
    entrega_prevista    TEXT CHECK (entrega_prevista IS NULL
                                    OR entrega_prevista GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]*'),
    persona_id          INTEGER NOT NULL REFERENCES persona(id),
    creado              TEXT NOT NULL
);
CREATE INDEX orden_vehiculo ON orden (vehiculo_id, entrada);
CREATE INDEX orden_estado_actual ON orden (estado);
CREATE TRIGGER orden_sin_borrar BEFORE DELETE ON orden
BEGIN SELECT RAISE(ABORT, 'Las órdenes no se borran: se anulan'); END;
CREATE TRIGGER orden_mismo_vehiculo BEFORE UPDATE OF vehiculo_id, cliente_id, numero ON orden
WHEN NEW.vehiculo_id != OLD.vehiculo_id OR NEW.cliente_id != OLD.cliente_id OR NEW.numero != OLD.numero
BEGIN SELECT RAISE(ABORT, 'Una orden no cambia de número, de vehículo ni de cliente: anúlala y abre otra'); END;

-- Historia de estados de cada orden: no se cambia ni se borra.
CREATE TABLE orden_estado (
    id              INTEGER PRIMARY KEY,
    orden_id        INTEGER NOT NULL REFERENCES orden(id),
    desde           TEXT NOT NULL,
    hasta           TEXT NOT NULL CHECK (hasta IN ('esperando_aceptacion', 'en_taller', 'esperando_piezas',
                                                   'listo', 'entregado', 'anulada')),
    persona_id      INTEGER NOT NULL REFERENCES persona(id),
    momento         TEXT NOT NULL,
    nota            TEXT CHECK (nota IS NULL OR length(nota) BETWEEN 1 AND 300),
    CHECK (desde != hasta)
);
CREATE INDEX orden_estado_orden ON orden_estado (orden_id, id);
CREATE TRIGGER orden_estado_sin_cambios BEFORE UPDATE ON orden_estado
BEGIN SELECT RAISE(ABORT, 'La historia de estados no se cambia'); END;
CREATE TRIGGER orden_estado_sin_borrar BEFORE DELETE ON orden_estado
BEGIN SELECT RAISE(ABORT, 'La historia de estados no se borra'); END;
CREATE TRIGGER orden_cambio_estado BEFORE UPDATE OF estado ON orden
WHEN NEW.estado != OLD.estado AND NOT EXISTS (
    SELECT 1 FROM orden_estado WHERE id = (SELECT MAX(id) FROM orden_estado WHERE orden_id = NEW.id)
    AND desde = OLD.estado AND hasta = NEW.estado)
BEGIN SELECT RAISE(ABORT, 'Una orden cambia de estado apuntándolo antes en su historia'); END;
CREATE TRIGGER orden_entregada_cerrada BEFORE UPDATE OF estado ON orden
WHEN OLD.estado IN ('entregado', 'anulada') AND NEW.estado != OLD.estado
BEGIN SELECT RAISE(ABORT, 'Una orden entregada o anulada ya no cambia de estado'); END;

-- Trabajos de cada orden. La descripción, las horas y el precio no cambian una vez apuntados: si cambian, se
-- rechaza el trabajo y se apunta otro (la aceptación por partes, TA8, llega con T5).
CREATE TABLE orden_trabajo (
    id                  INTEGER PRIMARY KEY,
    orden_id            INTEGER NOT NULL REFERENCES orden(id),
    servicio_id         INTEGER REFERENCES servicio(id),
    descripcion         TEXT NOT NULL CHECK (length(descripcion) BETWEEN 1 AND 300),
    mano_obra_decimas   INTEGER CHECK (mano_obra_decimas IS NULL OR mano_obra_decimas BETWEEN 1 AND 400),
    precio_cent         INTEGER NOT NULL CHECK (precio_cent >= 0),
    mecanico_id         INTEGER REFERENCES persona(id),
    estado              TEXT NOT NULL DEFAULT 'propuesto' CHECK (estado IN ('propuesto', 'aceptado', 'rechazado')),
    creado              TEXT NOT NULL
);
CREATE INDEX orden_trabajo_orden ON orden_trabajo (orden_id);
CREATE TRIGGER orden_trabajo_sin_borrar BEFORE DELETE ON orden_trabajo
BEGIN SELECT RAISE(ABORT, 'Los trabajos de una orden no se borran: se rechazan'); END;
CREATE TRIGGER orden_trabajo_sin_cambios BEFORE UPDATE OF orden_id, servicio_id, descripcion, mano_obra_decimas,
    precio_cent ON orden_trabajo
WHEN NEW.orden_id IS NOT OLD.orden_id OR NEW.servicio_id IS NOT OLD.servicio_id
     OR NEW.descripcion IS NOT OLD.descripcion OR NEW.mano_obra_decimas IS NOT OLD.mano_obra_decimas
     OR NEW.precio_cent IS NOT OLD.precio_cent
BEGIN SELECT RAISE(ABORT, 'Un trabajo apuntado no cambia: recházalo y apunta otro'); END;
