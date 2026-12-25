-- rehace-tablas (ver db.py: se aplica con las claves ajenas apagadas y se comprueban todas antes de confirmar)
-- Migración 0085: facturas que se repiten y retención del 1 % en Presupuestos (E2, 25/12/2026; GE2 y GE10 de
-- servicios/empresas-y-autonomos/TERMINADO.md; D-062, propuesta).
--
-- 1. `pres` se rehace para admitir la retención del 1 % (RD 439/2007, art. 95.6) y para decir cada cuánto se cobra
--    (`cada`; NULL, una sola vez, como hasta ahora). Con legacy_alter_table, SQLite no comprueba los disparadores que la
--    nombran al renombrar (como en 0076).
-- 2. `gestion_cuota`: un presupuesto aceptado que se cobra cada cierto tiempo, desde qué día y hasta cuándo.
-- 3. `gestion_cuota_factura`: qué periodo lleva cada factura. Un periodo, una factura vigente, y por lo aceptado.
-- 4. `gestion_cuota_salto`: un periodo que no se factura, con su motivo.

PRAGMA legacy_alter_table = ON;
CREATE TABLE pres_nueva (
    id              INTEGER PRIMARY KEY,
    numero          TEXT UNIQUE CHECK (numero IS NULL OR numero GLOB 'P-[0-9][0-9][0-9][0-9]-[0-9]*'),
    cliente_id      INTEGER NOT NULL REFERENCES cliente(id),
    titulo          TEXT NOT NULL CHECK (length(titulo) BETWEEN 1 AND 120),
    lugar           TEXT CHECK (lugar IS NULL OR length(lugar) BETWEEN 1 AND 200),
    iva_bp          INTEGER NOT NULL DEFAULT 2100 CHECK (iva_bp IN (0, 400, 1000, 2100)),
    sin_iva_motivo  TEXT CHECK (sin_iva_motivo IS NULL OR length(sin_iva_motivo) BETWEEN 5 AND 300),
    descuento_bp    INTEGER NOT NULL DEFAULT 0 CHECK (descuento_bp BETWEEN 0 AND 10000),
    retencion_bp    INTEGER NOT NULL DEFAULT 0 CHECK (retencion_bp IN (0, 100, 700, 1500)),
    validez_dias    INTEGER NOT NULL DEFAULT 30 CHECK (validez_dias BETWEEN 1 AND 365),
    condiciones     TEXT CHECK (condiciones IS NULL OR length(condiciones) BETWEEN 1 AND 2000),
    contrato        TEXT CHECK (contrato IS NULL OR contrato IN
                                ('empresa', 'local', 'fuera', 'visita', 'distancia', 'urgente')),
    copia_de        INTEGER REFERENCES pres(id),
    persona_id      INTEGER NOT NULL REFERENCES persona(id),
    creado          TEXT NOT NULL,
    cambiado        TEXT NOT NULL,
    cada            TEXT CHECK (cada IS NULL OR cada IN ('mes', 'trimestre', 'semestre', 'anio'))
);
INSERT INTO pres_nueva (id, numero, cliente_id, titulo, lugar, iva_bp, sin_iva_motivo, descuento_bp, retencion_bp,
                        validez_dias, condiciones, contrato, copia_de, persona_id, creado, cambiado)
SELECT id, numero, cliente_id, titulo, lugar, iva_bp, sin_iva_motivo, descuento_bp, retencion_bp, validez_dias,
       condiciones, contrato, copia_de, persona_id, creado, cambiado FROM pres;
DROP TRIGGER pres_sin_borrar;  -- DROP TABLE borra las filas y lo dispararía
DROP TABLE pres;
ALTER TABLE pres_nueva RENAME TO pres;
PRAGMA legacy_alter_table = OFF;
CREATE INDEX pres_cliente ON pres (cliente_id, id);
CREATE TRIGGER pres_numero_fijo BEFORE UPDATE OF numero ON pres WHEN OLD.numero IS NOT NULL AND NEW.numero IS NOT OLD.numero
BEGIN SELECT RAISE(ABORT, 'El número de un presupuesto no cambia'); END;
CREATE TRIGGER pres_cliente_fijo BEFORE UPDATE OF cliente_id ON pres
WHEN OLD.numero IS NOT NULL AND NEW.cliente_id IS NOT OLD.cliente_id
BEGIN SELECT RAISE(ABORT, 'Un presupuesto ya presentado no cambia de cliente'); END;
CREATE TRIGGER pres_sin_borrar BEFORE DELETE ON pres WHEN OLD.numero IS NOT NULL
BEGIN SELECT RAISE(ABORT, 'Un presupuesto ya presentado no se borra'); END;

CREATE TABLE gestion_cuota (
    version_id      INTEGER PRIMARY KEY REFERENCES pres_version(id),
    cada            TEXT NOT NULL CHECK (cada IN ('mes', 'trimestre', 'semestre', 'anio')),
    desde           TEXT NOT NULL CHECK (desde GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]'),
    cobra           TEXT NOT NULL CHECK (cobra IN ('antes', 'despues')),  -- al empezar cada periodo o al acabarlo
    plazo_dias      INTEGER NOT NULL CHECK (plazo_dias BETWEEN 0 AND 60),
    retencion_bp    INTEGER NOT NULL CHECK (retencion_bp IN (0, 100, 700, 1500)),
    persona_id      INTEGER NOT NULL REFERENCES persona(id),
    momento         TEXT NOT NULL,
    hasta           TEXT CHECK (hasta IS NULL OR hasta GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]'),
    fin_motivo      TEXT CHECK (fin_motivo IS NULL OR length(fin_motivo) BETWEEN 3 AND 200),
    fin_por         INTEGER REFERENCES persona(id),
    fin_momento     TEXT,
    CHECK ((hasta IS NULL) = (fin_motivo IS NULL) AND (hasta IS NULL) = (fin_por IS NULL)
           AND (hasta IS NULL) = (fin_momento IS NULL))
);
CREATE TRIGGER gestion_cuota_de_un_aceptado BEFORE INSERT ON gestion_cuota
WHEN (SELECT estado FROM pres_version WHERE id = NEW.version_id) IS NOT 'aceptado'
     OR EXISTS (SELECT 1 FROM pres_anulacion WHERE version_id = NEW.version_id)
     OR EXISTS (SELECT 1 FROM gestion_factura WHERE version_id = NEW.version_id)
     OR EXISTS (SELECT 1 FROM gestion_cuota WHERE version_id = NEW.version_id)
     OR (SELECT json_extract(datos, '$.cada') FROM pres_version WHERE id = NEW.version_id) IS NOT NEW.cada
BEGIN SELECT RAISE(ABORT, 'Solo se repite un presupuesto aceptado que diga cada cuánto se cobra'); END;
-- Solo cambia para decir hasta cuándo, o para quitarlo si fue un error. Lo demás, con otro presupuesto.
CREATE TRIGGER gestion_cuota_sin_cambios BEFORE UPDATE ON gestion_cuota
WHEN (OLD.hasta IS NULL) = (NEW.hasta IS NULL) OR NEW.version_id IS NOT OLD.version_id OR NEW.cada IS NOT OLD.cada
     OR NEW.desde IS NOT OLD.desde OR NEW.cobra IS NOT OLD.cobra OR NEW.plazo_dias IS NOT OLD.plazo_dias
     OR NEW.retencion_bp IS NOT OLD.retencion_bp OR NEW.persona_id IS NOT OLD.persona_id
     OR NEW.momento IS NOT OLD.momento
BEGIN SELECT RAISE(ABORT, 'Una cuota en marcha no cambia: se termina y se hace otro presupuesto'); END;
CREATE TRIGGER gestion_cuota_sin_borrar BEFORE DELETE ON gestion_cuota
BEGIN SELECT RAISE(ABORT, 'Una cuota no se borra: se termina'); END;
CREATE TRIGGER pres_anulacion_sin_cuota BEFORE INSERT ON pres_anulacion
WHEN EXISTS (SELECT 1 FROM gestion_cuota WHERE version_id = NEW.version_id AND hasta IS NULL)
BEGIN SELECT RAISE(ABORT, 'Ese presupuesto tiene cuotas en marcha: termínalas antes'); END;

CREATE TABLE gestion_cuota_factura (
    factura_id  INTEGER PRIMARY KEY REFERENCES factura(id),
    version_id  INTEGER NOT NULL REFERENCES gestion_cuota(version_id),
    periodo     TEXT NOT NULL CHECK (periodo GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]')  -- cuándo empieza
);
CREATE INDEX gestion_cuota_factura_periodo ON gestion_cuota_factura (version_id, periodo);
CREATE TRIGGER gestion_cuota_factura_al_emitir BEFORE INSERT ON gestion_cuota_factura
WHEN EXISTS (SELECT 1 FROM gestion_cuota_factura WHERE factura_id = NEW.factura_id)
     OR EXISTS (SELECT 1 FROM gestion_factura WHERE factura_id = NEW.factura_id)
     OR EXISTS (SELECT 1 FROM gestion_parcial WHERE factura_id = NEW.factura_id)
     OR ((SELECT rectifica_id FROM factura WHERE id = NEW.factura_id) IS NULL
         AND (EXISTS (SELECT 1 FROM gestion_cuota_factura c JOIN gestion_vigente v ON v.factura_id = c.factura_id
                      WHERE c.version_id = NEW.version_id AND c.periodo = NEW.periodo)
              OR EXISTS (SELECT 1 FROM gestion_cuota_salto WHERE version_id = NEW.version_id
                                                                   AND periodo = NEW.periodo AND anulado_en IS NULL)
              OR (SELECT total_cent FROM factura WHERE id = NEW.factura_id)
                 IS NOT (SELECT aceptado_total_cent FROM pres_version WHERE id = NEW.version_id)))
BEGIN SELECT RAISE(ABORT, 'Esa cuota ya está facturada, o no es por lo aceptado'); END;
CREATE TRIGGER gestion_cuota_factura_sin_cambios BEFORE UPDATE ON gestion_cuota_factura
BEGIN SELECT RAISE(ABORT, 'Una factura emitida no se cambia'); END;
CREATE TRIGGER gestion_cuota_factura_sin_borrar BEFORE DELETE ON gestion_cuota_factura
BEGIN SELECT RAISE(ABORT, 'Una factura emitida no se borra'); END;

CREATE TABLE gestion_cuota_salto (
    version_id  INTEGER NOT NULL REFERENCES gestion_cuota(version_id),
    periodo     TEXT NOT NULL CHECK (periodo GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]'),
    motivo      TEXT NOT NULL CHECK (length(motivo) BETWEEN 3 AND 200),
    persona_id  INTEGER NOT NULL REFERENCES persona(id),
    momento     TEXT NOT NULL,
    anulado_en  TEXT,  -- se saltó por error: el periodo vuelve a salir preparado
    anulado_por INTEGER REFERENCES persona(id),
    CHECK ((anulado_en IS NULL) = (anulado_por IS NULL))
);
CREATE UNIQUE INDEX gestion_cuota_salto_uno ON gestion_cuota_salto (version_id, periodo) WHERE anulado_en IS NULL;
CREATE TRIGGER gestion_cuota_salto_libre BEFORE INSERT ON gestion_cuota_salto
WHEN EXISTS (SELECT 1 FROM gestion_cuota_factura c JOIN gestion_vigente v ON v.factura_id = c.factura_id
             WHERE c.version_id = NEW.version_id AND c.periodo = NEW.periodo)
     OR EXISTS (SELECT 1 FROM gestion_cuota_salto WHERE version_id = NEW.version_id AND periodo = NEW.periodo
                                                          AND anulado_en IS NULL)
BEGIN SELECT RAISE(ABORT, 'Esa cuota ya está facturada o ya se saltó'); END;
CREATE TRIGGER gestion_cuota_salto_sin_cambios BEFORE UPDATE ON gestion_cuota_salto
WHEN OLD.anulado_en IS NOT NULL OR NEW.anulado_en IS NULL OR NEW.version_id IS NOT OLD.version_id
     OR NEW.periodo IS NOT OLD.periodo OR NEW.motivo IS NOT OLD.motivo OR NEW.persona_id IS NOT OLD.persona_id
     OR NEW.momento IS NOT OLD.momento
BEGIN SELECT RAISE(ABORT, 'Una cuota saltada no cambia'); END;
CREATE TRIGGER gestion_cuota_salto_sin_borrar BEFORE DELETE ON gestion_cuota_salto
BEGIN SELECT RAISE(ABORT, 'Una cuota saltada no se borra'); END;

-- Lo que se cobra cada mes lleva muchas facturas del mismo presupuesto, una por periodo; lo demás, como hasta ahora.
DROP TRIGGER gestion_factura_una_vez;
CREATE TRIGGER gestion_factura_una_vez BEFORE INSERT ON gestion_factura
WHEN (SELECT rectifica_id FROM factura WHERE id = NEW.factura_id) IS NULL
     AND NOT EXISTS (SELECT 1 FROM gestion_cuota_factura WHERE factura_id = NEW.factura_id
                                                               AND version_id = NEW.version_id)
     AND (EXISTS (SELECT 1 FROM gestion_cuota WHERE version_id = NEW.version_id)
          OR (EXISTS (SELECT 1 FROM gestion_vigente WHERE version_id = NEW.version_id)
              AND (NOT EXISTS (SELECT 1 FROM gestion_parcial WHERE factura_id = NEW.factura_id)
                   OR EXISTS (SELECT 1 FROM gestion_vigente WHERE version_id = NEW.version_id AND clase IS NULL))))
BEGIN SELECT RAISE(ABORT, 'Ese presupuesto ya está facturado'); END;
