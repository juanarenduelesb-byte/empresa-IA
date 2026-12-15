-- Migración 0051: Alojamientos, lo que pasa con cada salida (A4, 15/12/2026; AL4, AL15 y AL5 de
-- servicios/oficios/TERMINADO.md). Perfil `alojamientos` del programa de centros (D-051). Se aplica a todos los
-- centros, pero solo el alojamiento usa estas tablas: en los demás se quedan vacías.
--
-- - `limpieza`: una por cada salida, **la crea la base** al dar de alta la reserva (disparador), para el día de la
--   salida y la unidad de la reserva; si la reserva cambia de fechas o de unidad, la limpieza pendiente se mueve con
--   ella, y si se anula, la limpieza pendiente se anula. También se pueden pedir a mano (a mitad de estancia, una
--   avería...) con su motivo. Estados: pendiente → limpiando → hecha, o anulada. Nada se borra y lo hecho no cambia.
-- - `limpieza_plantilla`: la lista de comprobación del alojamiento (la cambia el dueño). Cada limpieza nueva copia la
--   lista activa en `limpieza_punto` (otro disparador): cambiar la plantilla no cambia las limpiezas ya creadas.
-- - `limpieza_foto`: las fotos de cada limpieza, guardadas en la carpeta de archivos con el nombre de su huella, como
--   las de la ficha (`archivos.py`).
-- - `resena_estancia` (AL5): la petición de reseña de cada estancia, **solo preparada**: el programa no la envía; quien
--   esté en recepción la manda a mano o la descarta. No está en `aviso` a propósito: lo de `aviso` puede salir solo
--   por correo (`correo.enviar_automaticos`) y esto no.
-- - Tres columnas en `alojamiento` para la reseña: encendida o no, el enlace de la ficha del alojamiento y el texto
--   propio. Empieza apagada.
-- Ninguna norma leída pide nada de esto: es del producto (patrón de Lodgify, Net2rent y GuestReady, leídos en A0).

CREATE TABLE limpieza (
    id                  INTEGER PRIMARY KEY,
    unidad_id           INTEGER NOT NULL REFERENCES unidad(id),
    reserva_id          INTEGER REFERENCES reserva(id),
    dia                 TEXT NOT NULL CHECK (dia GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]'),
    motivo              TEXT NOT NULL CHECK (motivo IN ('salida', 'a_mano')),
    encargo             TEXT CHECK (encargo IS NULL OR length(encargo) BETWEEN 1 AND 300),
    persona_id          INTEGER REFERENCES persona(id),
    estado              TEXT NOT NULL DEFAULT 'pendiente'
                        CHECK (estado IN ('pendiente', 'limpiando', 'hecha', 'anulada')),
    empezada            TEXT,
    terminada           TEXT,
    hecha_por           INTEGER REFERENCES persona(id),
    incidencia          TEXT CHECK (incidencia IS NULL OR length(incidencia) BETWEEN 1 AND 1000),
    sin_hacer_motivo    TEXT CHECK (sin_hacer_motivo IS NULL OR length(sin_hacer_motivo) BETWEEN 1 AND 300),
    anulada_motivo      TEXT CHECK (anulada_motivo IS NULL OR length(anulada_motivo) BETWEEN 1 AND 300),
    creado              TEXT NOT NULL,
    CHECK ((motivo = 'salida') = (reserva_id IS NOT NULL)),
    CHECK (motivo = 'salida' OR encargo IS NOT NULL),
    CHECK ((estado = 'anulada') = (anulada_motivo IS NOT NULL)),
    CHECK (estado != 'hecha' OR (terminada IS NOT NULL AND hecha_por IS NOT NULL))
);
CREATE INDEX limpieza_dia ON limpieza (dia, estado);
CREATE INDEX limpieza_unidad ON limpieza (unidad_id, dia);
-- Una sola limpieza abierta por salida.
CREATE UNIQUE INDEX limpieza_abierta_por_reserva ON limpieza (reserva_id)
    WHERE reserva_id IS NOT NULL AND estado IN ('pendiente', 'limpiando');
CREATE TRIGGER limpieza_sin_borrar BEFORE DELETE ON limpieza
BEGIN SELECT RAISE(ABORT, 'Las limpiezas no se borran: se anulan'); END;
CREATE TRIGGER limpieza_cerrada BEFORE UPDATE ON limpieza
WHEN OLD.estado IN ('hecha', 'anulada')
BEGIN SELECT RAISE(ABORT, 'Una limpieza hecha o anulada no cambia'); END;
CREATE TRIGGER limpieza_estados BEFORE UPDATE OF estado ON limpieza
WHEN OLD.estado != NEW.estado AND NOT (
    (OLD.estado = 'pendiente' AND NEW.estado IN ('limpiando', 'hecha', 'anulada'))
    OR (OLD.estado = 'limpiando' AND NEW.estado = 'hecha'))
BEGIN SELECT RAISE(ABORT, 'Ese cambio de estado de la limpieza no vale'); END;

CREATE TABLE limpieza_plantilla (
    id              INTEGER PRIMARY KEY,
    orden           INTEGER NOT NULL CHECK (orden BETWEEN 1 AND 100),
    texto           TEXT NOT NULL CHECK (length(texto) BETWEEN 1 AND 120),
    activo          INTEGER NOT NULL DEFAULT 1 CHECK (activo IN (0, 1))
);
CREATE TRIGGER limpieza_plantilla_sin_borrar BEFORE DELETE ON limpieza_plantilla
BEGIN SELECT RAISE(ABORT, 'Los puntos de la lista no se borran: se quitan'); END;
-- La lista de partida del programa (el dueño la cambia). No sale de ninguna norma.
INSERT INTO limpieza_plantilla (orden, texto) VALUES
    (1, 'Ventilar y sacar la basura'),
    (2, 'Cambiar la ropa de cama'),
    (3, 'Cambiar las toallas'),
    (4, 'Baño limpio y desinfectado'),
    (5, 'Cocina: menaje, nevera, horno y microondas'),
    (6, 'Suelos barridos y fregados'),
    (7, 'Reponer papel, jabón y lo de bienvenida'),
    (8, 'Mirar desperfectos y cosas olvidadas'),
    (9, 'Llaves y mandos en su sitio');

CREATE TABLE limpieza_punto (
    id              INTEGER PRIMARY KEY,
    limpieza_id     INTEGER NOT NULL REFERENCES limpieza(id),
    orden           INTEGER NOT NULL,
    texto           TEXT NOT NULL CHECK (length(texto) BETWEEN 1 AND 120),
    hecho           INTEGER NOT NULL DEFAULT 0 CHECK (hecho IN (0, 1)),
    persona_id      INTEGER REFERENCES persona(id),
    momento         TEXT,
    UNIQUE (limpieza_id, orden)
);
CREATE TRIGGER limpieza_punto_sin_borrar BEFORE DELETE ON limpieza_punto
BEGIN SELECT RAISE(ABORT, 'Los puntos de una limpieza no se borran'); END;
CREATE TRIGGER limpieza_punto_cerrado BEFORE UPDATE ON limpieza_punto
WHEN (SELECT estado FROM limpieza WHERE id = OLD.limpieza_id) IN ('hecha', 'anulada')
BEGIN SELECT RAISE(ABORT, 'La limpieza está cerrada: su lista no cambia'); END;
CREATE TRIGGER limpieza_con_su_lista AFTER INSERT ON limpieza
BEGIN
    INSERT INTO limpieza_punto (limpieza_id, orden, texto)
    SELECT NEW.id, ROW_NUMBER() OVER (ORDER BY orden, id), texto FROM limpieza_plantilla WHERE activo = 1;
END;

CREATE TABLE limpieza_foto (
    id              INTEGER PRIMARY KEY,
    limpieza_id     INTEGER NOT NULL REFERENCES limpieza(id),
    sha256          TEXT NOT NULL CHECK (length(sha256) = 64),
    mime            TEXT NOT NULL CHECK (mime IN ('image/jpeg', 'image/png', 'image/webp')),
    tamano          INTEGER NOT NULL CHECK (tamano > 0),
    nota            TEXT CHECK (nota IS NULL OR length(nota) BETWEEN 1 AND 300),
    persona_id      INTEGER NOT NULL REFERENCES persona(id),
    momento         TEXT NOT NULL
);
CREATE TRIGGER limpieza_foto_sin_borrar BEFORE DELETE ON limpieza_foto
BEGIN SELECT RAISE(ABORT, 'Las fotos de una limpieza no se borran'); END;
CREATE TRIGGER limpieza_foto_cerrada BEFORE INSERT ON limpieza_foto
WHEN (SELECT estado FROM limpieza WHERE id = NEW.limpieza_id) IN ('hecha', 'anulada')
BEGIN SELECT RAISE(ABORT, 'La limpieza está cerrada: no se añaden fotos'); END;

-- Con cada salida, su limpieza (AL4). La crea la base para que ninguna reserva se quede sin ella, entre por donde
-- entre (a mano o al completar un bloqueo del calendario de una plataforma, A3).
CREATE TRIGGER reserva_con_limpieza AFTER INSERT ON reserva
WHEN NEW.estado = 'confirmada'
BEGIN
    INSERT INTO limpieza (unidad_id, reserva_id, dia, motivo, creado)
    VALUES (NEW.unidad_id, NEW.id, NEW.salida, 'salida', NEW.creado);
END;
CREATE TRIGGER reserva_mueve_limpieza AFTER UPDATE OF unidad_id, salida ON reserva
WHEN NEW.estado = 'confirmada' AND (OLD.unidad_id != NEW.unidad_id OR OLD.salida != NEW.salida)
BEGIN
    UPDATE limpieza SET unidad_id = NEW.unidad_id, dia = NEW.salida
    WHERE reserva_id = NEW.id AND estado = 'pendiente';
    -- Si ya se estaba limpiando o se había hecho (una estancia que se alarga), hace falta otra.
    INSERT INTO limpieza (unidad_id, reserva_id, dia, motivo, creado)
    SELECT NEW.unidad_id, NEW.id, NEW.salida, 'salida', strftime('%Y-%m-%dT%H:%M:%S', 'now', 'localtime')
    WHERE NOT EXISTS (SELECT 1 FROM limpieza WHERE reserva_id = NEW.id AND estado IN ('pendiente', 'limpiando'));
END;
CREATE TRIGGER reserva_anulada_sin_limpieza AFTER UPDATE OF estado ON reserva
WHEN OLD.estado = 'confirmada' AND NEW.estado = 'anulada'
BEGIN
    UPDATE limpieza SET estado = 'anulada', anulada_motivo = 'Se anuló la reserva'
    WHERE reserva_id = NEW.id AND estado = 'pendiente';
END;
-- Las reservas que ya había (no debería haber ninguna: el perfil aún no está activo) reciben la suya.
INSERT INTO limpieza (unidad_id, reserva_id, dia, motivo, creado)
SELECT r.unidad_id, r.id, r.salida, 'salida', r.creado FROM reserva r
WHERE r.estado = 'confirmada' AND NOT EXISTS (SELECT 1 FROM limpieza l WHERE l.reserva_id = r.id);

-- La petición de reseña de cada estancia (AL5): solo preparada.
ALTER TABLE alojamiento ADD COLUMN resena_activa INTEGER NOT NULL DEFAULT 0 CHECK (resena_activa IN (0, 1));
ALTER TABLE alojamiento ADD COLUMN resena_enlace TEXT
    CHECK (resena_enlace IS NULL OR (resena_enlace LIKE 'https://%' AND length(resena_enlace) BETWEEN 12 AND 300));
ALTER TABLE alojamiento ADD COLUMN resena_texto TEXT
    CHECK (resena_texto IS NULL OR length(resena_texto) BETWEEN 1 AND 500);

CREATE TABLE resena_estancia (
    id              INTEGER PRIMARY KEY,
    reserva_id      INTEGER NOT NULL UNIQUE REFERENCES reserva(id),
    cliente_id      INTEGER NOT NULL REFERENCES cliente(id),
    para_dia        TEXT NOT NULL CHECK (para_dia GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]'),
    canal           TEXT NOT NULL CHECK (canal IN ('telefono', 'email')),
    destino         TEXT NOT NULL CHECK (length(destino) BETWEEN 1 AND 120),
    texto           TEXT NOT NULL CHECK (length(texto) BETWEEN 1 AND 800),
    estado          TEXT NOT NULL DEFAULT 'preparada' CHECK (estado IN ('preparada', 'hecha_a_mano', 'descartada')),
    generado_en     TEXT NOT NULL,
    persona_id      INTEGER REFERENCES persona(id),
    marcado_en      TEXT,
    CHECK ((estado = 'preparada') = (marcado_en IS NULL))
);
CREATE TRIGGER resena_estancia_sin_borrar BEFORE DELETE ON resena_estancia
BEGIN SELECT RAISE(ABORT, 'Las peticiones de reseña no se borran: se descartan'); END;
CREATE TRIGGER resena_estancia_cerrada BEFORE UPDATE ON resena_estancia
WHEN OLD.estado != 'preparada'
BEGIN SELECT RAISE(ABORT, 'Esa petición de reseña ya se mandó o se descartó'); END;
