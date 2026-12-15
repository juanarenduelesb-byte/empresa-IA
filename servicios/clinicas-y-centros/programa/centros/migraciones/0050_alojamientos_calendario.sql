-- Migración 0050: Alojamientos, calendarios de Airbnb, Booking.com y Vrbo (A3, 15/12/2026; AL3 y AL14 de
-- servicios/oficios/TERMINADO.md). Perfil `alojamientos` del programa de centros (D-051). Se aplica a todos los
-- centros, pero solo el alojamiento usa estas tablas.
--
-- Lo que entra de una plataforma son **fechas bloqueadas**, no reservas con sus viajeros (sus ayudas no dicen que el
-- .ics traiga el huésped; leído el 14/12/2026 en servicios/oficios/alojamientos/normativa.md, apartado 4). Por eso
-- un bloqueo no es una reserva: no entra en los disparadores de solape de la 0046. El solape con una reserva o con
-- otro calendario se **avisa**, y el dueño completa el bloqueo (crea la reserva), lo enlaza con una que ya tiene o lo
-- marca como «no es un problema» con su motivo.
--
-- - `calendario_externo`: un calendario de una plataforma para una unidad. El enlace de exportación se guarda, pero
--   leerlo está apagado mientras D-044 (conexiones) no exista: se importa desde el archivo.
-- - `bloqueo_externo`: cada VEVENT importado, por su UID (RFC 5545, §3.8.4.7: «MUST be a globally unique
--   identifier»), así reimportar el mismo archivo no duplica nada. Salida no inclusiva (DTEND, §3.6.1). No se borra:
--   si desaparece del archivo o llega como STATUS:CANCELLED (§3.8.1.11), queda «retirado».
-- - `importacion_calendario`: cada importación, con la huella del archivo y lo que cambió (JSON). No cambia ni se
--   borra.
-- - `calendario_propio`: la marca de este programa en los UID que exporta, para reconocer el eco (nuestro propio
--   calendario devuelto por la plataforma).

CREATE TABLE calendario_propio (
    id      INTEGER PRIMARY KEY CHECK (id = 1),
    marca   TEXT NOT NULL CHECK (length(marca) = 16 AND marca NOT GLOB '*[^0-9a-f]*')
);
CREATE TRIGGER calendario_propio_fijo BEFORE UPDATE ON calendario_propio
BEGIN SELECT RAISE(ABORT, 'La marca del calendario propio no cambia'); END;

CREATE TABLE calendario_externo (
    id          INTEGER PRIMARY KEY,
    unidad_id   INTEGER NOT NULL REFERENCES unidad(id),
    origen      TEXT NOT NULL CHECK (origen IN ('airbnb', 'booking', 'vrbo', 'otra')),
    nombre      TEXT NOT NULL CHECK (length(nombre) BETWEEN 1 AND 60),
    enlace      TEXT CHECK (enlace IS NULL OR (length(enlace) BETWEEN 9 AND 500 AND enlace GLOB 'https://*')),
    persona_id  INTEGER NOT NULL REFERENCES persona(id),
    creado      TEXT NOT NULL,
    UNIQUE (unidad_id, origen, nombre)
);
CREATE TRIGGER calendario_externo_sin_borrar BEFORE DELETE ON calendario_externo
BEGIN SELECT RAISE(ABORT, 'Los calendarios no se borran'); END;
CREATE TRIGGER calendario_externo_misma_unidad BEFORE UPDATE OF unidad_id, origen ON calendario_externo
WHEN NEW.unidad_id != OLD.unidad_id OR NEW.origen != OLD.origen
BEGIN SELECT RAISE(ABORT, 'Un calendario no cambia de unidad ni de plataforma: crea otro'); END;

CREATE TABLE bloqueo_externo (
    id              INTEGER PRIMARY KEY,
    calendario_id   INTEGER NOT NULL REFERENCES calendario_externo(id),
    uid             TEXT NOT NULL CHECK (length(uid) BETWEEN 1 AND 255),
    llegada         TEXT NOT NULL CHECK (llegada GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]'),
    salida          TEXT NOT NULL CHECK (salida GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]'),
    resumen         TEXT CHECK (resumen IS NULL OR length(resumen) BETWEEN 1 AND 200),
    estado          TEXT NOT NULL DEFAULT 'activo' CHECK (estado IN ('activo', 'retirado')),
    -- Lo que decide el dueño: es esta reserva (reserva_id) o no es un problema (ignorado_motivo). Una de las dos.
    reserva_id      INTEGER REFERENCES reserva(id),
    ignorado_motivo TEXT CHECK (ignorado_motivo IS NULL OR length(ignorado_motivo) BETWEEN 1 AND 300),
    decidido_por    INTEGER REFERENCES persona(id),
    decidido        TEXT,
    visto_primero   TEXT NOT NULL,
    visto_ultimo    TEXT NOT NULL,
    UNIQUE (calendario_id, uid),
    CHECK (salida > llegada),
    CHECK (reserva_id IS NULL OR ignorado_motivo IS NULL),
    CHECK ((reserva_id IS NULL AND ignorado_motivo IS NULL) = (decidido_por IS NULL)),
    CHECK ((decidido_por IS NULL) = (decidido IS NULL))
);
CREATE INDEX bloqueo_externo_fechas ON bloqueo_externo (calendario_id, llegada);
-- Una reserva corresponde como mucho a un bloqueo.
CREATE UNIQUE INDEX bloqueo_externo_una_reserva ON bloqueo_externo (reserva_id) WHERE reserva_id IS NOT NULL;
CREATE TRIGGER bloqueo_externo_sin_borrar BEFORE DELETE ON bloqueo_externo
BEGIN SELECT RAISE(ABORT, 'Los bloqueos no se borran: se retiran'); END;
CREATE TRIGGER bloqueo_externo_mismo_uid BEFORE UPDATE OF uid, calendario_id ON bloqueo_externo
WHEN NEW.uid != OLD.uid OR NEW.calendario_id != OLD.calendario_id
BEGIN SELECT RAISE(ABORT, 'Un bloqueo no cambia de UID ni de calendario'); END;

CREATE TABLE importacion_calendario (
    id              INTEGER PRIMARY KEY,
    calendario_id   INTEGER NOT NULL REFERENCES calendario_externo(id),
    archivo         TEXT CHECK (archivo IS NULL OR length(archivo) BETWEEN 1 AND 200),
    huella          TEXT NOT NULL CHECK (length(huella) = 64 AND huella NOT GLOB '*[^0-9a-f]*'),
    eventos         INTEGER NOT NULL CHECK (eventos >= 0),
    nuevos          INTEGER NOT NULL CHECK (nuevos >= 0),
    cambiados       INTEGER NOT NULL CHECK (cambiados >= 0),
    retirados       INTEGER NOT NULL CHECK (retirados >= 0),
    descartados     INTEGER NOT NULL CHECK (descartados >= 0),
    detalle         TEXT NOT NULL,
    persona_id      INTEGER NOT NULL REFERENCES persona(id),
    momento         TEXT NOT NULL
);
CREATE TRIGGER importacion_calendario_sin_cambios BEFORE UPDATE ON importacion_calendario
BEGIN SELECT RAISE(ABORT, 'Una importación no se cambia'); END;
CREATE TRIGGER importacion_calendario_sin_borrar BEFORE DELETE ON importacion_calendario
BEGIN SELECT RAISE(ABORT, 'Una importación no se borra'); END;
