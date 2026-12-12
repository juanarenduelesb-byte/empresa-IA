-- Migración 0034: Taller, recepción del coche en la tablet (T3, 12/12/2026; TA2 y TA11 de TERMINADO.md).
-- Se aplica a todos los centros, pero solo el taller usa estas tablas: en los demás sectores se quedan vacías.
--
-- - Plantilla de inspección del taller: sus puntos (grupo y nombre). No se borran: se retiran. Las del perfil son
--   ejemplos y lo dicen (`ejemplo`); cada taller pone los suyos.
-- - Recepción de cada orden: lo que deja en el coche, observaciones y, al firmar, el documento exacto que se firma,
--   su huella SHA-256, la firma PNG y su huella (o, si el cliente no firma, el motivo). Firmada, ya no cambia ni se
--   borra; tampoco cambian los kilómetros, el combustible ni el motivo de la orden.
-- - Puntos de la inspección de esa recepción: copia de la plantilla al abrirla (cambiar la plantilla no cambia las
--   recepciones hechas), con «bien», «vigilar» o «cambiar» y su nota. Se cambian solo hasta firmar.
-- - Fotos de la orden por su huella (como `archivo_cliente`): las de la recepción se pueden quitar solo hasta
--   firmar; después no cambian ni se borran. Las del trabajo en el taller (fase «taller») llegan con T5.
-- - Un trabajo del presupuesto puede venir de un punto en «cambiar» de la recepción (`recepcion_punto_id`).
-- Nada de esto es el presupuesto ni el resguardo de depósito del RD 1457/1986: llegan con T4.

CREATE TABLE inspeccion_punto (
    id          INTEGER PRIMARY KEY,
    grupo       TEXT NOT NULL CHECK (length(grupo) BETWEEN 1 AND 40),
    nombre      TEXT NOT NULL CHECK (length(nombre) BETWEEN 1 AND 80),
    orden       INTEGER NOT NULL,
    activo      INTEGER NOT NULL DEFAULT 1 CHECK (activo IN (0, 1)),
    ejemplo     INTEGER NOT NULL DEFAULT 0 CHECK (ejemplo IN (0, 1)),
    creado      TEXT NOT NULL,
    UNIQUE (grupo, nombre)
);
CREATE TRIGGER inspeccion_punto_sin_borrar BEFORE DELETE ON inspeccion_punto
BEGIN SELECT RAISE(ABORT, 'Los puntos de inspección no se borran: se retiran'); END;

CREATE TABLE recepcion (
    orden_id            INTEGER PRIMARY KEY REFERENCES orden(id),
    objetos             TEXT CHECK (objetos IS NULL OR length(objetos) BETWEEN 1 AND 500),
    observaciones       TEXT CHECK (observaciones IS NULL OR length(observaciones) BETWEEN 1 AND 2000),
    documento           TEXT,
    documento_sha256    TEXT CHECK (documento_sha256 IS NULL OR length(documento_sha256) = 64),
    firma_png           BLOB,
    firma_sha256        TEXT CHECK (firma_sha256 IS NULL OR length(firma_sha256) = 64),
    sin_firma_motivo    TEXT CHECK (sin_firma_motivo IS NULL OR length(sin_firma_motivo) BETWEEN 5 AND 300),
    firmado_en          TEXT,
    firmado_por         INTEGER REFERENCES persona(id),
    persona_id          INTEGER NOT NULL REFERENCES persona(id),
    creado              TEXT NOT NULL,
    CHECK ((firmado_en IS NULL) = (documento IS NULL) AND (documento IS NULL) = (documento_sha256 IS NULL)
           AND (firmado_en IS NULL) = (firmado_por IS NULL)),
    CHECK ((firma_png IS NULL) = (firma_sha256 IS NULL)),
    CHECK (firmado_en IS NULL OR ((firma_png IS NULL) != (sin_firma_motivo IS NULL))),
    CHECK (firmado_en IS NOT NULL OR (firma_png IS NULL AND sin_firma_motivo IS NULL))
);
CREATE TRIGGER recepcion_sin_borrar BEFORE DELETE ON recepcion
BEGIN SELECT RAISE(ABORT, 'Las recepciones no se borran'); END;
CREATE TRIGGER recepcion_firmada_cerrada BEFORE UPDATE ON recepcion
WHEN OLD.firmado_en IS NOT NULL
BEGIN SELECT RAISE(ABORT, 'Una recepción firmada ya no cambia'); END;

CREATE TABLE recepcion_punto (
    id          INTEGER PRIMARY KEY,
    orden_id    INTEGER NOT NULL REFERENCES recepcion(orden_id),
    punto_id    INTEGER NOT NULL REFERENCES inspeccion_punto(id),
    grupo       TEXT NOT NULL,
    nombre      TEXT NOT NULL,
    orden       INTEGER NOT NULL,
    resultado   TEXT CHECK (resultado IS NULL OR resultado IN ('bien', 'vigilar', 'cambiar')),
    nota        TEXT CHECK (nota IS NULL OR length(nota) BETWEEN 1 AND 300),
    persona_id  INTEGER REFERENCES persona(id),
    momento     TEXT,
    UNIQUE (orden_id, punto_id)
);
CREATE TRIGGER recepcion_punto_sin_borrar BEFORE DELETE ON recepcion_punto
BEGIN SELECT RAISE(ABORT, 'Los puntos de una recepción no se borran'); END;
CREATE TRIGGER recepcion_punto_firmada BEFORE UPDATE ON recepcion_punto
WHEN (SELECT firmado_en FROM recepcion WHERE orden_id = OLD.orden_id) IS NOT NULL
BEGIN SELECT RAISE(ABORT, 'La inspección de una recepción firmada ya no cambia'); END;
CREATE TRIGGER recepcion_punto_nuevo_firmada BEFORE INSERT ON recepcion_punto
WHEN (SELECT firmado_en FROM recepcion WHERE orden_id = NEW.orden_id) IS NOT NULL
BEGIN SELECT RAISE(ABORT, 'La inspección de una recepción firmada ya no cambia'); END;
CREATE TRIGGER recepcion_punto_copia BEFORE UPDATE OF orden_id, punto_id, grupo, nombre, orden ON recepcion_punto
WHEN NEW.orden_id IS NOT OLD.orden_id OR NEW.punto_id IS NOT OLD.punto_id OR NEW.grupo IS NOT OLD.grupo
     OR NEW.nombre IS NOT OLD.nombre OR NEW.orden IS NOT OLD.orden
BEGIN SELECT RAISE(ABORT, 'Un punto de la recepción es la copia de la plantilla de ese día: no cambia'); END;

CREATE TABLE orden_foto (
    id          INTEGER PRIMARY KEY,
    orden_id    INTEGER NOT NULL REFERENCES orden(id),
    fase        TEXT NOT NULL CHECK (fase IN ('recepcion', 'taller')),
    recepcion_punto_id INTEGER REFERENCES recepcion_punto(id),
    zona        TEXT CHECK (zona IS NULL OR length(zona) BETWEEN 1 AND 60),
    nota        TEXT CHECK (nota IS NULL OR length(nota) BETWEEN 1 AND 300),
    sha256      TEXT NOT NULL CHECK (length(sha256) = 64),
    mime        TEXT NOT NULL CHECK (mime IN ('image/jpeg', 'image/png', 'image/webp')),
    tamano      INTEGER NOT NULL CHECK (tamano > 0),
    persona_id  INTEGER NOT NULL REFERENCES persona(id),
    momento     TEXT NOT NULL
);
CREATE INDEX orden_foto_orden ON orden_foto (orden_id, id);
CREATE TRIGGER orden_foto_sin_cambios BEFORE UPDATE ON orden_foto
BEGIN SELECT RAISE(ABORT, 'Las fotos de una orden no cambian'); END;
CREATE TRIGGER orden_foto_recepcion_firmada BEFORE INSERT ON orden_foto
WHEN NEW.fase = 'recepcion' AND (SELECT firmado_en FROM recepcion WHERE orden_id = NEW.orden_id) IS NOT NULL
BEGIN SELECT RAISE(ABORT, 'La recepción ya está firmada: las fotos nuevas son del trabajo en el taller'); END;
CREATE TRIGGER orden_foto_sin_borrar BEFORE DELETE ON orden_foto
WHEN NOT (OLD.fase = 'recepcion' AND (SELECT firmado_en FROM recepcion WHERE orden_id = OLD.orden_id) IS NULL)
BEGIN SELECT RAISE(ABORT, 'Las fotos de una recepción firmada no se borran'); END;

-- Firmada la recepción, los kilómetros, el combustible y el motivo de la orden son los del documento firmado.
CREATE TRIGGER orden_recepcion_firmada BEFORE UPDATE OF km_entrada, combustible_cuartos, motivo ON orden
WHEN (NEW.km_entrada IS NOT OLD.km_entrada OR NEW.combustible_cuartos IS NOT OLD.combustible_cuartos
      OR NEW.motivo IS NOT OLD.motivo)
     AND (SELECT firmado_en FROM recepcion WHERE orden_id = NEW.id) IS NOT NULL
BEGIN SELECT RAISE(ABORT, 'La recepción ya está firmada: los kilómetros, el combustible y el motivo no cambian'); END;

ALTER TABLE orden_trabajo ADD COLUMN recepcion_punto_id INTEGER REFERENCES recepcion_punto(id);
