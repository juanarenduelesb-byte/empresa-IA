-- Migración 0073: Gestión para autónomos (GT1, 24/12/2026; GE1, GE6 y GE7 de
-- servicios/empresas-y-autonomos/TERMINADO.md; D-062, propuesta). Se aplica a todos los centros, pero hoy solo el perfil
-- `gestion` (preparado, sin activar) escribe en estas tablas.
--
-- 1. `factura_iva`: base, tipo y cuota de cada tipo cuando una factura lleva varios (RD 1619/2012, art. 6.2.c). La
--    factura de un solo tipo se guarda como siempre, en `factura`. Si lleva varios, `factura.tipo_iva_bp` es 0 y el
--    desglose está aquí. Quien lo lea usa `facturacion.tipos_iva`, que sabe de las dos formas.
-- 2. `gestion_factura`: lo que la factura común no guarda de una hecha desde un presupuesto aceptado (de qué versión sale,
--    retención, fecha del trabajo, vencimiento, texto exacto y huella). Las líneas no se copian: son las del presupuesto
--    aceptado, que ya no cambian.
CREATE TABLE factura_iva (
    factura_id  INTEGER NOT NULL REFERENCES factura(id),
    tipo_bp     INTEGER NOT NULL CHECK (tipo_bp IN (400, 1000, 2100)),
    base_cent   INTEGER NOT NULL CHECK (base_cent <> 0),
    cuota_cent  INTEGER NOT NULL,
    PRIMARY KEY (factura_id, tipo_bp)
);
CREATE TRIGGER factura_iva_al_emitir BEFORE INSERT ON factura_iva
WHEN (SELECT tipo_iva_bp <> 0 OR inversion_sp <> 0 OR rebu <> 0
             OR ABS(base_cent) < ABS(NEW.base_cent + (SELECT IFNULL(SUM(base_cent), 0) FROM factura_iva
                                                      WHERE factura_id = NEW.factura_id))
             OR ABS(cuota_cent) < ABS(NEW.cuota_cent + (SELECT IFNULL(SUM(cuota_cent), 0) FROM factura_iva
                                                        WHERE factura_id = NEW.factura_id))
      FROM factura WHERE id = NEW.factura_id) IS NOT 0
BEGIN SELECT RAISE(ABORT, 'El desglose de IVA no cuadra con la factura'); END;
CREATE TRIGGER factura_iva_sin_cambios BEFORE UPDATE ON factura_iva
BEGIN SELECT RAISE(ABORT, 'Una factura emitida no se cambia'); END;
CREATE TRIGGER factura_iva_sin_borrar BEFORE DELETE ON factura_iva
BEGIN SELECT RAISE(ABORT, 'Una factura emitida no se borra'); END;

CREATE TABLE gestion_factura (
    factura_id          INTEGER PRIMARY KEY REFERENCES factura(id),
    version_id          INTEGER NOT NULL REFERENCES pres_version(id),
    -- RD 439/2007, art. 95.1 (15 y 7 %) y 95.6 (1 %, módulos). No cambia el total: cambia lo que se cobra.
    retencion_bp        INTEGER NOT NULL CHECK (retencion_bp IN (0, 100, 700, 1500)),
    retencion_cent      INTEGER NOT NULL,
    fecha_operacion     TEXT NOT NULL CHECK (fecha_operacion GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]'),
    vencimiento         TEXT CHECK (vencimiento IS NULL
                                    OR vencimiento GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]'),
    datos               TEXT NOT NULL,  -- JSON: lo que dice el documento
    documento           TEXT NOT NULL,
    documento_sha256    TEXT NOT NULL CHECK (length(documento_sha256) = 64),
    CHECK (retencion_bp <> 0 OR retencion_cent = 0)
);
CREATE INDEX gestion_factura_version ON gestion_factura (version_id);
CREATE TRIGGER gestion_factura_presupuesto_aceptado BEFORE INSERT ON gestion_factura
WHEN (SELECT estado FROM pres_version WHERE id = NEW.version_id) IS NOT 'aceptado'
     OR EXISTS (SELECT 1 FROM pres_anulacion WHERE version_id = NEW.version_id)
BEGIN SELECT RAISE(ABORT, 'Solo se factura un presupuesto aceptado y sin anular'); END;
CREATE TRIGGER gestion_factura_una_vez BEFORE INSERT ON gestion_factura
WHEN (SELECT rectifica_id FROM factura WHERE id = NEW.factura_id) IS NULL
     AND EXISTS (SELECT 1 FROM gestion_factura g JOIN factura f ON f.id = g.factura_id
                 WHERE g.version_id = NEW.version_id AND f.rectifica_id IS NULL
                       AND NOT EXISTS (SELECT 1 FROM factura r WHERE r.rectifica_id = f.id))
BEGIN SELECT RAISE(ABORT, 'Ese presupuesto ya está facturado'); END;
CREATE TRIGGER gestion_factura_sin_cambios BEFORE UPDATE ON gestion_factura
BEGIN SELECT RAISE(ABORT, 'Una factura emitida no se cambia'); END;
CREATE TRIGGER gestion_factura_sin_borrar BEFORE DELETE ON gestion_factura
BEGIN SELECT RAISE(ABORT, 'Una factura emitida no se borra'); END;
-- Lo facturado no se anula por detrás: primero la rectificativa.
CREATE TRIGGER pres_anulacion_sin_factura BEFORE INSERT ON pres_anulacion
WHEN EXISTS (SELECT 1 FROM gestion_factura g JOIN factura f ON f.id = g.factura_id
             WHERE g.version_id = NEW.version_id AND f.rectifica_id IS NULL
                   AND NOT EXISTS (SELECT 1 FROM factura r WHERE r.rectifica_id = f.id))
BEGIN SELECT RAISE(ABORT, 'Ese presupuesto está facturado: rectifica antes la factura'); END;
