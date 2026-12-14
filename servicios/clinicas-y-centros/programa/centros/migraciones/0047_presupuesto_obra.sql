-- Migración 0047: Reformas, presupuesto de obra (R2, 14/12/2026; RE9 de servicios/oficios/TERMINADO.md). Perfil
-- `reformas` del programa de centros (D-051). Se aplica a todos los centros, pero solo Reformas usa estas tablas.
--
-- 1. Borrador de cada obra: capítulos, líneas (partidas copiadas del banco de precios, o escritas) y sus líneas de
--    medición (comentario, unidades, largo, ancho y alto, como Presto y Menfis). Las cantidades van en milésimas.
--    Es el trabajo de la oficina: cambia y se borra libremente hasta presentarlo; `presupuesto_obra.py` no deja
--    tocarlo cuando la obra ya tiene un presupuesto aceptado.
-- 2. Presupuesto presentado: copia de todo lo que dice el documento (empresa, cliente, obra, capítulos, líneas,
--    mediciones, base, IVA y total, validez), el texto exacto y su huella. Presentado, nada de eso cambia: solo se
--    decide (aceptado, rechazado o sustituido por otro) y la decisión no se deshace. Aceptado, guarda la firma de
--    quien acepta, el documento de aceptación (con la huella del presupuesto) y qué capítulos acepta.
-- El RD 1457/1986 del Taller no se aplica a las obras: aquí no hay plazo mínimo de validez leído en ninguna norma
-- (la validez la pone la empresa). El tipo de IVA lo elige la empresa con la propuesta del art. 91.Uno.2.10.º de la
-- Ley 37/1992 a la vista; si elige otro, escribe por qué.

CREATE TABLE obra_capitulo (
    id          INTEGER PRIMARY KEY,
    obra_id     INTEGER NOT NULL REFERENCES obra(id),
    nombre      TEXT NOT NULL CHECK (length(nombre) BETWEEN 1 AND 80),
    orden       INTEGER NOT NULL
);
CREATE INDEX obra_capitulo_obra ON obra_capitulo (obra_id, orden, id);

CREATE TABLE obra_linea (
    id                  INTEGER PRIMARY KEY,
    obra_id             INTEGER NOT NULL REFERENCES obra(id),
    capitulo_id         INTEGER NOT NULL REFERENCES obra_capitulo(id),
    partida_id          INTEGER REFERENCES partida(id),
    codigo              TEXT CHECK (codigo IS NULL OR length(codigo) BETWEEN 1 AND 20),
    descripcion         TEXT NOT NULL CHECK (length(descripcion) BETWEEN 1 AND 500),
    unidad              TEXT NOT NULL CHECK (length(unidad) BETWEEN 1 AND 10),
    precio_cent         INTEGER NOT NULL CHECK (precio_cent BETWEEN 0 AND 100000000),
    mano_obra_cent      INTEGER CHECK (mano_obra_cent IS NULL OR mano_obra_cent >= 0),
    material_cent       INTEGER CHECK (material_cent IS NULL OR material_cent >= 0),
    maquinaria_cent     INTEGER CHECK (maquinaria_cent IS NULL OR maquinaria_cent >= 0),
    subcontrata_cent    INTEGER CHECK (subcontrata_cent IS NULL OR subcontrata_cent >= 0),
    -- Sin mediciones, la cantidad se escribe aquí; con mediciones, la cantidad es la suma de sus parciales.
    cantidad_mil        INTEGER CHECK (cantidad_mil IS NULL OR cantidad_mil BETWEEN 1 AND 1000000000),
    orden               INTEGER NOT NULL,
    creado              TEXT NOT NULL,
    CHECK ((mano_obra_cent IS NULL) = (material_cent IS NULL) AND (material_cent IS NULL) = (maquinaria_cent IS NULL)
           AND (maquinaria_cent IS NULL) = (subcontrata_cent IS NULL)),
    CHECK (mano_obra_cent IS NULL
           OR mano_obra_cent + material_cent + maquinaria_cent + subcontrata_cent = precio_cent)
);
CREATE INDEX obra_linea_capitulo ON obra_linea (capitulo_id, orden, id);
CREATE TRIGGER obra_linea_mismo_capitulo BEFORE INSERT ON obra_linea
WHEN (SELECT obra_id FROM obra_capitulo WHERE id = NEW.capitulo_id) IS NOT NEW.obra_id
BEGIN SELECT RAISE(ABORT, 'La línea va en un capítulo de su misma obra'); END;
CREATE TRIGGER obra_linea_mismo_capitulo_cambio BEFORE UPDATE OF capitulo_id, obra_id ON obra_linea
WHEN (SELECT obra_id FROM obra_capitulo WHERE id = NEW.capitulo_id) IS NOT NEW.obra_id OR NEW.obra_id != OLD.obra_id
BEGIN SELECT RAISE(ABORT, 'La línea va en un capítulo de su misma obra'); END;

CREATE TABLE obra_medicion (
    id          INTEGER PRIMARY KEY,
    linea_id    INTEGER NOT NULL REFERENCES obra_linea(id),
    comentario  TEXT CHECK (comentario IS NULL OR length(comentario) BETWEEN 1 AND 120),
    -- Unidades negativas restan (un hueco de ventana que no se alicata). Largo, ancho y alto, nunca negativos.
    uds_mil     INTEGER CHECK (uds_mil IS NULL OR uds_mil BETWEEN -1000000000 AND 1000000000),
    largo_mil   INTEGER CHECK (largo_mil IS NULL OR largo_mil BETWEEN 0 AND 1000000000),
    ancho_mil   INTEGER CHECK (ancho_mil IS NULL OR ancho_mil BETWEEN 0 AND 1000000000),
    alto_mil    INTEGER CHECK (alto_mil IS NULL OR alto_mil BETWEEN 0 AND 1000000000),
    orden       INTEGER NOT NULL,
    CHECK (uds_mil IS NOT NULL OR largo_mil IS NOT NULL OR ancho_mil IS NOT NULL OR alto_mil IS NOT NULL)
);
CREATE INDEX obra_medicion_linea ON obra_medicion (linea_id, orden, id);

-- Presupuesto presentado. Las cifras se guardan como salieron en el documento firmado.
CREATE TABLE obra_presupuesto (
    id                      INTEGER PRIMARY KEY,
    obra_id                 INTEGER NOT NULL REFERENCES obra(id),
    numero                  TEXT NOT NULL UNIQUE CHECK (numero GLOB 'PO-[0-9][0-9][0-9][0-9]-[0-9]*'),
    empresa_nombre          TEXT NOT NULL,
    empresa_nif             TEXT NOT NULL CHECK (length(empresa_nif) BETWEEN 1 AND 20),
    empresa_domicilio       TEXT NOT NULL CHECK (length(empresa_domicilio) BETWEEN 1 AND 300),
    cliente_nombre          TEXT NOT NULL CHECK (length(cliente_nombre) BETWEEN 1 AND 200),
    cliente_nif             TEXT,
    obra_numero             TEXT NOT NULL,
    obra_nombre             TEXT NOT NULL,
    obra_lugar              TEXT NOT NULL,
    base_cent               INTEGER NOT NULL CHECK (base_cent >= 0),
    tipo_iva_bp             INTEGER NOT NULL CHECK (tipo_iva_bp IN (1000, 2100)),
    cuota_cent              INTEGER NOT NULL CHECK (cuota_cent >= 0),
    total_cent              INTEGER NOT NULL,
    iva_propuesto_bp        INTEGER NOT NULL CHECK (iva_propuesto_bp IN (1000, 2100)),
    iva_motivo              TEXT CHECK (iva_motivo IS NULL OR length(iva_motivo) BETWEEN 5 AND 300),
    validez_dias            INTEGER NOT NULL CHECK (validez_dias BETWEEN 1 AND 365),
    presentado_en           TEXT NOT NULL,
    valido_hasta            TEXT NOT NULL CHECK (valido_hasta GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]'),
    documento               TEXT NOT NULL,
    documento_sha256        TEXT NOT NULL CHECK (length(documento_sha256) = 64),
    persona_id              INTEGER NOT NULL REFERENCES persona(id),
    estado                  TEXT NOT NULL DEFAULT 'presentado'
                            CHECK (estado IN ('presentado', 'aceptado', 'rechazado', 'sustituido')),
    decidido_en             TEXT,
    decidido_por            INTEGER REFERENCES persona(id),
    nota_decision           TEXT CHECK (nota_decision IS NULL OR length(nota_decision) BETWEEN 1 AND 300),
    firmante_nombre         TEXT CHECK (firmante_nombre IS NULL OR length(firmante_nombre) BETWEEN 2 AND 120),
    firmante_autorizado     INTEGER CHECK (firmante_autorizado IS NULL OR firmante_autorizado IN (0, 1)),
    aceptado_base_cent      INTEGER CHECK (aceptado_base_cent IS NULL OR aceptado_base_cent >= 0),
    aceptado_total_cent     INTEGER CHECK (aceptado_total_cent IS NULL OR aceptado_total_cent >= 0),
    aceptacion_documento    TEXT,
    aceptacion_sha256       TEXT CHECK (aceptacion_sha256 IS NULL OR length(aceptacion_sha256) = 64),
    firma_cliente_png       BLOB,
    firma_cliente_sha256    TEXT CHECK (firma_cliente_sha256 IS NULL OR length(firma_cliente_sha256) = 64),
    CHECK (total_cent = base_cent + cuota_cent),
    -- Un tipo distinto del propuesto lleva su motivo escrito.
    CHECK (tipo_iva_bp = iva_propuesto_bp OR iva_motivo IS NOT NULL),
    CHECK (valido_hasta >= substr(presentado_en, 1, 10)),
    CHECK ((estado = 'presentado') = (decidido_en IS NULL) AND (decidido_en IS NULL) = (decidido_por IS NULL)),
    -- Aceptado = con la firma de quien acepta, su documento y el importe aceptado, y solo entonces.
    CHECK ((estado = 'aceptado') = (firma_cliente_png IS NOT NULL)),
    CHECK ((firma_cliente_png IS NULL) = (firma_cliente_sha256 IS NULL)
           AND (firma_cliente_png IS NULL) = (aceptacion_documento IS NULL)
           AND (aceptacion_documento IS NULL) = (aceptacion_sha256 IS NULL)
           AND (aceptacion_documento IS NULL) = (firmante_nombre IS NULL)
           AND (firmante_nombre IS NULL) = (firmante_autorizado IS NULL)
           AND (firmante_nombre IS NULL) = (aceptado_base_cent IS NULL)
           AND (aceptado_base_cent IS NULL) = (aceptado_total_cent IS NULL)),
    CHECK (aceptado_base_cent IS NULL OR aceptado_base_cent <= base_cent),
    CHECK (estado != 'aceptado' OR substr(decidido_en, 1, 10) <= valido_hasta)
);
CREATE INDEX obra_presupuesto_obra ON obra_presupuesto (obra_id, id);
CREATE UNIQUE INDEX obra_presupuesto_uno_abierto ON obra_presupuesto (obra_id)
    WHERE estado IN ('presentado', 'aceptado');
CREATE TRIGGER obra_presupuesto_sin_borrar BEFORE DELETE ON obra_presupuesto
BEGIN SELECT RAISE(ABORT, 'Los presupuestos no se borran'); END;
CREATE TRIGGER obra_presupuesto_presentado BEFORE UPDATE ON obra_presupuesto
WHEN OLD.estado != 'presentado'
     OR NEW.obra_id IS NOT OLD.obra_id OR NEW.numero IS NOT OLD.numero
     OR NEW.empresa_nombre IS NOT OLD.empresa_nombre OR NEW.empresa_nif IS NOT OLD.empresa_nif
     OR NEW.empresa_domicilio IS NOT OLD.empresa_domicilio OR NEW.cliente_nombre IS NOT OLD.cliente_nombre
     OR NEW.cliente_nif IS NOT OLD.cliente_nif OR NEW.obra_numero IS NOT OLD.obra_numero
     OR NEW.obra_nombre IS NOT OLD.obra_nombre OR NEW.obra_lugar IS NOT OLD.obra_lugar
     OR NEW.base_cent IS NOT OLD.base_cent OR NEW.tipo_iva_bp IS NOT OLD.tipo_iva_bp
     OR NEW.cuota_cent IS NOT OLD.cuota_cent OR NEW.total_cent IS NOT OLD.total_cent
     OR NEW.iva_propuesto_bp IS NOT OLD.iva_propuesto_bp OR NEW.iva_motivo IS NOT OLD.iva_motivo
     OR NEW.validez_dias IS NOT OLD.validez_dias OR NEW.presentado_en IS NOT OLD.presentado_en
     OR NEW.valido_hasta IS NOT OLD.valido_hasta OR NEW.documento IS NOT OLD.documento
     OR NEW.documento_sha256 IS NOT OLD.documento_sha256 OR NEW.persona_id IS NOT OLD.persona_id
BEGIN SELECT RAISE(ABORT, 'Un presupuesto presentado no cambia: solo se acepta, se rechaza o se sustituye'); END;

-- Capítulos del presupuesto presentado. Solo se apunta, una vez, si el cliente los acepta.
CREATE TABLE obra_presupuesto_capitulo (
    id              INTEGER PRIMARY KEY,
    presupuesto_id  INTEGER NOT NULL REFERENCES obra_presupuesto(id),
    numero          INTEGER NOT NULL CHECK (numero BETWEEN 1 AND 99),
    nombre          TEXT NOT NULL,
    base_cent       INTEGER NOT NULL CHECK (base_cent >= 0),
    aceptado        INTEGER CHECK (aceptado IS NULL OR aceptado IN (0, 1)),
    UNIQUE (presupuesto_id, numero)
);
CREATE TRIGGER obra_presupuesto_capitulo_al_presentar BEFORE INSERT ON obra_presupuesto_capitulo
WHEN (SELECT estado FROM obra_presupuesto WHERE id = NEW.presupuesto_id) != 'presentado' OR NEW.aceptado IS NOT NULL
BEGIN SELECT RAISE(ABORT, 'Los capítulos se apuntan al presentar el presupuesto'); END;
CREATE TRIGGER obra_presupuesto_capitulo_sin_cambios BEFORE UPDATE ON obra_presupuesto_capitulo
WHEN OLD.aceptado IS NOT NULL OR NEW.aceptado IS NULL OR NEW.presupuesto_id IS NOT OLD.presupuesto_id
     OR NEW.numero IS NOT OLD.numero OR NEW.nombre IS NOT OLD.nombre OR NEW.base_cent IS NOT OLD.base_cent
     OR (SELECT estado FROM obra_presupuesto WHERE id = OLD.presupuesto_id) != 'presentado'
BEGIN SELECT RAISE(ABORT, 'Los capítulos de un presupuesto presentado no cambian: solo se acepta cada uno, una vez'); END;
CREATE TRIGGER obra_presupuesto_capitulo_sin_borrar BEFORE DELETE ON obra_presupuesto_capitulo
BEGIN SELECT RAISE(ABORT, 'Los capítulos de un presupuesto presentado no se borran'); END;

CREATE TABLE obra_presupuesto_linea (
    id                  INTEGER PRIMARY KEY,
    capitulo_id         INTEGER NOT NULL REFERENCES obra_presupuesto_capitulo(id),
    numero              INTEGER NOT NULL CHECK (numero BETWEEN 1 AND 999),
    partida_id          INTEGER REFERENCES partida(id),
    codigo              TEXT,
    descripcion         TEXT NOT NULL,
    unidad              TEXT NOT NULL,
    cantidad_mil        INTEGER NOT NULL CHECK (cantidad_mil > 0),
    precio_cent         INTEGER NOT NULL CHECK (precio_cent >= 0),
    importe_cent        INTEGER NOT NULL CHECK (importe_cent >= 0),
    mano_obra_cent      INTEGER,
    material_cent       INTEGER,
    maquinaria_cent     INTEGER,
    subcontrata_cent    INTEGER,
    UNIQUE (capitulo_id, numero)
);
CREATE TRIGGER obra_presupuesto_linea_al_presentar BEFORE INSERT ON obra_presupuesto_linea
WHEN (SELECT p.estado FROM obra_presupuesto p JOIN obra_presupuesto_capitulo c ON c.presupuesto_id = p.id
      WHERE c.id = NEW.capitulo_id) != 'presentado'
BEGIN SELECT RAISE(ABORT, 'Las líneas se apuntan al presentar el presupuesto'); END;
CREATE TRIGGER obra_presupuesto_linea_sin_cambios BEFORE UPDATE ON obra_presupuesto_linea
BEGIN SELECT RAISE(ABORT, 'Las líneas de un presupuesto presentado no cambian'); END;
CREATE TRIGGER obra_presupuesto_linea_sin_borrar BEFORE DELETE ON obra_presupuesto_linea
BEGIN SELECT RAISE(ABORT, 'Las líneas de un presupuesto presentado no se borran'); END;

CREATE TABLE obra_presupuesto_medicion (
    id          INTEGER PRIMARY KEY,
    linea_id    INTEGER NOT NULL REFERENCES obra_presupuesto_linea(id),
    numero      INTEGER NOT NULL,
    comentario  TEXT,
    uds_mil     INTEGER,
    largo_mil   INTEGER,
    ancho_mil   INTEGER,
    alto_mil    INTEGER,
    parcial_mil INTEGER NOT NULL,
    UNIQUE (linea_id, numero)
);
CREATE TRIGGER obra_presupuesto_medicion_al_presentar BEFORE INSERT ON obra_presupuesto_medicion
WHEN (SELECT p.estado FROM obra_presupuesto p JOIN obra_presupuesto_capitulo c ON c.presupuesto_id = p.id
      JOIN obra_presupuesto_linea l ON l.capitulo_id = c.id WHERE l.id = NEW.linea_id) != 'presentado'
BEGIN SELECT RAISE(ABORT, 'Las mediciones se apuntan al presentar el presupuesto'); END;
CREATE TRIGGER obra_presupuesto_medicion_sin_cambios BEFORE UPDATE ON obra_presupuesto_medicion
BEGIN SELECT RAISE(ABORT, 'Las mediciones de un presupuesto presentado no cambian'); END;
CREATE TRIGGER obra_presupuesto_medicion_sin_borrar BEFORE DELETE ON obra_presupuesto_medicion
BEGIN SELECT RAISE(ABORT, 'Las mediciones de un presupuesto presentado no se borran'); END;
