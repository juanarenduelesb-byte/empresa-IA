-- Migración 0049: Reformas, certificaciones a origen con su factura y sus cobros (R3, 15/12/2026; RE2, RE11 y RE12
-- de servicios/oficios/TERMINADO.md). Perfil `reformas` del programa de centros (D-051). Se aplica a todos los
-- centros, pero solo Reformas usa estas tablas.
--
-- 1. Certificación: lo ejecutado de cada partida del presupuesto aceptado hasta un día («a origen»), lo ya
--    certificado antes y lo de esta, con su factura completa en la serie de la caja (`factura`, migración 0005).
--    El tipo de IVA es el de la factura, con la propuesta de la Ley 37/1992, art. 91.Uno.2.10.º a la vista (como el
--    presupuesto, migración 0047); si la empresa elige otro, escribe por qué. Nada cambia ni se borra: una
--    certificación se anula rectificando su factura (y solo la última de la obra, para que «a origen» cuadre).
-- 2. Cobro de la factura de una certificación, con la forma de pago. Desde el 1/12/2026 el 10 % del
--    91.Uno.2.10.º a) exige cobrar con tarjeta, transferencia, cheque nominativo o ingreso en cuenta: un cobro de
--    otra forma (efectivo, o Bizum, que el artículo no nombra) en una factura al 10 % solo se apunta con el aviso
--    aceptado y queda marcado (`fuera_de_condicion`).
-- Las cantidades van en milésimas y los importes en céntimos, sin IVA, como en el presupuesto.

CREATE TABLE obra_certificacion (
    id                  INTEGER PRIMARY KEY,
    obra_id             INTEGER NOT NULL REFERENCES obra(id),
    presupuesto_id      INTEGER NOT NULL REFERENCES obra_presupuesto(id),
    numero              INTEGER NOT NULL CHECK (numero >= 1),
    factura_id          INTEGER NOT NULL UNIQUE REFERENCES factura(id),
    -- RD 1619/2012, art. 6.1.i: fecha de las operaciones si no es la de la factura (el periodo certificado).
    periodo_desde       TEXT NOT NULL CHECK (periodo_desde GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]'),
    periodo_hasta       TEXT NOT NULL CHECK (periodo_hasta GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]'),
    origen_cent         INTEGER NOT NULL CHECK (origen_cent >= 0),
    anterior_cent       INTEGER NOT NULL CHECK (anterior_cent >= 0),
    base_cent           INTEGER NOT NULL CHECK (base_cent > 0),
    tipo_iva_bp         INTEGER NOT NULL CHECK (tipo_iva_bp IN (1000, 2100)),
    cuota_cent          INTEGER NOT NULL CHECK (cuota_cent >= 0),
    total_cent          INTEGER NOT NULL,
    iva_propuesto_bp    INTEGER NOT NULL CHECK (iva_propuesto_bp IN (1000, 2100)),
    iva_motivo          TEXT CHECK (iva_motivo IS NULL OR length(iva_motivo) BETWEEN 5 AND 300),
    requisitos          TEXT NOT NULL,
    material_cent       INTEGER NOT NULL CHECK (material_cent >= 0),
    documento           TEXT NOT NULL,
    documento_sha256    TEXT NOT NULL CHECK (length(documento_sha256) = 64),
    persona_id          INTEGER NOT NULL REFERENCES persona(id),
    creado              TEXT NOT NULL,
    UNIQUE (obra_id, numero),
    CHECK (periodo_desde <= periodo_hasta),
    CHECK (origen_cent = anterior_cent + base_cent),
    CHECK (total_cent = base_cent + cuota_cent),
    CHECK (tipo_iva_bp = iva_propuesto_bp OR iva_motivo IS NOT NULL)
);
CREATE INDEX obra_certificacion_obra ON obra_certificacion (obra_id, numero);
-- La factura de la certificación es completa, del mismo cliente y por la misma base, cuota y tipo.
CREATE TRIGGER obra_certificacion_de_factura BEFORE INSERT ON obra_certificacion
WHEN NOT EXISTS (SELECT 1 FROM factura f JOIN obra o ON o.id = NEW.obra_id
                 WHERE f.id = NEW.factura_id AND f.tipo = 'completa' AND f.cliente_id = o.cliente_id
                   AND f.base_cent = NEW.base_cent AND f.cuota_cent = NEW.cuota_cent
                   AND f.tipo_iva_bp = NEW.tipo_iva_bp AND f.exento_cent = 0)
BEGIN SELECT RAISE(ABORT, 'La factura de la certificación no cuadra con ella'); END;
CREATE TRIGGER obra_certificacion_del_aceptado BEFORE INSERT ON obra_certificacion
WHEN NOT EXISTS (SELECT 1 FROM obra_presupuesto WHERE id = NEW.presupuesto_id AND obra_id = NEW.obra_id
                 AND estado = 'aceptado')
BEGIN SELECT RAISE(ABORT, 'Se certifica sobre el presupuesto aceptado de la obra'); END;
CREATE TRIGGER obra_certificacion_sin_cambios BEFORE UPDATE ON obra_certificacion
BEGIN SELECT RAISE(ABORT, 'Una certificación emitida no cambia: se rectifica su factura'); END;
CREATE TRIGGER obra_certificacion_sin_borrar BEFORE DELETE ON obra_certificacion
BEGIN SELECT RAISE(ABORT, 'Una certificación emitida no se borra: se rectifica su factura'); END;

CREATE TABLE obra_certificacion_linea (
    id                  INTEGER PRIMARY KEY,
    certificacion_id    INTEGER NOT NULL REFERENCES obra_certificacion(id),
    linea_id            INTEGER NOT NULL REFERENCES obra_presupuesto_linea(id),
    numero              TEXT NOT NULL,
    codigo              TEXT,
    descripcion         TEXT NOT NULL,
    unidad              TEXT NOT NULL,
    precio_cent         INTEGER NOT NULL CHECK (precio_cent >= 0),
    material_cent       INTEGER CHECK (material_cent IS NULL OR material_cent >= 0),
    presupuestado_mil   INTEGER NOT NULL CHECK (presupuestado_mil > 0),
    origen_mil          INTEGER NOT NULL CHECK (origen_mil >= 0),
    anterior_mil        INTEGER NOT NULL CHECK (anterior_mil >= 0),
    origen_cent         INTEGER NOT NULL CHECK (origen_cent >= 0),
    anterior_cent       INTEGER NOT NULL CHECK (anterior_cent >= 0),
    importe_cent        INTEGER NOT NULL,
    UNIQUE (certificacion_id, linea_id),
    -- Lo de esta certificación es lo de a origen menos lo anterior; nunca más de lo presupuestado ni hacia atrás.
    CHECK (origen_mil <= presupuestado_mil AND anterior_mil <= origen_mil),
    CHECK (importe_cent = origen_cent - anterior_cent)
);
CREATE INDEX obra_certificacion_linea_cert ON obra_certificacion_linea (certificacion_id);
CREATE TRIGGER obra_certificacion_linea_sin_cambios BEFORE UPDATE ON obra_certificacion_linea
BEGIN SELECT RAISE(ABORT, 'Una certificación emitida no cambia: se rectifica su factura'); END;
CREATE TRIGGER obra_certificacion_linea_sin_borrar BEFORE DELETE ON obra_certificacion_linea
BEGIN SELECT RAISE(ABORT, 'Una certificación emitida no se borra: se rectifica su factura'); END;

CREATE TABLE obra_cobro (
    id                  INTEGER PRIMARY KEY,
    factura_id          INTEGER NOT NULL REFERENCES obra_certificacion(factura_id),
    -- «transferencia» es también el ingreso en cuenta; «cheque», el cheque nominativo (art. 91.Uno.2.10.º a).
    forma               TEXT NOT NULL CHECK (forma IN ('efectivo', 'tarjeta', 'bizum', 'transferencia', 'cheque')),
    importe_cent        INTEGER NOT NULL CHECK (importe_cent > 0),
    -- 1: factura al 10 % cobrada de una forma que el art. 91.Uno.2.10.º a) no nombra, con el aviso aceptado.
    fuera_de_condicion  INTEGER NOT NULL DEFAULT 0 CHECK (fuera_de_condicion IN (0, 1)),
    persona_id          INTEGER NOT NULL REFERENCES persona(id),
    momento             TEXT NOT NULL,
    nota                TEXT CHECK (nota IS NULL OR length(nota) BETWEEN 1 AND 200),
    CHECK (fuera_de_condicion = 0 OR forma IN ('efectivo', 'bizum'))
);
CREATE INDEX obra_cobro_factura ON obra_cobro (factura_id);
CREATE INDEX obra_cobro_dia ON obra_cobro (substr(momento, 1, 10));
CREATE TRIGGER obra_cobro_vigente BEFORE INSERT ON obra_cobro
WHEN EXISTS (SELECT 1 FROM factura WHERE rectifica_id = NEW.factura_id)
BEGIN SELECT RAISE(ABORT, 'Una factura rectificada no se cobra'); END;
CREATE TRIGGER obra_cobro_no_pasa BEFORE INSERT ON obra_cobro
WHEN NEW.importe_cent + IFNULL((SELECT SUM(importe_cent) FROM obra_cobro WHERE factura_id = NEW.factura_id), 0)
     > (SELECT total_cent FROM factura WHERE id = NEW.factura_id)
BEGIN SELECT RAISE(ABORT, 'No se cobra más de lo que falta por cobrar de la factura'); END;
-- Al 10 %, efectivo o Bizum solo con el aviso aceptado (queda marcado).
CREATE TRIGGER obra_cobro_condicion_del_10 BEFORE INSERT ON obra_cobro
WHEN NEW.forma IN ('efectivo', 'bizum') AND NEW.fuera_de_condicion = 0
     AND (SELECT tipo_iva_bp FROM factura WHERE id = NEW.factura_id) = 1000
BEGIN SELECT RAISE(ABORT, 'Al 10 % no se cobra en efectivo ni por Bizum sin el aviso aceptado'); END;
CREATE TRIGGER obra_cobro_sin_cambios BEFORE UPDATE ON obra_cobro
BEGIN SELECT RAISE(ABORT, 'Un cobro apuntado no cambia'); END;
CREATE TRIGGER obra_cobro_sin_borrar BEFORE DELETE ON obra_cobro
BEGIN SELECT RAISE(ABORT, 'Un cobro apuntado no se borra'); END;
