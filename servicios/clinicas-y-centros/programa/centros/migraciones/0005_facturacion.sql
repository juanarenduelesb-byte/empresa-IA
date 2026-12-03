-- Migración 0005: facturación (C5, 03/12/2026).
-- Series, factura simplificada (ticket) y completa, rectificativa, exención por servicio y registro de
-- facturación preparado para VERI*FACTU. Las facturas no se cambian ni se borran: se rectifican.

-- Configuración fiscal del centro. VERI*FACTU no se puede activar con esta versión del programa: no se ha
-- implementado el formato oficial de la AEAT (ver `verifactu.py`); activarlo pedirá otra migración.
CREATE TABLE facturacion_config (
    id                  INTEGER PRIMARY KEY CHECK (id = 1),
    tipo_iva_bp         INTEGER NOT NULL DEFAULT 2100 CHECK (tipo_iva_bp BETWEEN 0 AND 10000),
    texto_exencion      TEXT NOT NULL DEFAULT 'Operación exenta de IVA (art. 20 de la Ley 37/1992; el centro confirma el apartado con su asesor fiscal).',
    verifactu_activo    INTEGER NOT NULL DEFAULT 0 CHECK (verifactu_activo = 0)
);
INSERT INTO facturacion_config (id) VALUES (1);

-- Series. Cada serie numera por año sin huecos: T2027-00001, T2027-00002...
CREATE TABLE serie (
    codigo          TEXT PRIMARY KEY CHECK (codigo GLOB '[A-Z]*' AND length(codigo) BETWEEN 1 AND 4),
    tipo            TEXT NOT NULL CHECK (tipo IN ('simplificada', 'completa', 'rectificativa')),
    descripcion     TEXT NOT NULL,
    activa          INTEGER NOT NULL DEFAULT 1 CHECK (activa IN (0, 1))
);
INSERT INTO serie (codigo, tipo, descripcion) VALUES
    ('T', 'simplificada', 'Factura simplificada (ticket)'),
    ('F', 'completa', 'Factura completa'),
    ('R', 'rectificativa', 'Factura rectificativa');

CREATE TABLE factura (
    id                      INTEGER PRIMARY KEY,
    serie                   TEXT NOT NULL REFERENCES serie(codigo),
    anio                    INTEGER NOT NULL,
    numero                  INTEGER NOT NULL CHECK (numero > 0),
    codigo                  TEXT NOT NULL UNIQUE,
    tipo                    TEXT NOT NULL CHECK (tipo IN ('simplificada', 'completa', 'rectificativa')),
    fecha                   TEXT NOT NULL,
    ticket_id               INTEGER REFERENCES ticket(id),
    rectifica_id            INTEGER REFERENCES factura(id),
    motivo                  TEXT,
    emisor_nombre           TEXT NOT NULL,
    emisor_nif              TEXT NOT NULL,
    emisor_direccion        TEXT,
    cliente_id              INTEGER REFERENCES cliente(id),
    destinatario_nombre     TEXT,
    destinatario_nif        TEXT,
    destinatario_direccion  TEXT,
    tipo_iva_bp             INTEGER NOT NULL,
    base_cent               INTEGER NOT NULL,
    cuota_cent              INTEGER NOT NULL,
    exento_cent             INTEGER NOT NULL,
    total_cent              INTEGER NOT NULL,
    emitida_por             INTEGER NOT NULL REFERENCES persona(id),
    emitida_en              TEXT NOT NULL,
    UNIQUE (serie, anio, numero),
    CHECK (base_cent + cuota_cent + exento_cent = total_cent),
    CHECK ((tipo = 'rectificativa') = (rectifica_id IS NOT NULL)),
    CHECK (tipo <> 'completa' OR (destinatario_nombre IS NOT NULL AND destinatario_nif IS NOT NULL
                                  AND destinatario_direccion IS NOT NULL))
);
CREATE INDEX factura_fecha ON factura (fecha);
CREATE INDEX factura_ticket ON factura (ticket_id);
CREATE UNIQUE INDEX factura_una_rectificativa ON factura (rectifica_id) WHERE rectifica_id IS NOT NULL;

CREATE TABLE linea_factura (
    id                  INTEGER PRIMARY KEY,
    factura_id          INTEGER NOT NULL REFERENCES factura(id),
    descripcion         TEXT NOT NULL,
    cantidad            INTEGER NOT NULL,
    precio_unit_cent    INTEGER NOT NULL,
    total_cent          INTEGER NOT NULL,
    exento_iva          INTEGER NOT NULL CHECK (exento_iva IN (0, 1))
);

CREATE TRIGGER factura_sin_cambios BEFORE UPDATE ON factura
BEGIN SELECT RAISE(ABORT, 'Una factura emitida no se modifica: se rectifica'); END;
CREATE TRIGGER factura_sin_borrar BEFORE DELETE ON factura
BEGIN SELECT RAISE(ABORT, 'Una factura emitida no se borra: se rectifica'); END;
CREATE TRIGGER linea_factura_sin_cambios BEFORE UPDATE ON linea_factura
BEGIN SELECT RAISE(ABORT, 'Una factura emitida no se modifica: se rectifica'); END;
CREATE TRIGGER linea_factura_sin_borrar BEFORE DELETE ON linea_factura
BEGIN SELECT RAISE(ABORT, 'Una factura emitida no se borra: se rectifica'); END;

-- Registro de facturación para VERI*FACTU (huella encadenada). Vacío mientras no se implemente el formato
-- oficial: la tabla está para que activarlo no cambie el resto del programa.
CREATE TABLE registro_facturacion (
    id                  INTEGER PRIMARY KEY,
    factura_id          INTEGER NOT NULL REFERENCES factura(id),
    tipo                TEXT NOT NULL CHECK (tipo IN ('alta', 'anulacion')),
    huella              TEXT NOT NULL,
    huella_anterior     TEXT,
    generado            TEXT NOT NULL
);
CREATE TRIGGER registro_facturacion_sin_cambios BEFORE UPDATE ON registro_facturacion
BEGIN SELECT RAISE(ABORT, 'El registro de facturación no se modifica'); END;
CREATE TRIGGER registro_facturacion_sin_borrar BEFORE DELETE ON registro_facturacion
BEGIN SELECT RAISE(ABORT, 'El registro de facturación no se borra'); END;
