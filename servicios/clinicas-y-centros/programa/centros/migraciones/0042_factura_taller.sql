-- Migración 0042: Taller, la factura de la orden (T11, 14/12/2026; TA12 de TERMINADO.md, y el 16.6 de TA9).
-- RD 1457/1986, arts. 9.1, 9.5, 15.1 y 16.6 (texto consolidado del BOE, última modificación 20/06/2020, leído el
-- 13/12/2026; copia literal en `servicios/oficios/taller/normativa.md`). Se aplica a todos los centros, pero solo el
-- taller usa estas tablas: en los demás se quedan vacías.
--
-- - Procedencia de una pieza (`pieza_procedencia`, art. 9.1): una pieza que no es nueva y específica del modelo solo
--   se monta «previa conformidad escrita del cliente». Se apunta qué es (reacondicionada, 9.1.a; usada reconstruida
--   por un taller especialista, 9.1.b; usada o no específica, 9.1.c), la procedencia y la garantía (9.1.a), el motivo
--   en el 9.1.c, y el documento con la responsabilidad por escrito del taller (9.1.b y 9.1.c), firmado por el cliente.
--   Sin fila, la pieza es nueva. Se apunta antes de facturar y de entregar; no cambia ni se borra.
-- - Factura del taller (`orden_factura`): la factura de la caja (serie y numeración de N13, `facturacion.py`) con lo
--   que pide el RD además: el desglose de piezas, horas y otros cargos va en sus líneas (15.1), y aquí quedan la
--   firma del taller («firmada y sellada», 15.1), qué se hizo con las piezas sustituidas (9.5: entregadas, o el
--   cliente no las quiere y quién lo dijo), y el documento con su huella, que lleva el texto de cada avería oculta no
--   aceptada (16.6) y de cada pieza que no es nueva (9.1). No cambia ni se borra: se rectifica como cualquier factura.

CREATE TABLE pieza_procedencia (
    trabajo_id          INTEGER PRIMARY KEY REFERENCES orden_trabajo(id),
    procedencia         TEXT NOT NULL CHECK (procedencia IN ('reacondicionada', 'reconstruida', 'usada', 'no_especifica')),
    motivo              TEXT CHECK (motivo IS NULL OR motivo IN ('urgencia', 'descatalogada', 'otra')),
    afecta_seguridad    INTEGER NOT NULL CHECK (afecta_seguridad IN (0, 1)),   -- frenado, suspensión o dirección
    origen              TEXT NOT NULL CHECK (length(origen) BETWEEN 3 AND 300),
    garantia            TEXT CHECK (garantia IS NULL OR length(garantia) BETWEEN 3 AND 300),
    registro_especial   TEXT CHECK (registro_especial IS NULL OR length(registro_especial) BETWEEN 1 AND 60),
    firmante_nombre     TEXT NOT NULL CHECK (length(firmante_nombre) BETWEEN 2 AND 120),
    documento           TEXT NOT NULL,
    documento_sha256    TEXT NOT NULL CHECK (length(documento_sha256) = 64),
    firma_png           BLOB NOT NULL,
    firma_sha256        TEXT NOT NULL CHECK (length(firma_sha256) = 64),
    persona_id          INTEGER NOT NULL REFERENCES persona(id),
    creado              TEXT NOT NULL,
    -- 9.1.c: el motivo es uno de los tres casos; en los demás no hay motivo.
    CHECK ((procedencia IN ('usada', 'no_especifica')) = (motivo IS NOT NULL)),
    -- 9.1.a: «información de la procedencia [...] y de la garantía de los mismos».
    CHECK (procedencia != 'reacondicionada' OR garantia IS NOT NULL),
    -- 9.1.c, tercer caso: «siempre y cuando no afecte a elementos activos o conjuntos de los sistemas de frenado,
    -- suspensión y dirección del vehículo».
    CHECK (NOT (motivo = 'otra' AND afecta_seguridad = 1))
);
CREATE TRIGGER pieza_procedencia_de_pieza BEFORE INSERT ON pieza_procedencia
WHEN NOT EXISTS (SELECT 1 FROM orden_trabajo WHERE id = NEW.trabajo_id AND tipo = 'pieza' AND estado != 'rechazado')
     OR EXISTS (SELECT 1 FROM orden_entrega e JOIN orden_trabajo t ON t.orden_id = e.orden_id
                WHERE t.id = NEW.trabajo_id)
BEGIN SELECT RAISE(ABORT, 'La conformidad para una pieza que no es nueva se apunta en una pieza de la orden y antes de entregar el coche (RD 1457/1986, art. 9.1)'); END;
CREATE TRIGGER pieza_procedencia_sin_cambios BEFORE UPDATE ON pieza_procedencia
BEGIN SELECT RAISE(ABORT, 'La conformidad firmada para una pieza no cambia'); END;
CREATE TRIGGER pieza_procedencia_sin_borrar BEFORE DELETE ON pieza_procedencia
BEGIN SELECT RAISE(ABORT, 'La conformidad firmada para una pieza no se borra'); END;

CREATE TABLE orden_factura (
    factura_id          INTEGER PRIMARY KEY REFERENCES factura(id),
    orden_id            INTEGER NOT NULL REFERENCES orden(id),
    piezas_sustituidas  TEXT NOT NULL CHECK (piezas_sustituidas IN ('entregadas', 'no_las_quiere', 'no_hay')),
    piezas_quien        TEXT CHECK (piezas_quien IS NULL OR length(piezas_quien) BETWEEN 2 AND 120),
    notas               TEXT NOT NULL,          -- JSON: los textos del 16.6 y del 9.1 que van en la factura
    documento           TEXT NOT NULL,
    documento_sha256    TEXT NOT NULL CHECK (length(documento_sha256) = 64),
    firma_taller_png    BLOB NOT NULL,
    firma_taller_sha256 TEXT NOT NULL CHECK (length(firma_taller_sha256) = 64),
    persona_id          INTEGER NOT NULL REFERENCES persona(id),
    creado              TEXT NOT NULL,
    -- 9.5: «salvo manifestación expresa de éste»: quién dijo que no las quiere.
    CHECK ((piezas_sustituidas = 'no_las_quiere') = (piezas_quien IS NOT NULL))
);
CREATE INDEX orden_factura_orden ON orden_factura (orden_id, factura_id);
CREATE TRIGGER orden_factura_de_factura BEFORE INSERT ON orden_factura
WHEN NOT EXISTS (SELECT 1 FROM factura WHERE id = NEW.factura_id AND tipo != 'rectificativa')
BEGIN SELECT RAISE(ABORT, 'La factura del taller es una factura emitida, no una rectificativa'); END;
CREATE TRIGGER orden_factura_sin_cambios BEFORE UPDATE ON orden_factura
BEGIN SELECT RAISE(ABORT, 'Una factura emitida no se modifica: se rectifica'); END;
CREATE TRIGGER orden_factura_sin_borrar BEFORE DELETE ON orden_factura
BEGIN SELECT RAISE(ABORT, 'Una factura emitida no se borra: se rectifica'); END;
