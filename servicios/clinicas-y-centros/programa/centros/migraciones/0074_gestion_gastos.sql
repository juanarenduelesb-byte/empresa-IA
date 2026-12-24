-- Migración 0074: los gastos de un autónomo (GT2, 24/12/2026; GE8 de servicios/empresas-y-autonomos/TERMINADO.md; D-062,
-- propuesta). Solo la usa el perfil `gestion`. Los proveedores son los de la migración 0039.
--
-- Lleva lo que pide el libro de gastos (Orden HAC/773/2019, art. 3.1): número de la factura, fecha de expedición y de
-- operación, nombre y NIF del proveedor, base, tipo y cuota (varios tipos en la misma factura) y retención. Y el número
-- de recepción del libro de facturas recibidas (RD 1624/1992, art. 64.1).
-- Un gasto no cambia: corregirlo apunta otro, con el mismo número de recepción, y deja el primero anulado con su motivo.
CREATE TABLE gestion_gasto (
    id                  INTEGER PRIMARY KEY,
    recepcion           TEXT NOT NULL CHECK (recepcion GLOB 'G[0-9][0-9][0-9][0-9]-[0-9]*'),
    proveedor_id        INTEGER NOT NULL REFERENCES proveedor(id),
    proveedor_nombre    TEXT NOT NULL,  -- como estaban al apuntarlo
    proveedor_nif       TEXT,
    numero              TEXT CHECK (numero IS NULL OR length(numero) BETWEEN 1 AND 40),
    fecha               TEXT NOT NULL CHECK (fecha GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]'),
    fecha_operacion     TEXT CHECK (fecha_operacion IS NULL
                                    OR fecha_operacion GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]'),
    categoria           TEXT NOT NULL,
    concepto            TEXT CHECK (concepto IS NULL OR length(concepto) BETWEEN 1 AND 200),
    base_cent           INTEGER NOT NULL CHECK (base_cent >= 0),
    cuota_cent          INTEGER NOT NULL CHECK (cuota_cent >= 0),
    total_cent          INTEGER NOT NULL CHECK (total_cent > 0),
    retencion_bp        INTEGER NOT NULL DEFAULT 0 CHECK (retencion_bp BETWEEN 0 AND 5000),
    retencion_cent      INTEGER NOT NULL DEFAULT 0 CHECK (retencion_cent BETWEEN 0 AND base_cent),
    vencimiento         TEXT NOT NULL CHECK (vencimiento GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]'),
    adjunto_sha256      TEXT CHECK (adjunto_sha256 IS NULL OR length(adjunto_sha256) = 64),
    adjunto_mime        TEXT,
    persona_id          INTEGER NOT NULL REFERENCES persona(id),
    momento             TEXT NOT NULL,
    corrige_id          INTEGER UNIQUE REFERENCES gestion_gasto(id),
    anulado_en          TEXT,
    anulado_por         INTEGER REFERENCES persona(id),
    motivo              TEXT CHECK (motivo IS NULL OR length(motivo) BETWEEN 1 AND 200),
    CHECK (total_cent = base_cent + cuota_cent),
    CHECK ((anulado_en IS NULL) = (motivo IS NULL) AND (anulado_en IS NULL) = (anulado_por IS NULL)),
    CHECK ((adjunto_sha256 IS NULL) = (adjunto_mime IS NULL))
);
CREATE UNIQUE INDEX gestion_gasto_recepcion ON gestion_gasto (recepcion) WHERE anulado_en IS NULL;
CREATE INDEX gestion_gasto_fecha ON gestion_gasto (fecha);
CREATE TRIGGER gestion_gasto_sin_cambios BEFORE UPDATE ON gestion_gasto
WHEN OLD.anulado_en IS NOT NULL OR NEW.anulado_en IS NULL OR NEW.id IS NOT OLD.id
     OR NEW.recepcion IS NOT OLD.recepcion OR NEW.proveedor_id IS NOT OLD.proveedor_id
     OR NEW.proveedor_nombre IS NOT OLD.proveedor_nombre OR NEW.proveedor_nif IS NOT OLD.proveedor_nif
     OR NEW.numero IS NOT OLD.numero OR NEW.fecha IS NOT OLD.fecha OR NEW.fecha_operacion IS NOT OLD.fecha_operacion
     OR NEW.categoria IS NOT OLD.categoria OR NEW.concepto IS NOT OLD.concepto OR NEW.base_cent IS NOT OLD.base_cent
     OR NEW.cuota_cent IS NOT OLD.cuota_cent OR NEW.total_cent IS NOT OLD.total_cent
     OR NEW.retencion_bp IS NOT OLD.retencion_bp OR NEW.retencion_cent IS NOT OLD.retencion_cent
     OR NEW.vencimiento IS NOT OLD.vencimiento OR NEW.adjunto_sha256 IS NOT OLD.adjunto_sha256
     OR NEW.adjunto_mime IS NOT OLD.adjunto_mime OR NEW.persona_id IS NOT OLD.persona_id
     OR NEW.momento IS NOT OLD.momento OR NEW.corrige_id IS NOT OLD.corrige_id
BEGIN SELECT RAISE(ABORT, 'Un gasto apuntado no cambia: se corrige o se anula con su motivo'); END;
CREATE TRIGGER gestion_gasto_sin_borrar BEFORE DELETE ON gestion_gasto
BEGIN SELECT RAISE(ABORT, 'Un gasto no se borra: se anula con su motivo'); END;

CREATE TABLE gestion_gasto_iva (
    gasto_id    INTEGER NOT NULL REFERENCES gestion_gasto(id),
    tipo_bp     INTEGER NOT NULL CHECK (tipo_bp IN (0, 400, 1000, 2100)),
    base_cent   INTEGER NOT NULL CHECK (base_cent > 0),
    cuota_cent  INTEGER NOT NULL CHECK (cuota_cent >= 0 AND (tipo_bp <> 0 OR cuota_cent = 0)),
    PRIMARY KEY (gasto_id, tipo_bp)
);
CREATE TRIGGER gestion_gasto_iva_al_apuntar BEFORE INSERT ON gestion_gasto_iva
WHEN (SELECT anulado_en IS NOT NULL
             OR base_cent < NEW.base_cent + (SELECT IFNULL(SUM(base_cent), 0) FROM gestion_gasto_iva
                                             WHERE gasto_id = NEW.gasto_id)
             OR cuota_cent < NEW.cuota_cent + (SELECT IFNULL(SUM(cuota_cent), 0) FROM gestion_gasto_iva
                                               WHERE gasto_id = NEW.gasto_id)
      FROM gestion_gasto WHERE id = NEW.gasto_id) IS NOT 0
BEGIN SELECT RAISE(ABORT, 'El desglose de IVA no cuadra con el gasto'); END;
CREATE TRIGGER gestion_gasto_iva_sin_cambios BEFORE UPDATE ON gestion_gasto_iva
BEGIN SELECT RAISE(ABORT, 'Un gasto apuntado no cambia'); END;
CREATE TRIGGER gestion_gasto_iva_sin_borrar BEFORE DELETE ON gestion_gasto_iva
BEGIN SELECT RAISE(ABORT, 'Un gasto apuntado no se borra'); END;
