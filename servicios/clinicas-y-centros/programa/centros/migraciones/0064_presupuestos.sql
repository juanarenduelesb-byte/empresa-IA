-- Migración 0064: Presupuestos para autónomos (B1, 22/12/2026; PR4 a PR9 de
-- servicios/empresas-y-autonomos/TERMINADO.md). Perfil `autonomo` del programa de centros (D-057, propuesta). Se aplica
-- a todos los centros, pero solo ese perfil usa estas tablas. No hay facturas, tickets ni cobros.
--
-- 1. `pres` y `pres_linea`: el borrador, que cambia libremente. El número se da al presentarlo por primera vez.
-- 2. `pres_version` y `pres_version_linea`: cada vez que se presenta queda una copia exacta con su texto y su huella.
--    Presentada, no cambia: solo se decide (aceptada con firma o en papel, rechazada, o sustituida por la siguiente).
-- Las cantidades van en milésimas, los importes en céntimos y los porcentajes en puntos básicos (2100 = 21 %).

CREATE TABLE pres (
    id              INTEGER PRIMARY KEY,
    numero          TEXT UNIQUE CHECK (numero IS NULL OR numero GLOB 'P-[0-9][0-9][0-9][0-9]-[0-9]*'),
    cliente_id      INTEGER NOT NULL REFERENCES cliente(id),
    titulo          TEXT NOT NULL CHECK (length(titulo) BETWEEN 1 AND 120),
    lugar           TEXT CHECK (lugar IS NULL OR length(lugar) BETWEEN 1 AND 200),
    iva_bp          INTEGER NOT NULL DEFAULT 2100 CHECK (iva_bp IN (0, 400, 1000, 2100)),
    sin_iva_motivo  TEXT CHECK (sin_iva_motivo IS NULL OR length(sin_iva_motivo) BETWEEN 5 AND 300),
    descuento_bp    INTEGER NOT NULL DEFAULT 0 CHECK (descuento_bp BETWEEN 0 AND 10000),
    retencion_bp    INTEGER NOT NULL DEFAULT 0 CHECK (retencion_bp IN (0, 700, 1500)),
    validez_dias    INTEGER NOT NULL DEFAULT 30 CHECK (validez_dias BETWEEN 1 AND 365),
    condiciones     TEXT CHECK (condiciones IS NULL OR length(condiciones) BETWEEN 1 AND 2000),
    -- Quién contrata y dónde firma: decide qué se dice del desistimiento (RDLeg 1/2007, arts. 92, 97, 102 y 103).
    contrato        TEXT CHECK (contrato IS NULL OR contrato IN
                                ('empresa', 'local', 'fuera', 'visita', 'distancia', 'urgente')),
    copia_de        INTEGER REFERENCES pres(id),
    persona_id      INTEGER NOT NULL REFERENCES persona(id),
    creado          TEXT NOT NULL,
    cambiado        TEXT NOT NULL
);
CREATE INDEX pres_cliente ON pres (cliente_id, id);
CREATE TRIGGER pres_numero_fijo BEFORE UPDATE OF numero ON pres WHEN OLD.numero IS NOT NULL AND NEW.numero IS NOT OLD.numero
BEGIN SELECT RAISE(ABORT, 'El número de un presupuesto no cambia'); END;
CREATE TRIGGER pres_cliente_fijo BEFORE UPDATE OF cliente_id ON pres
WHEN OLD.numero IS NOT NULL AND NEW.cliente_id IS NOT OLD.cliente_id
BEGIN SELECT RAISE(ABORT, 'Un presupuesto ya presentado no cambia de cliente'); END;
CREATE TRIGGER pres_sin_borrar BEFORE DELETE ON pres WHEN OLD.numero IS NOT NULL
BEGIN SELECT RAISE(ABORT, 'Un presupuesto ya presentado no se borra'); END;

CREATE TABLE pres_linea (
    id              INTEGER PRIMARY KEY,
    pres_id         INTEGER NOT NULL REFERENCES pres(id),
    partida_id      INTEGER REFERENCES partida(id),
    descripcion     TEXT NOT NULL CHECK (length(descripcion) BETWEEN 1 AND 500),
    unidad          TEXT NOT NULL CHECK (length(unidad) BETWEEN 1 AND 10),
    cantidad_mil    INTEGER CHECK (cantidad_mil IS NULL OR cantidad_mil BETWEEN 1 AND 1000000000),
    precio_cent     INTEGER CHECK (precio_cent IS NULL OR precio_cent BETWEEN 0 AND 100000000),
    descuento_bp    INTEGER NOT NULL DEFAULT 0 CHECK (descuento_bp BETWEEN 0 AND 10000),
    iva_bp          INTEGER CHECK (iva_bp IS NULL OR iva_bp IN (0, 400, 1000, 2100)),  -- NULL: el del presupuesto
    opcional        INTEGER NOT NULL DEFAULT 0 CHECK (opcional IN (0, 1)),
    origen          TEXT NOT NULL CHECK (origen IN ('tarifa', 'mano', 'propuesta')),
    por_revisar     TEXT CHECK (por_revisar IS NULL OR length(por_revisar) BETWEEN 1 AND 300),
    orden           INTEGER NOT NULL
);
CREATE INDEX pres_linea_pres ON pres_linea (pres_id, orden, id);

CREATE TABLE pres_version (
    id                  INTEGER PRIMARY KEY,
    pres_id             INTEGER NOT NULL REFERENCES pres(id),
    version             INTEGER NOT NULL CHECK (version >= 1),
    numero              TEXT NOT NULL,
    datos               TEXT NOT NULL,  -- JSON: emisor, cliente, condiciones, bases por IVA (lo que dice el documento)
    base_cent           INTEGER NOT NULL CHECK (base_cent >= 0),
    cuota_cent          INTEGER NOT NULL CHECK (cuota_cent >= 0),
    retencion_cent      INTEGER NOT NULL CHECK (retencion_cent >= 0),
    total_cent          INTEGER NOT NULL,
    presentado_en       TEXT NOT NULL,
    valido_hasta        TEXT NOT NULL CHECK (valido_hasta GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]'),
    documento           TEXT NOT NULL,
    documento_sha256    TEXT NOT NULL CHECK (length(documento_sha256) = 64),
    persona_id          INTEGER NOT NULL REFERENCES persona(id),
    estado              TEXT NOT NULL DEFAULT 'presentado'
                        CHECK (estado IN ('presentado', 'aceptado', 'rechazado', 'sustituido')),
    decidido_en         TEXT,
    decidido_por        INTEGER REFERENCES persona(id),
    motivo              TEXT CHECK (motivo IS NULL OR motivo IN ('precio', 'plazo', 'otro_proveedor', 'no_lo_hace',
                                                                 'sin_respuesta', 'otro')),
    nota_decision       TEXT CHECK (nota_decision IS NULL OR length(nota_decision) BETWEEN 1 AND 300),
    aceptado_medio      TEXT CHECK (aceptado_medio IS NULL OR aceptado_medio IN ('firma', 'papel')),
    firmante_nombre     TEXT CHECK (firmante_nombre IS NULL OR length(firmante_nombre) BETWEEN 2 AND 120),
    firmante_autorizado INTEGER CHECK (firmante_autorizado IS NULL OR firmante_autorizado IN (0, 1)),
    empezar_antes       INTEGER CHECK (empezar_antes IS NULL OR empezar_antes IN (0, 1)),  -- RDLeg 1/2007, art. 99.3
    aceptado_total_cent INTEGER,
    aceptacion_documento TEXT,
    aceptacion_sha256   TEXT CHECK (aceptacion_sha256 IS NULL OR length(aceptacion_sha256) = 64),
    firma_png           BLOB,
    firma_sha256        TEXT CHECK (firma_sha256 IS NULL OR length(firma_sha256) = 64),
    UNIQUE (pres_id, version),
    CHECK (total_cent = base_cent + cuota_cent),
    CHECK (valido_hasta >= substr(presentado_en, 1, 10)),
    CHECK ((estado = 'presentado') = (decidido_en IS NULL) AND (decidido_en IS NULL) = (decidido_por IS NULL)),
    CHECK ((estado = 'aceptado') = (aceptado_medio IS NOT NULL)
           AND (aceptado_medio IS NULL) = (aceptacion_documento IS NULL)
           AND (aceptacion_documento IS NULL) = (aceptacion_sha256 IS NULL)
           AND (aceptacion_documento IS NULL) = (firmante_nombre IS NULL)
           AND (firmante_nombre IS NULL) = (firmante_autorizado IS NULL)
           AND (firmante_nombre IS NULL) = (aceptado_total_cent IS NULL)),
    CHECK ((firma_png IS NOT NULL) = (aceptado_medio IS NOT NULL AND aceptado_medio = 'firma')
           AND (firma_png IS NULL) = (firma_sha256 IS NULL)),
    CHECK ((estado = 'rechazado') = (motivo IS NOT NULL)),
    CHECK (estado != 'aceptado' OR substr(decidido_en, 1, 10) <= valido_hasta)
);
CREATE UNIQUE INDEX pres_version_una_abierta ON pres_version (pres_id) WHERE estado IN ('presentado', 'aceptado');
CREATE TRIGGER pres_version_sin_borrar BEFORE DELETE ON pres_version
BEGIN SELECT RAISE(ABORT, 'Los presupuestos presentados no se borran'); END;
CREATE TRIGGER pres_version_fija BEFORE UPDATE ON pres_version
WHEN OLD.estado != 'presentado' OR NEW.id IS NOT OLD.id
     OR NEW.pres_id IS NOT OLD.pres_id OR NEW.version IS NOT OLD.version OR NEW.numero IS NOT OLD.numero
     OR NEW.datos IS NOT OLD.datos OR NEW.base_cent IS NOT OLD.base_cent OR NEW.cuota_cent IS NOT OLD.cuota_cent
     OR NEW.retencion_cent IS NOT OLD.retencion_cent OR NEW.total_cent IS NOT OLD.total_cent
     OR NEW.presentado_en IS NOT OLD.presentado_en OR NEW.valido_hasta IS NOT OLD.valido_hasta
     OR NEW.documento IS NOT OLD.documento OR NEW.documento_sha256 IS NOT OLD.documento_sha256
     OR NEW.persona_id IS NOT OLD.persona_id
BEGIN SELECT RAISE(ABORT, 'Un presupuesto presentado no cambia: se acepta, se rechaza o se presenta otra versión'); END;

CREATE TABLE pres_version_linea (
    id              INTEGER PRIMARY KEY,
    version_id      INTEGER NOT NULL REFERENCES pres_version(id),
    numero          INTEGER NOT NULL CHECK (numero >= 1),
    partida_id      INTEGER REFERENCES partida(id),
    descripcion     TEXT NOT NULL,
    unidad          TEXT NOT NULL,
    cantidad_mil    INTEGER NOT NULL CHECK (cantidad_mil > 0),
    precio_cent     INTEGER NOT NULL CHECK (precio_cent >= 0),
    descuento_bp    INTEGER NOT NULL CHECK (descuento_bp BETWEEN 0 AND 10000),
    iva_bp          INTEGER NOT NULL CHECK (iva_bp IN (0, 400, 1000, 2100)),
    opcional        INTEGER NOT NULL CHECK (opcional IN (0, 1)),
    importe_cent    INTEGER NOT NULL CHECK (importe_cent >= 0),
    elegida         INTEGER CHECK (elegida IS NULL OR elegida IN (0, 1)),  -- opcional: si el cliente la quiso al aceptar
    UNIQUE (version_id, numero)
);
CREATE TRIGGER pres_version_linea_al_presentar BEFORE INSERT ON pres_version_linea
WHEN (SELECT estado FROM pres_version WHERE id = NEW.version_id) != 'presentado' OR NEW.elegida IS NOT NULL
BEGIN SELECT RAISE(ABORT, 'Las líneas se apuntan al presentar el presupuesto'); END;
CREATE TRIGGER pres_version_linea_fija BEFORE UPDATE ON pres_version_linea
WHEN OLD.opcional = 0 OR OLD.elegida IS NOT NULL OR NEW.elegida IS NULL
     OR NEW.version_id IS NOT OLD.version_id OR NEW.numero IS NOT OLD.numero OR NEW.partida_id IS NOT OLD.partida_id
     OR NEW.descripcion IS NOT OLD.descripcion OR NEW.unidad IS NOT OLD.unidad
     OR NEW.cantidad_mil IS NOT OLD.cantidad_mil OR NEW.precio_cent IS NOT OLD.precio_cent
     OR NEW.descuento_bp IS NOT OLD.descuento_bp OR NEW.iva_bp IS NOT OLD.iva_bp OR NEW.opcional IS NOT OLD.opcional
     OR NEW.importe_cent IS NOT OLD.importe_cent
     OR (SELECT estado FROM pres_version WHERE id = OLD.version_id) != 'presentado'
BEGIN SELECT RAISE(ABORT, 'Las líneas de un presupuesto presentado no cambian'); END;
CREATE TRIGGER pres_version_linea_sin_borrar BEFORE DELETE ON pres_version_linea
BEGIN SELECT RAISE(ABORT, 'Las líneas de un presupuesto presentado no se borran'); END;
