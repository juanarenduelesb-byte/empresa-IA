-- Migración 0075: cobros y pagos de Gestión (GT3, 24/12/2026; GE9 de servicios/empresas-y-autonomos/TERMINADO.md; D-062,
-- propuesta). Solo la usa el perfil `gestion`.
--
-- - `gestion_cobro` cuelga del presupuesto aceptado, no de la factura: si la factura se rectifica y se hace otra, lo que
--   el cliente ya pagó sigue contando. `devolucion` es dinero que se le devuelve.
-- - `gestion_pago` cuelga del número de recepción del gasto, que se conserva al corregirlo.
-- Se anulan con su motivo; no se cambian ni se borran. Que no se cobre ni se pague de más lo comprueba también la base.
CREATE TABLE gestion_cobro (
    id          INTEGER PRIMARY KEY,
    version_id  INTEGER NOT NULL REFERENCES pres_version(id),
    tipo        TEXT NOT NULL CHECK (tipo IN ('cobro', 'devolucion')),
    fecha       TEXT NOT NULL CHECK (fecha GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]'),
    importe_cent INTEGER NOT NULL CHECK (importe_cent > 0),
    forma       TEXT NOT NULL CHECK (forma IN ('transferencia', 'tarjeta', 'bizum', 'efectivo', 'domiciliacion', 'otra')),
    nota        TEXT CHECK (nota IS NULL OR length(nota) BETWEEN 1 AND 200),
    persona_id  INTEGER NOT NULL REFERENCES persona(id),
    momento     TEXT NOT NULL,
    anulado_en  TEXT,
    anulado_por INTEGER REFERENCES persona(id),
    motivo      TEXT CHECK (motivo IS NULL OR length(motivo) BETWEEN 1 AND 200),
    CHECK ((anulado_en IS NULL) = (motivo IS NULL) AND (anulado_en IS NULL) = (anulado_por IS NULL))
);
CREATE INDEX gestion_cobro_version ON gestion_cobro (version_id);
CREATE TRIGGER gestion_cobro_no_de_mas BEFORE INSERT ON gestion_cobro
WHEN NEW.tipo = 'cobro' AND NEW.importe_cent
     + (SELECT IFNULL(SUM(CASE tipo WHEN 'cobro' THEN importe_cent ELSE -importe_cent END), 0) FROM gestion_cobro
        WHERE version_id = NEW.version_id AND anulado_en IS NULL)
     > IFNULL((SELECT f.total_cent - g.retencion_cent FROM gestion_factura g JOIN factura f ON f.id = g.factura_id
               WHERE g.version_id = NEW.version_id AND f.rectifica_id IS NULL
                     AND NOT EXISTS (SELECT 1 FROM factura r WHERE r.rectifica_id = f.id)), 0)
BEGIN SELECT RAISE(ABORT, 'Ese cobro pasa de lo que queda por cobrar'); END;
CREATE TRIGGER gestion_cobro_devolver_lo_cobrado BEFORE INSERT ON gestion_cobro
WHEN NEW.tipo = 'devolucion' AND NEW.importe_cent
     > (SELECT IFNULL(SUM(CASE tipo WHEN 'cobro' THEN importe_cent ELSE -importe_cent END), 0) FROM gestion_cobro
        WHERE version_id = NEW.version_id AND anulado_en IS NULL)
BEGIN SELECT RAISE(ABORT, 'No se devuelve más de lo cobrado'); END;
CREATE TRIGGER gestion_cobro_sin_cambios BEFORE UPDATE ON gestion_cobro
WHEN OLD.anulado_en IS NOT NULL OR NEW.anulado_en IS NULL OR NEW.id IS NOT OLD.id
     OR NEW.version_id IS NOT OLD.version_id OR NEW.tipo IS NOT OLD.tipo OR NEW.fecha IS NOT OLD.fecha
     OR NEW.importe_cent IS NOT OLD.importe_cent OR NEW.forma IS NOT OLD.forma OR NEW.nota IS NOT OLD.nota
     OR NEW.persona_id IS NOT OLD.persona_id OR NEW.momento IS NOT OLD.momento
BEGIN SELECT RAISE(ABORT, 'Un cobro apuntado no cambia: se anula con su motivo'); END;
CREATE TRIGGER gestion_cobro_sin_borrar BEFORE DELETE ON gestion_cobro
BEGIN SELECT RAISE(ABORT, 'Un cobro no se borra: se anula con su motivo'); END;

CREATE TABLE gestion_pago (
    id          INTEGER PRIMARY KEY,
    recepcion   TEXT NOT NULL,
    fecha       TEXT NOT NULL CHECK (fecha GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]'),
    importe_cent INTEGER NOT NULL CHECK (importe_cent > 0),
    forma       TEXT NOT NULL CHECK (forma IN ('transferencia', 'tarjeta', 'bizum', 'efectivo', 'domiciliacion', 'otra')),
    nota        TEXT CHECK (nota IS NULL OR length(nota) BETWEEN 1 AND 200),
    persona_id  INTEGER NOT NULL REFERENCES persona(id),
    momento     TEXT NOT NULL,
    anulado_en  TEXT,
    anulado_por INTEGER REFERENCES persona(id),
    motivo      TEXT CHECK (motivo IS NULL OR length(motivo) BETWEEN 1 AND 200),
    CHECK ((anulado_en IS NULL) = (motivo IS NULL) AND (anulado_en IS NULL) = (anulado_por IS NULL))
);
CREATE INDEX gestion_pago_recepcion ON gestion_pago (recepcion);
CREATE TRIGGER gestion_pago_no_de_mas BEFORE INSERT ON gestion_pago
WHEN NEW.importe_cent + (SELECT IFNULL(SUM(importe_cent), 0) FROM gestion_pago
                         WHERE recepcion = NEW.recepcion AND anulado_en IS NULL)
     > IFNULL((SELECT total_cent - retencion_cent FROM gestion_gasto
               WHERE recepcion = NEW.recepcion AND anulado_en IS NULL), 0)
BEGIN SELECT RAISE(ABORT, 'Ese pago pasa de lo que queda por pagar'); END;
CREATE TRIGGER gestion_pago_sin_cambios BEFORE UPDATE ON gestion_pago
WHEN OLD.anulado_en IS NOT NULL OR NEW.anulado_en IS NULL OR NEW.id IS NOT OLD.id
     OR NEW.recepcion IS NOT OLD.recepcion OR NEW.fecha IS NOT OLD.fecha
     OR NEW.importe_cent IS NOT OLD.importe_cent OR NEW.forma IS NOT OLD.forma OR NEW.nota IS NOT OLD.nota
     OR NEW.persona_id IS NOT OLD.persona_id OR NEW.momento IS NOT OLD.momento
BEGIN SELECT RAISE(ABORT, 'Un pago apuntado no cambia: se anula con su motivo'); END;
CREATE TRIGGER gestion_pago_sin_borrar BEFORE DELETE ON gestion_pago
BEGIN SELECT RAISE(ABORT, 'Un pago no se borra: se anula con su motivo'); END;

-- Lo que la aplicación ya comprueba, también por la base: no se anula un gasto con pagos (salvo para corregirlo) ni un
-- cobro que ya se devolvió, y un `INSERT OR REPLACE` no sustituye lo guardado (no pasa por los avisos de borrado).
CREATE TRIGGER gestion_gasto_con_pagos BEFORE UPDATE OF anulado_en ON gestion_gasto
WHEN NEW.motivo IS NOT 'Corregido'
     AND EXISTS (SELECT 1 FROM gestion_pago WHERE recepcion = OLD.recepcion AND anulado_en IS NULL)
BEGIN SELECT RAISE(ABORT, 'Ese gasto tiene pagos: se anulan antes'); END;
CREATE TRIGGER gestion_cobro_ya_devuelto BEFORE UPDATE OF anulado_en ON gestion_cobro
WHEN OLD.tipo = 'cobro' AND OLD.importe_cent
     > (SELECT IFNULL(SUM(CASE tipo WHEN 'cobro' THEN importe_cent ELSE -importe_cent END), 0) FROM gestion_cobro
        WHERE version_id = OLD.version_id AND anulado_en IS NULL)
BEGIN SELECT RAISE(ABORT, 'De ese cobro ya se ha devuelto dinero'); END;
CREATE TRIGGER gestion_factura_sin_sustituir BEFORE INSERT ON gestion_factura
WHEN EXISTS (SELECT 1 FROM gestion_factura WHERE factura_id = NEW.factura_id)
BEGIN SELECT RAISE(ABORT, 'Una factura emitida no se cambia'); END;
CREATE TRIGGER factura_iva_sin_sustituir BEFORE INSERT ON factura_iva
WHEN EXISTS (SELECT 1 FROM factura_iva WHERE factura_id = NEW.factura_id AND tipo_bp = NEW.tipo_bp)
BEGIN SELECT RAISE(ABORT, 'Una factura emitida no se cambia'); END;
CREATE TRIGGER gestion_gasto_sin_sustituir BEFORE INSERT ON gestion_gasto
WHEN EXISTS (SELECT 1 FROM gestion_gasto WHERE id = NEW.id OR (recepcion = NEW.recepcion AND anulado_en IS NULL)
                                               OR corrige_id = NEW.corrige_id)
BEGIN SELECT RAISE(ABORT, 'Un gasto apuntado no cambia: se corrige o se anula con su motivo'); END;
CREATE TRIGGER gestion_gasto_iva_sin_sustituir BEFORE INSERT ON gestion_gasto_iva
WHEN EXISTS (SELECT 1 FROM gestion_gasto_iva WHERE gasto_id = NEW.gasto_id AND tipo_bp = NEW.tipo_bp)
BEGIN SELECT RAISE(ABORT, 'Un gasto apuntado no cambia'); END;
CREATE TRIGGER gestion_cobro_sin_sustituir BEFORE INSERT ON gestion_cobro
WHEN EXISTS (SELECT 1 FROM gestion_cobro WHERE id = NEW.id)
BEGIN SELECT RAISE(ABORT, 'Un cobro apuntado no cambia: se anula con su motivo'); END;
CREATE TRIGGER gestion_pago_sin_sustituir BEFORE INSERT ON gestion_pago
WHEN EXISTS (SELECT 1 FROM gestion_pago WHERE id = NEW.id)
BEGIN SELECT RAISE(ABORT, 'Un pago apuntado no cambia: se anula con su motivo'); END;
