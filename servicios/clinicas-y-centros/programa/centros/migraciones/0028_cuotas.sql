-- Migración 0028: Fit II (F2, 08/12/2026). Cuotas mensuales de los socios cobradas por domiciliación (FT3):
-- tarifas, la cuota de cada socio, su mandato SEPA (referencia y fecha de firma), el recibo de cada mes con su
-- factura (serie C, numeración de N13) y la remesa de adeudos directos (fichero pain.008.001.02 que el centro
-- descarga y sube él mismo a su banco: el programa no manda nada).
-- En los demás sectores las tablas se quedan vacías.

-- La serie C («Cuotas mensuales de los socios») se crea al generar las primeras cuotas, solo en los centros que las
-- usan; la caja no la elige nunca por defecto.

-- Datos del centro como acreedor SEPA: identificador de acreedor (lo da el banco: ES, dos cifras de control,
-- sufijo de tres caracteres y el NIF), IBAN donde cobra y, si lo pide su banco, el BIC.
CREATE TABLE sepa_acreedor (
    id              INTEGER PRIMARY KEY CHECK (id = 1),
    identificador   TEXT NOT NULL,
    iban            TEXT NOT NULL,
    bic             TEXT
);

CREATE TABLE tarifa (
    id              INTEGER PRIMARY KEY,
    nombre          TEXT NOT NULL UNIQUE COLLATE NOCASE,
    importe_cent    INTEGER NOT NULL CHECK (importe_cent BETWEEN 1 AND 100000),
    activa          INTEGER NOT NULL DEFAULT 1 CHECK (activa IN (0, 1))
);

-- Mandato SEPA (esquema básico, CORE) firmado por el socio. Nunca se borra: se revoca. Un socio tiene como mucho
-- un mandato vigente.
CREATE TABLE mandato (
    id              INTEGER PRIMARY KEY,
    cliente_id      INTEGER NOT NULL REFERENCES cliente(id),
    referencia      TEXT NOT NULL UNIQUE,
    fecha_firma     TEXT NOT NULL,
    titular         TEXT NOT NULL,
    iban            TEXT NOT NULL,
    bic             TEXT,
    creado          TEXT NOT NULL,
    creado_por      INTEGER NOT NULL REFERENCES persona(id),
    revocado_en     TEXT,
    revocado_por    INTEGER REFERENCES persona(id)
);
CREATE UNIQUE INDEX mandato_uno_vigente ON mandato (cliente_id) WHERE revocado_en IS NULL;

-- La cuota de un socio: una tarifa desde un día (y hasta el último día de un mes, al darla de baja). Copia el
-- importe de la tarifa al darse de alta, para que cambiar la tarifa no cambie lo que ya se cobra.
CREATE TABLE cuota (
    id              INTEGER PRIMARY KEY,
    cliente_id      INTEGER NOT NULL REFERENCES cliente(id),
    tarifa_id       INTEGER NOT NULL REFERENCES tarifa(id),
    importe_cent    INTEGER NOT NULL CHECK (importe_cent > 0),
    desde           TEXT NOT NULL,
    hasta           TEXT,
    creado          TEXT NOT NULL,
    creado_por      INTEGER NOT NULL REFERENCES persona(id),
    CHECK (hasta IS NULL OR hasta >= desde)
);
CREATE UNIQUE INDEX cuota_una_abierta ON cuota (cliente_id) WHERE hasta IS NULL;

-- Remesa: el fichero de adeudos que el centro descarga para su banco. Se guarda tal cual se generó.
CREATE TABLE remesa (
    id              INTEGER PRIMARY KEY,
    mensaje_id      TEXT NOT NULL UNIQUE,
    creada_en       TEXT NOT NULL,
    creada_por      INTEGER NOT NULL REFERENCES persona(id),
    fecha_cobro     TEXT NOT NULL,
    recibos         INTEGER NOT NULL CHECK (recibos > 0),
    total_cent      INTEGER NOT NULL CHECK (total_cent > 0),
    xml             TEXT NOT NULL,
    anulada_en      TEXT,
    anulada_por     INTEGER REFERENCES persona(id),
    motivo_anulada  TEXT
);

-- El recibo de un mes de la cuota de un socio, con su factura. Uno por cuota y mes.
CREATE TABLE recibo (
    id              INTEGER PRIMARY KEY,
    cuota_id        INTEGER NOT NULL REFERENCES cuota(id),
    cliente_id      INTEGER NOT NULL REFERENCES cliente(id),
    periodo         TEXT NOT NULL CHECK (periodo GLOB '[0-9][0-9][0-9][0-9]-[0-1][0-9]'),
    importe_cent    INTEGER NOT NULL CHECK (importe_cent > 0),
    factura_id      INTEGER NOT NULL UNIQUE REFERENCES factura(id),
    mandato_id      INTEGER NOT NULL REFERENCES mandato(id),
    estado          TEXT NOT NULL DEFAULT 'pendiente' CHECK (estado IN ('pendiente', 'remesado', 'devuelto')),
    remesa_id       INTEGER REFERENCES remesa(id),
    secuencia       TEXT CHECK (secuencia IN ('FRST', 'RCUR')),
    creado          TEXT NOT NULL,
    UNIQUE (cuota_id, periodo),
    CHECK ((estado = 'pendiente') = (remesa_id IS NULL))
);
CREATE INDEX recibo_periodo ON recibo (periodo);
CREATE INDEX recibo_cliente ON recibo (cliente_id);
