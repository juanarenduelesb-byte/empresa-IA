-- Migración 0003: módulos de Peluquería y Estética (C3, 03/12/2026).
-- Fórmula de color, comisiones, movimientos de stock, archivos de la ficha (fotos antes y después),
-- consentimientos firmados en la tablet y avisos con interruptor. Todo con datos inventados en pruebas.

-- Comisiones: el porcentaje (en puntos básicos) de la persona en el momento de cobrar, para que un cambio
-- de porcentaje no reescriba lo ya cobrado. Las líneas anteriores toman el porcentaje que tenían sus personas.
ALTER TABLE linea_ticket ADD COLUMN comision_bp INTEGER
    CHECK (comision_bp IS NULL OR comision_bp BETWEEN 0 AND 10000);
UPDATE linea_ticket SET comision_bp = (
    SELECT CASE WHEN linea_ticket.tipo = 'producto' THEN p.comision_productos_bp ELSE p.comision_servicios_bp END
    FROM persona p WHERE p.id = linea_ticket.persona_id
) WHERE persona_id IS NOT NULL;

-- Fórmula de color de cada visita (peluquería).
CREATE TABLE formula_color (
    id              INTEGER PRIMARY KEY,
    cliente_id      INTEGER NOT NULL REFERENCES cliente(id),
    cita_id         INTEGER REFERENCES cita(id),
    persona_id      INTEGER NOT NULL REFERENCES persona(id),
    fecha           TEXT NOT NULL,
    zona            TEXT,
    marca           TEXT NOT NULL,
    tono            TEXT NOT NULL,
    oxidante        TEXT,
    proporcion      TEXT,
    tiempo_min      INTEGER CHECK (tiempo_min IS NULL OR tiempo_min BETWEEN 1 AND 240),
    resultado       TEXT,
    creado          TEXT NOT NULL
);
CREATE INDEX formula_color_cliente ON formula_color (cliente_id, fecha);

-- Cada entrada, venta o ajuste de stock. Solo se añade.
CREATE TABLE movimiento_stock (
    id              INTEGER PRIMARY KEY,
    producto_id     INTEGER NOT NULL REFERENCES producto(id),
    cantidad        INTEGER NOT NULL CHECK (cantidad != 0),
    motivo          TEXT NOT NULL CHECK (motivo IN ('entrada', 'venta', 'ajuste')),
    stock_despues   INTEGER NOT NULL CHECK (stock_despues >= 0),
    persona_id      INTEGER NOT NULL REFERENCES persona(id),
    ticket_id       INTEGER REFERENCES ticket(id),
    nota            TEXT,
    momento         TEXT NOT NULL
);
CREATE INDEX movimiento_stock_producto ON movimiento_stock (producto_id, id);
CREATE TRIGGER movimiento_stock_sin_cambios BEFORE UPDATE ON movimiento_stock
BEGIN SELECT RAISE(ABORT, 'Los movimientos de stock no se modifican'); END;
CREATE TRIGGER movimiento_stock_sin_borrar BEFORE DELETE ON movimiento_stock
BEGIN SELECT RAISE(ABORT, 'Los movimientos de stock no se borran'); END;

-- Archivos de la ficha (fotos antes y después, documentos). El contenido va en una carpeta junto a la base,
-- con el nombre de su huella SHA-256; aquí solo la referencia.
CREATE TABLE archivo_cliente (
    id              INTEGER PRIMARY KEY,
    cliente_id      INTEGER NOT NULL REFERENCES cliente(id),
    tipo            TEXT NOT NULL CHECK (tipo IN ('foto_antes', 'foto_despues', 'documento')),
    zona            TEXT,
    cita_id         INTEGER REFERENCES cita(id),
    sha256          TEXT NOT NULL CHECK (length(sha256) = 64),
    mime            TEXT NOT NULL,
    tamano          INTEGER NOT NULL CHECK (tamano > 0),
    nota            TEXT,
    persona_id      INTEGER NOT NULL REFERENCES persona(id),
    momento         TEXT NOT NULL
);
CREATE INDEX archivo_cliente_cliente ON archivo_cliente (cliente_id, momento);

-- Consentimientos firmados en la tablet: el documento tal cual se enseñó, su huella, la imagen de la firma
-- y la fecha y hora. No se cambian ni se borran; se revocan con una fila en consentimiento_revocado.
CREATE TABLE consentimiento (
    id                  INTEGER PRIMARY KEY,
    cliente_id          INTEGER NOT NULL REFERENCES cliente(id),
    plantilla           TEXT NOT NULL,
    version             TEXT NOT NULL,
    documento           TEXT NOT NULL,
    documento_sha256    TEXT NOT NULL CHECK (length(documento_sha256) = 64),
    firma_png           BLOB NOT NULL,
    firma_sha256        TEXT NOT NULL CHECK (length(firma_sha256) = 64),
    firmado_en          TEXT NOT NULL,
    persona_id          INTEGER NOT NULL REFERENCES persona(id)
);
CREATE INDEX consentimiento_cliente ON consentimiento (cliente_id, plantilla);
CREATE TRIGGER consentimiento_sin_cambios BEFORE UPDATE ON consentimiento
BEGIN SELECT RAISE(ABORT, 'Un consentimiento firmado no se modifica'); END;
CREATE TRIGGER consentimiento_sin_borrar BEFORE DELETE ON consentimiento
BEGIN SELECT RAISE(ABORT, 'Un consentimiento firmado no se borra'); END;

CREATE TABLE consentimiento_revocado (
    consentimiento_id   INTEGER PRIMARY KEY REFERENCES consentimiento(id),
    revocado_en         TEXT NOT NULL,
    persona_id          INTEGER NOT NULL REFERENCES persona(id),
    motivo              TEXT
);
CREATE TRIGGER revocado_sin_cambios BEFORE UPDATE ON consentimiento_revocado
BEGIN SELECT RAISE(ABORT, 'Una revocación no se modifica'); END;
CREATE TRIGGER revocado_sin_borrar BEFORE DELETE ON consentimiento_revocado
BEGIN SELECT RAISE(ABORT, 'Una revocación no se borra'); END;

-- Avisos: cada tipo con su interruptor (apagados al empezar). Se preparan; el programa no envía nada.
CREATE TABLE aviso_config (
    tipo            TEXT PRIMARY KEY CHECK (tipo IN ('recordatorio', 'cumpleanos', 'sin_venir', 'resena')),
    activo          INTEGER NOT NULL DEFAULT 0 CHECK (activo IN (0, 1)),
    dias            INTEGER CHECK (dias IS NULL OR dias BETWEEN 1 AND 730)
);
INSERT INTO aviso_config (tipo, activo, dias) VALUES
    ('recordatorio', 0, NULL), ('cumpleanos', 0, NULL), ('sin_venir', 0, 60), ('resena', 0, 180);

CREATE TABLE aviso (
    id              INTEGER PRIMARY KEY,
    tipo            TEXT NOT NULL REFERENCES aviso_config(tipo),
    clave           TEXT NOT NULL UNIQUE,
    cliente_id      INTEGER NOT NULL REFERENCES cliente(id),
    cita_id         INTEGER REFERENCES cita(id),
    para_dia        TEXT NOT NULL,
    canal           TEXT NOT NULL CHECK (canal IN ('telefono', 'email')),
    destino         TEXT NOT NULL,
    texto           TEXT NOT NULL,
    estado          TEXT NOT NULL DEFAULT 'preparado'
                    CHECK (estado IN ('preparado', 'hecho_a_mano', 'descartado')),
    generado_en     TEXT NOT NULL
);
CREATE INDEX aviso_dia ON aviso (para_dia, estado);
