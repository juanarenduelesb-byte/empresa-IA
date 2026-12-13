-- Migración 0040: Taller, averías ocultas, garantía y estancia (T9, 13/12/2026; TA9, TA13 y TA16 de TERMINADO.md).
-- Se aplica a todos los centros, pero solo el taller usa estas tablas y columnas: en los demás se quedan vacías.
--
-- - Averías ocultas (`averia_oculta`): lo que aparece durante la reparación, con su importe. RD 1457/1986, art. 14.6
--   (leído del BOE el 12/12/2026): «deberán ser puestos en conocimiento del usuario en el plazo máximo de cuarenta y
--   ocho horas, con expresión de su importe, y solamente previa conformidad expresa del mismo podrá realizarse la
--   reparación». Estados: detectada → avisada → aceptada o rechazada. El aviso se apunta una vez (quién, cómo y
--   cuándo); la respuesta, una vez y solo tras el aviso, con quién da la conformidad, cómo y cuándo. Solo una
--   aceptada tiene trabajo en la orden (`trabajo_id`). Nada se borra.
-- - Garantía (`orden_garantia`): el plazo que el taller tiene apuntado (meses y kilómetros, en `centro`) se copia al
--   entregar cada reparación, para que cambiarlo luego no cambie las garantías ya dadas. El art. 16 del RD (garantía)
--   **no se ha leído en el BOE**: el plazo lo escribe el taller y el programa no trae ninguno.
-- - Trabajos en garantía (`orden_trabajo_garantia`): un trabajo a 0 € con la orden de la que es garantía y el motivo.
-- - Avisos al cliente (`orden_aviso`): cuándo se le dijo que decidiera el presupuesto o que recogiera el coche. Con
--   él, el programa cuenta los días de estancia que pasan del plazo del taller y **propone** el cargo; nunca lo cobra
--   solo. El art. 15 del RD **no se ha leído en el BOE**: el plazo y el precio por día los escribe el taller.

ALTER TABLE centro ADD COLUMN garantia_meses INTEGER CHECK (garantia_meses IS NULL OR garantia_meses BETWEEN 1 AND 120);
ALTER TABLE centro ADD COLUMN garantia_km INTEGER CHECK (garantia_km IS NULL OR garantia_km BETWEEN 1 AND 1000000);
ALTER TABLE centro ADD COLUMN estancia_dias_habiles INTEGER
    CHECK (estancia_dias_habiles IS NULL OR estancia_dias_habiles BETWEEN 1 AND 60);
ALTER TABLE centro ADD COLUMN estancia_precio_dia_cent INTEGER
    CHECK (estancia_precio_dia_cent IS NULL OR estancia_precio_dia_cent BETWEEN 0 AND 10000000);

CREATE TABLE averia_oculta (
    id                  INTEGER PRIMARY KEY,
    orden_id            INTEGER NOT NULL REFERENCES orden(id),
    tipo                TEXT NOT NULL DEFAULT 'mano_obra' CHECK (tipo IN ('mano_obra', 'pieza')),
    descripcion         TEXT NOT NULL CHECK (length(descripcion) BETWEEN 3 AND 300),
    mano_obra_decimas   INTEGER CHECK (mano_obra_decimas IS NULL OR mano_obra_decimas BETWEEN 1 AND 400),
    cantidad            INTEGER NOT NULL DEFAULT 1 CHECK (cantidad BETWEEN 1 AND 999),
    importe_cent        INTEGER NOT NULL CHECK (importe_cent BETWEEN 0 AND 100000000),  -- IVA incluido, como el presupuesto
    estado              TEXT NOT NULL DEFAULT 'detectada'
                        CHECK (estado IN ('detectada', 'avisada', 'aceptada', 'rechazada')),
    detectada_por       INTEGER NOT NULL REFERENCES persona(id),
    detectada_en        TEXT NOT NULL,
    avisado_por         INTEGER REFERENCES persona(id),
    avisado_en          TEXT,
    aviso_medio         TEXT CHECK (aviso_medio IS NULL OR aviso_medio IN ('en_persona', 'telefono', 'correo', 'mensaje')),
    aviso_nota          TEXT CHECK (aviso_nota IS NULL OR length(aviso_nota) BETWEEN 1 AND 300),
    respuesta_por       INTEGER REFERENCES persona(id),
    respuesta_en        TEXT,
    respuesta_quien     TEXT CHECK (respuesta_quien IS NULL OR length(respuesta_quien) BETWEEN 2 AND 120),
    respuesta_medio     TEXT CHECK (respuesta_medio IS NULL
                                    OR respuesta_medio IN ('en_persona', 'telefono', 'correo', 'mensaje')),
    respuesta_nota      TEXT CHECK (respuesta_nota IS NULL OR length(respuesta_nota) BETWEEN 1 AND 300),
    firma_png           BLOB,
    firma_sha256        TEXT,
    trabajo_id          INTEGER REFERENCES orden_trabajo(id),
    CHECK (estado = 'detectada' OR (avisado_por IS NOT NULL AND avisado_en IS NOT NULL AND aviso_medio IS NOT NULL)),
    CHECK (estado NOT IN ('aceptada', 'rechazada')
           OR (respuesta_por IS NOT NULL AND respuesta_en IS NOT NULL AND respuesta_quien IS NOT NULL
               AND respuesta_medio IS NOT NULL)),
    CHECK ((estado = 'aceptada') = (trabajo_id IS NOT NULL))
);
CREATE INDEX averia_oculta_orden ON averia_oculta (orden_id, id);
CREATE TRIGGER averia_oculta_sin_borrar BEFORE DELETE ON averia_oculta
BEGIN SELECT RAISE(ABORT, 'Las averías ocultas no se borran'); END;
CREATE TRIGGER averia_oculta_nueva BEFORE INSERT ON averia_oculta
WHEN NEW.estado != 'detectada'
BEGIN SELECT RAISE(ABORT, 'Una avería oculta empieza como detectada: hay que avisar al cliente (art. 14.6)'); END;
CREATE TRIGGER averia_oculta_lo_detectado BEFORE UPDATE OF orden_id, tipo, descripcion, mano_obra_decimas, cantidad,
    importe_cent, detectada_por, detectada_en ON averia_oculta
WHEN NEW.orden_id IS NOT OLD.orden_id OR NEW.tipo IS NOT OLD.tipo OR NEW.descripcion IS NOT OLD.descripcion
     OR NEW.mano_obra_decimas IS NOT OLD.mano_obra_decimas OR NEW.cantidad IS NOT OLD.cantidad
     OR NEW.importe_cent IS NOT OLD.importe_cent OR NEW.detectada_por IS NOT OLD.detectada_por
     OR NEW.detectada_en IS NOT OLD.detectada_en
BEGIN SELECT RAISE(ABORT, 'Lo que se avisó al cliente no cambia: apunta otra avería oculta'); END;
CREATE TRIGGER averia_oculta_pasos BEFORE UPDATE OF estado ON averia_oculta
WHEN NOT ((OLD.estado = 'detectada' AND NEW.estado = 'avisada')
          OR (OLD.estado = 'avisada' AND NEW.estado IN ('aceptada', 'rechazada')))
BEGIN SELECT RAISE(ABORT, 'Una avería oculta va de detectada a avisada y de avisada a aceptada o rechazada'); END;
CREATE TRIGGER averia_oculta_respondida BEFORE UPDATE ON averia_oculta
WHEN OLD.estado IN ('aceptada', 'rechazada')
BEGIN SELECT RAISE(ABORT, 'La respuesta del cliente a una avería oculta ya no cambia'); END;
CREATE TRIGGER averia_oculta_aviso_una_vez BEFORE UPDATE OF avisado_por, avisado_en, aviso_medio, aviso_nota
    ON averia_oculta
WHEN OLD.avisado_en IS NOT NULL AND (NEW.avisado_por IS NOT OLD.avisado_por OR NEW.avisado_en IS NOT OLD.avisado_en
     OR NEW.aviso_medio IS NOT OLD.aviso_medio OR NEW.aviso_nota IS NOT OLD.aviso_nota)
BEGIN SELECT RAISE(ABORT, 'El aviso al cliente se apunta una vez'); END;

CREATE TABLE orden_garantia (
    orden_id            INTEGER PRIMARY KEY REFERENCES orden(id),
    meses               INTEGER CHECK (meses IS NULL OR meses BETWEEN 1 AND 120),
    km                  INTEGER CHECK (km IS NULL OR km BETWEEN 1 AND 1000000),
    desde               TEXT NOT NULL,           -- día de la entrega
    km_desde            INTEGER,                 -- kilómetros con que entró el coche
    hasta_dia           TEXT,
    hasta_km            INTEGER,
    creado              TEXT NOT NULL,
    CHECK (meses IS NOT NULL OR km IS NOT NULL)
);
CREATE TRIGGER orden_garantia_sin_cambios BEFORE UPDATE ON orden_garantia
BEGIN SELECT RAISE(ABORT, 'La garantía dada en una entrega no cambia'); END;
CREATE TRIGGER orden_garantia_sin_borrar BEFORE DELETE ON orden_garantia
BEGIN SELECT RAISE(ABORT, 'La garantía dada en una entrega no se borra'); END;

CREATE TABLE orden_trabajo_garantia (
    trabajo_id          INTEGER PRIMARY KEY REFERENCES orden_trabajo(id),
    de_orden_id         INTEGER NOT NULL REFERENCES orden(id),
    motivo              TEXT NOT NULL CHECK (length(motivo) BETWEEN 3 AND 300),
    persona_id          INTEGER NOT NULL REFERENCES persona(id),
    creado              TEXT NOT NULL
);
CREATE TRIGGER orden_trabajo_garantia_a_cero BEFORE INSERT ON orden_trabajo_garantia
WHEN NOT EXISTS (SELECT 1 FROM orden_trabajo WHERE id = NEW.trabajo_id AND precio_cent = 0)
     OR NOT EXISTS (SELECT 1 FROM orden_garantia WHERE orden_id = NEW.de_orden_id)
BEGIN SELECT RAISE(ABORT, 'Un trabajo en garantía va a 0 € y cita una reparación con garantía'); END;
CREATE TRIGGER orden_trabajo_garantia_sin_cambios BEFORE UPDATE ON orden_trabajo_garantia
BEGIN SELECT RAISE(ABORT, 'Un trabajo en garantía no cambia'); END;
CREATE TRIGGER orden_trabajo_garantia_sin_borrar BEFORE DELETE ON orden_trabajo_garantia
BEGIN SELECT RAISE(ABORT, 'Un trabajo en garantía no se borra'); END;

CREATE TABLE orden_aviso (
    id                  INTEGER PRIMARY KEY,
    orden_id            INTEGER NOT NULL REFERENCES orden(id),
    motivo              TEXT NOT NULL CHECK (motivo IN ('decidir', 'recoger')),
    medio               TEXT NOT NULL CHECK (medio IN ('en_persona', 'telefono', 'correo', 'mensaje')),
    nota                TEXT CHECK (nota IS NULL OR length(nota) BETWEEN 1 AND 300),
    avisado_en          TEXT NOT NULL,
    persona_id          INTEGER NOT NULL REFERENCES persona(id)
);
CREATE INDEX orden_aviso_orden ON orden_aviso (orden_id, id);
CREATE TRIGGER orden_aviso_sin_cambios BEFORE UPDATE ON orden_aviso
BEGIN SELECT RAISE(ABORT, 'Un aviso al cliente no cambia'); END;
CREATE TRIGGER orden_aviso_sin_borrar BEFORE DELETE ON orden_aviso
BEGIN SELECT RAISE(ABORT, 'Un aviso al cliente no se borra'); END;
