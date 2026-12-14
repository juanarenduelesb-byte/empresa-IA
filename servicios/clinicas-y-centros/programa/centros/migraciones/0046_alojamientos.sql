-- Migración 0046: Alojamientos I, base (A1, 14/12/2026; AL7 y AL8 de servicios/oficios/TERMINADO.md). Perfil
-- `alojamientos` del programa de centros (D-051). Se aplica a todos los centros, pero solo el alojamiento usa estas
-- tablas: en los demás sectores se quedan vacías.
--
-- - `alojamiento`: una sola fila con lo que el RD 933/2021, anexo I, pide del que alquila (leído en el BOE el
--   14/12/2026): si es profesional, los incisos A.1 (empresa arrendadora) y A.2 (establecimiento); si no lo es, el
--   inciso B.1 (titular del inmueble). El número de documento del titular (B.1.e) va cifrado con la clave del centro
--   (D-042), porque la base aún no lo está.
-- - `unidad`: apartamento, habitación o casa, con los datos del inmueble (A.4.c y B.2: dirección, número de
--   habitaciones y conexión a Internet). No se borran: se dan de baja.
-- - `reserva`: unidad, titular (un cliente), llegada y salida con su hora (A.4.b), número de viajeros, precio,
--   origen y número de referencia (A.4.a). **Sin solapes en la misma unidad**, con la salida no inclusiva (como
--   DTEND en RFC 5545, §3.6.1): la salida del día 6 deja libre la noche del 6. No se borran: se anulan, y cada cambio
--   queda en `reserva_cambio` (no se cambia ni se borra).
-- Los viajeros (AL9), los plazos de comunicación (AL10) y el pago (AL13) llegan con A2 y la noche 15.

CREATE TABLE alojamiento (
    id                      INTEGER PRIMARY KEY CHECK (id = 1),
    profesional             INTEGER NOT NULL CHECK (profesional IN (0, 1)),
    -- A.1 (profesional): empresa arrendadora. Teléfono y correo valen también para B.1.i y B.1.j.
    titular                 TEXT CHECK (titular IS NULL OR length(titular) BETWEEN 1 AND 120),
    nif                     TEXT CHECK (nif IS NULL OR (length(nif) BETWEEN 1 AND 15 AND nif NOT GLOB '*[^A-Z0-9]*')),
    municipio               TEXT CHECK (municipio IS NULL OR length(municipio) BETWEEN 1 AND 80),
    provincia               TEXT CHECK (provincia IS NULL OR length(provincia) BETWEEN 1 AND 60),
    telefono                TEXT CHECK (telefono IS NULL OR length(telefono) BETWEEN 1 AND 30),
    correo                  TEXT CHECK (correo IS NULL OR length(correo) BETWEEN 3 AND 120),
    web                     TEXT CHECK (web IS NULL OR length(web) BETWEEN 1 AND 200),
    url_anuncio             TEXT CHECK (url_anuncio IS NULL OR length(url_anuncio) BETWEEN 1 AND 300),
    -- A.2 (profesional): establecimiento.
    tipo_establecimiento    TEXT CHECK (tipo_establecimiento IS NULL OR length(tipo_establecimiento) BETWEEN 1 AND 60),
    denominacion            TEXT CHECK (denominacion IS NULL OR length(denominacion) BETWEEN 1 AND 120),
    direccion               TEXT CHECK (direccion IS NULL OR length(direccion) BETWEEN 1 AND 200),
    codigo_postal           TEXT CHECK (codigo_postal IS NULL OR (length(codigo_postal) BETWEEN 1 AND 10
                                                                  AND codigo_postal NOT GLOB '*[^A-Z0-9 -]*')),
    localidad               TEXT CHECK (localidad IS NULL OR length(localidad) BETWEEN 1 AND 80),
    provincia_establecimiento TEXT CHECK (provincia_establecimiento IS NULL
                                          OR length(provincia_establecimiento) BETWEEN 1 AND 60),
    -- B.1 (no profesional): titular del inmueble.
    nombre                  TEXT CHECK (nombre IS NULL OR length(nombre) BETWEEN 1 AND 60),
    apellido1               TEXT CHECK (apellido1 IS NULL OR length(apellido1) BETWEEN 1 AND 60),
    apellido2               TEXT CHECK (apellido2 IS NULL OR length(apellido2) BETWEEN 1 AND 60),
    sexo                    TEXT CHECK (sexo IS NULL OR sexo IN ('mujer', 'hombre')),
    documento_cifrado       TEXT CHECK (documento_cifrado IS NULL OR documento_cifrado GLOB 'cifrado:v1:*'),
    tipo_documento          TEXT CHECK (tipo_documento IS NULL OR tipo_documento IN ('dni', 'pasaporte', 'tie')),
    nacionalidad            TEXT CHECK (nacionalidad IS NULL OR length(nacionalidad) BETWEEN 1 AND 60),
    fecha_nacimiento        TEXT CHECK (fecha_nacimiento IS NULL
                                        OR fecha_nacimiento GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]'),
    persona_id              INTEGER REFERENCES persona(id),
    actualizado             TEXT NOT NULL
);
CREATE TRIGGER alojamiento_sin_borrar BEFORE DELETE ON alojamiento
BEGIN SELECT RAISE(ABORT, 'Los datos del alojamiento no se borran: se cambian'); END;

CREATE TABLE unidad (
    id              INTEGER PRIMARY KEY,
    nombre          TEXT NOT NULL UNIQUE COLLATE NOCASE CHECK (length(nombre) BETWEEN 1 AND 60),
    tipo            TEXT NOT NULL CHECK (tipo IN ('apartamento', 'habitacion', 'casa')),
    direccion       TEXT CHECK (direccion IS NULL OR length(direccion) BETWEEN 1 AND 200),
    codigo_postal   TEXT CHECK (codigo_postal IS NULL OR (length(codigo_postal) BETWEEN 1 AND 10
                                                          AND codigo_postal NOT GLOB '*[^A-Z0-9 -]*')),
    localidad       TEXT CHECK (localidad IS NULL OR length(localidad) BETWEEN 1 AND 80),
    provincia       TEXT CHECK (provincia IS NULL OR length(provincia) BETWEEN 1 AND 60),
    pais            TEXT NOT NULL DEFAULT 'España' CHECK (length(pais) BETWEEN 1 AND 60),
    habitaciones    INTEGER CHECK (habitaciones IS NULL OR habitaciones BETWEEN 1 AND 50),
    internet        INTEGER CHECK (internet IS NULL OR internet IN (0, 1)),
    plazas          INTEGER NOT NULL CHECK (plazas BETWEEN 1 AND 50),
    hora_llegada    TEXT NOT NULL DEFAULT '16:00' CHECK (hora_llegada GLOB '[0-2][0-9]:[0-5][0-9]'),
    hora_salida     TEXT NOT NULL DEFAULT '11:00' CHECK (hora_salida GLOB '[0-2][0-9]:[0-5][0-9]'),
    notas           TEXT CHECK (notas IS NULL OR length(notas) BETWEEN 1 AND 1000),
    baja_fecha      TEXT CHECK (baja_fecha IS NULL OR baja_fecha GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]'),
    baja_motivo     TEXT CHECK (baja_motivo IS NULL OR length(baja_motivo) BETWEEN 1 AND 300),
    creado          TEXT NOT NULL,
    CHECK ((baja_fecha IS NULL) = (baja_motivo IS NULL))
);
CREATE TRIGGER unidad_sin_borrar BEFORE DELETE ON unidad
BEGIN SELECT RAISE(ABORT, 'Las unidades no se borran: se dan de baja'); END;

-- Reservas. `numero` es el número de referencia del contrato (anexo I A.4.a y B.4.a); `referencia_origen`, el de la
-- plataforma si la reserva viene de una. `version` sube de uno en uno con cada cambio, y cada versión está antes en
-- `reserva_cambio`: así ningún cambio se queda sin rastro.
CREATE TABLE reserva (
    id                  INTEGER PRIMARY KEY,
    numero              TEXT NOT NULL UNIQUE CHECK (numero GLOB 'RS-[0-9][0-9][0-9][0-9]-[0-9]*'),
    unidad_id           INTEGER NOT NULL REFERENCES unidad(id),
    cliente_id          INTEGER NOT NULL REFERENCES cliente(id),
    llegada             TEXT NOT NULL CHECK (llegada GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]'),
    hora_llegada        TEXT NOT NULL CHECK (hora_llegada GLOB '[0-2][0-9]:[0-5][0-9]'),
    salida              TEXT NOT NULL CHECK (salida GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]'),
    hora_salida         TEXT NOT NULL CHECK (hora_salida GLOB '[0-2][0-9]:[0-5][0-9]'),
    viajeros            INTEGER NOT NULL CHECK (viajeros BETWEEN 1 AND 50),
    precio_cent         INTEGER NOT NULL CHECK (precio_cent BETWEEN 0 AND 100000000),
    origen              TEXT NOT NULL CHECK (origen IN ('directa', 'airbnb', 'booking', 'vrbo', 'otra')),
    referencia_origen   TEXT CHECK (referencia_origen IS NULL OR length(referencia_origen) BETWEEN 1 AND 40),
    fecha_contrato      TEXT NOT NULL CHECK (fecha_contrato GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]'),
    notas               TEXT CHECK (notas IS NULL OR length(notas) BETWEEN 1 AND 1000),
    estado              TEXT NOT NULL DEFAULT 'confirmada' CHECK (estado IN ('confirmada', 'anulada')),
    version             INTEGER NOT NULL DEFAULT 1 CHECK (version >= 1),
    persona_id          INTEGER NOT NULL REFERENCES persona(id),
    creado              TEXT NOT NULL,
    CHECK (salida > llegada),
    CHECK (origen != 'directa' OR referencia_origen IS NULL)
);
CREATE INDEX reserva_unidad_llegada ON reserva (unidad_id, llegada);
CREATE INDEX reserva_titular ON reserva (cliente_id);
-- La misma reserva de una plataforma no entra dos veces (mientras no se anule).
CREATE UNIQUE INDEX reserva_referencia_unica ON reserva (origen, referencia_origen)
    WHERE referencia_origen IS NOT NULL AND estado = 'confirmada';
CREATE TRIGGER reserva_sin_borrar BEFORE DELETE ON reserva
BEGIN SELECT RAISE(ABORT, 'Las reservas no se borran: se anulan'); END;
CREATE TRIGGER reserva_sin_solape_alta BEFORE INSERT ON reserva
WHEN NEW.estado = 'confirmada' AND EXISTS (
    SELECT 1 FROM reserva r WHERE r.unidad_id = NEW.unidad_id AND r.estado = 'confirmada'
    AND r.llegada < NEW.salida AND NEW.llegada < r.salida)
BEGIN SELECT RAISE(ABORT, 'Esa unidad ya está reservada en esas noches'); END;
CREATE TRIGGER reserva_sin_solape_cambio BEFORE UPDATE OF unidad_id, llegada, salida, estado ON reserva
WHEN NEW.estado = 'confirmada' AND EXISTS (
    SELECT 1 FROM reserva r WHERE r.id != NEW.id AND r.unidad_id = NEW.unidad_id AND r.estado = 'confirmada'
    AND r.llegada < NEW.salida AND NEW.llegada < r.salida)
BEGIN SELECT RAISE(ABORT, 'Esa unidad ya está reservada en esas noches'); END;
CREATE TRIGGER reserva_anulada_cerrada BEFORE UPDATE ON reserva
WHEN OLD.estado = 'anulada'
BEGIN SELECT RAISE(ABORT, 'Una reserva anulada ya no cambia: haz otra'); END;
CREATE TRIGGER reserva_mismo_numero BEFORE UPDATE OF numero, cliente_id, persona_id, creado ON reserva
WHEN NEW.numero != OLD.numero OR NEW.cliente_id != OLD.cliente_id OR NEW.persona_id != OLD.persona_id
     OR NEW.creado != OLD.creado
BEGIN SELECT RAISE(ABORT, 'Una reserva no cambia de número ni de titular: anúlala y haz otra'); END;

-- Historia de cada reserva: el alta (versión 1), cada cambio y la anulación, con quién, cuándo, qué había antes y
-- qué hay después (JSON). No se cambia ni se borra.
CREATE TABLE reserva_cambio (
    id              INTEGER PRIMARY KEY,
    reserva_id      INTEGER NOT NULL REFERENCES reserva(id),
    version         INTEGER NOT NULL CHECK (version >= 1),
    tipo            TEXT NOT NULL CHECK (tipo IN ('alta', 'cambio', 'anulacion')),
    antes           TEXT,
    despues         TEXT NOT NULL,
    motivo          TEXT CHECK (motivo IS NULL OR length(motivo) BETWEEN 1 AND 300),
    persona_id      INTEGER NOT NULL REFERENCES persona(id),
    momento         TEXT NOT NULL,
    UNIQUE (reserva_id, version),
    CHECK ((tipo = 'alta') = (version = 1)),
    CHECK ((tipo = 'alta') = (antes IS NULL)),
    CHECK (tipo != 'anulacion' OR motivo IS NOT NULL)
);
CREATE TRIGGER reserva_cambio_sin_cambios BEFORE UPDATE ON reserva_cambio
BEGIN SELECT RAISE(ABORT, 'La historia de una reserva no se cambia'); END;
CREATE TRIGGER reserva_cambio_sin_borrar BEFORE DELETE ON reserva_cambio
BEGIN SELECT RAISE(ABORT, 'La historia de una reserva no se borra'); END;
CREATE TRIGGER reserva_cambio_apuntado BEFORE UPDATE ON reserva
WHEN OLD.estado = 'confirmada' AND (NEW.version != OLD.version + 1 OR NOT EXISTS (
    SELECT 1 FROM reserva_cambio WHERE reserva_id = NEW.id AND version = NEW.version
    AND tipo = CASE WHEN NEW.estado = 'anulada' THEN 'anulacion' ELSE 'cambio' END))
BEGIN SELECT RAISE(ABORT, 'Una reserva cambia apuntándolo antes en su historia'); END;
