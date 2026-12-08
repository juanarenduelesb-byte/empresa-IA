-- Migración 0027: Fit I (F1, 08/12/2026). Gimnasios y estudios de pilates y yoga trabajan con clases, no con
-- citas: un horario semanal (tipo de clase, sala, monitor y plazas) del que salen las clases de cada día, las
-- reservas de los socios, la lista de espera que sube sola cuando se libera una plaza y el pase de asistencia
-- (FT1). Los socios reservan desde su móvil en la wifi del centro con su código y su PIN (FT2).
-- En los demás sectores las tablas se quedan vacías.

CREATE TABLE clase_tipo (
    id              INTEGER PRIMARY KEY,
    nombre          TEXT NOT NULL UNIQUE COLLATE NOCASE,
    duracion_min    INTEGER NOT NULL CHECK (duracion_min BETWEEN 15 AND 240),
    plazas          INTEGER NOT NULL CHECK (plazas BETWEEN 1 AND 200),
    activa          INTEGER NOT NULL DEFAULT 1 CHECK (activa IN (0, 1))
);

-- Una línea del horario semanal: «Pilates suelo, los lunes a las 10:00, Sala 1, con Marta, 12 plazas».
-- `hasta` es el último día en que vale (se pone al quitarla del horario; nunca se borra).
CREATE TABLE clase_horario (
    id              INTEGER PRIMARY KEY,
    tipo_id         INTEGER NOT NULL REFERENCES clase_tipo(id),
    dia_semana      INTEGER NOT NULL CHECK (dia_semana BETWEEN 0 AND 6),
    hora            TEXT NOT NULL CHECK (hora GLOB '[0-2][0-9]:[0-5][0-9]'),
    duracion_min    INTEGER NOT NULL CHECK (duracion_min BETWEEN 15 AND 240),
    sala_id         INTEGER NOT NULL REFERENCES sala(id),
    persona_id      INTEGER NOT NULL REFERENCES persona(id),
    plazas          INTEGER NOT NULL CHECK (plazas BETWEEN 1 AND 200),
    desde           TEXT NOT NULL,
    hasta           TEXT,
    creado          TEXT NOT NULL,
    CHECK (hasta IS NULL OR hasta >= desde)
);

-- La clase de un día concreto. Copia sala, monitor y plazas del horario al crearse, para que cambiar el horario
-- no reescriba las clases que ya pasaron.
CREATE TABLE clase (
    id              INTEGER PRIMARY KEY,
    horario_id      INTEGER REFERENCES clase_horario(id),
    tipo_id         INTEGER NOT NULL REFERENCES clase_tipo(id),
    inicio          TEXT NOT NULL,
    fin             TEXT NOT NULL,
    sala_id         INTEGER NOT NULL REFERENCES sala(id),
    persona_id      INTEGER NOT NULL REFERENCES persona(id),
    plazas          INTEGER NOT NULL CHECK (plazas BETWEEN 1 AND 200),
    anulada         TEXT,
    anulada_por     INTEGER REFERENCES persona(id),
    anulada_en      TEXT,
    UNIQUE (horario_id, inicio),
    CHECK (inicio < fin)
);
CREATE INDEX clase_inicio ON clase (inicio);

-- Reserva de un socio en una clase: con plaza o en la lista de espera (por orden de llegada). No se borra: se
-- anula, y queda quién la anuló. `subio` es cuándo pasó de la lista de espera a tener plaza; `avisado`, cuándo
-- avisó el centro al socio de que tiene plaza (nada se envía solo).
CREATE TABLE reserva_clase (
    id              INTEGER PRIMARY KEY,
    clase_id        INTEGER NOT NULL REFERENCES clase(id),
    cliente_id      INTEGER NOT NULL REFERENCES cliente(id),
    estado          TEXT NOT NULL CHECK (estado IN ('reservada', 'espera', 'anulada')),
    origen          TEXT NOT NULL CHECK (origen IN ('centro', 'socio')),
    persona_id      INTEGER REFERENCES persona(id),
    creada          TEXT NOT NULL,
    subio           TEXT,
    avisado         TEXT,
    avisado_por     INTEGER REFERENCES persona(id),
    anulada_en      TEXT,
    anulada_por     TEXT CHECK (anulada_por IN ('socio', 'centro', 'clase')),
    asistencia      TEXT CHECK (asistencia IN ('vino', 'no_vino')),
    asistencia_por  INTEGER REFERENCES persona(id),
    asistencia_en   TEXT,
    CHECK (asistencia IS NULL OR estado = 'reservada')
);
CREATE UNIQUE INDEX reserva_una_por_socio ON reserva_clase (clase_id, cliente_id) WHERE estado != 'anulada';
CREATE INDEX reserva_cliente ON reserva_clase (cliente_id);

-- Nunca más reservas con plaza que plazas tiene la clase, ni en una clase anulada (aunque falle el programa).
CREATE TRIGGER reserva_sin_plaza BEFORE INSERT ON reserva_clase
WHEN NEW.estado = 'reservada'
     AND (SELECT COUNT(*) FROM reserva_clase WHERE clase_id = NEW.clase_id AND estado = 'reservada')
         >= (SELECT plazas FROM clase WHERE id = NEW.clase_id)
BEGIN SELECT RAISE(ABORT, 'La clase está llena'); END;
CREATE TRIGGER reserva_sin_plaza_cambio BEFORE UPDATE OF estado ON reserva_clase
WHEN NEW.estado = 'reservada' AND OLD.estado != 'reservada'
     AND (SELECT COUNT(*) FROM reserva_clase WHERE clase_id = NEW.clase_id AND estado = 'reservada')
         >= (SELECT plazas FROM clase WHERE id = NEW.clase_id)
BEGIN SELECT RAISE(ABORT, 'La clase está llena'); END;
CREATE TRIGGER reserva_en_clase_anulada BEFORE INSERT ON reserva_clase
WHEN (SELECT anulada FROM clase WHERE id = NEW.clase_id) IS NOT NULL
BEGIN SELECT RAISE(ABORT, 'La clase está anulada'); END;
CREATE TRIGGER clase_plazas_bajo_reservas BEFORE UPDATE OF plazas ON clase
WHEN NEW.plazas < (SELECT COUNT(*) FROM reserva_clase WHERE clase_id = NEW.id AND estado = 'reservada')
BEGIN SELECT RAISE(ABORT, 'Hay más reservas que plazas'); END;

-- Acceso del socio a la página de reservas (FT2): código de socio y PIN con hash (como el del equipo).
ALTER TABLE cliente ADD COLUMN socio_codigo TEXT;
ALTER TABLE cliente ADD COLUMN socio_pin_hash TEXT;
CREATE UNIQUE INDEX cliente_socio_codigo ON cliente (socio_codigo) WHERE socio_codigo IS NOT NULL;
