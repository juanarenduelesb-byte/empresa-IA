-- Migración 0061: Concesionario, la mesa de compra (K2, 22/12/2026; CO1 y la base de CO2, CO3 y CO6 de
-- servicios/oficios/TERMINADO.md).
--
-- 1. `mesa_reglas`: lo que cuesta traer y preparar un coche, los imprevistos y el margen mínimo. Lo pone el dueño; el
--    programa no trae ningún número. No cambia ni se borra: cada cambio es una fila y vale la última, así un cálculo
--    antiguo se puede volver a hacer con las reglas que tenía.
-- 2. `lote`: un coche de una subasta (o de un particular) que se está mirando, con el precio al que se cree que se
--    vendería. Los gastos del lote que no se dicen salen de las reglas.
-- 3. `lote_calculo`: la foto de la cuenta cada vez que se decide (pujar o apuntar que se ganó): qué se preveía, cuál
--    era la puja máxima y cuánto se pujó. Es lo que luego se compara con la venta de verdad (CO6).

CREATE TABLE mesa_reglas (
    id                  INTEGER PRIMARY KEY,
    transporte_cent     INTEGER NOT NULL CHECK (transporte_cent BETWEEN 0 AND 100000000),
    puesta_a_punto_cent INTEGER NOT NULL CHECK (puesta_a_punto_cent BETWEEN 0 AND 100000000),
    gestoria_cent       INTEGER NOT NULL CHECK (gestoria_cent BETWEEN 0 AND 100000000),
    garantia_cent       INTEGER NOT NULL CHECK (garantia_cent BETWEEN 0 AND 100000000),
    comision_fija_cent  INTEGER NOT NULL CHECK (comision_fija_cent BETWEEN 0 AND 100000000),
    comision_bp         INTEGER NOT NULL CHECK (comision_bp BETWEEN 0 AND 5000),
    -- 1: la cobra quien vende el coche, en la misma factura: es precio de compra (Ley 37/1992, art. 78.Dos.1.º).
    comision_en_precio  INTEGER NOT NULL DEFAULT 0 CHECK (comision_en_precio IN (0, 1)),
    imprevistos_bp      INTEGER NOT NULL CHECK (imprevistos_bp BETWEEN 0 AND 5000),
    coste_dia_cent      INTEGER NOT NULL CHECK (coste_dia_cent BETWEEN 0 AND 1000000),
    dias_previstos      INTEGER NOT NULL CHECK (dias_previstos BETWEEN 0 AND 365),
    margen_min_cent     INTEGER NOT NULL CHECK (margen_min_cent BETWEEN 0 AND 1000000000),
    margen_min_bp       INTEGER NOT NULL CHECK (margen_min_bp BETWEEN 0 AND 9000),
    escalon_cent        INTEGER NOT NULL DEFAULT 5000 CHECK (escalon_cent BETWEEN 100 AND 1000000),
    persona_id          INTEGER NOT NULL REFERENCES persona(id),
    momento             TEXT NOT NULL
);
CREATE TRIGGER mesa_reglas_sin_cambios BEFORE UPDATE ON mesa_reglas
BEGIN SELECT RAISE(ABORT, 'Las reglas de la mesa no cambian: se ponen otras'); END;
CREATE TRIGGER mesa_reglas_sin_borrar BEFORE DELETE ON mesa_reglas
BEGIN SELECT RAISE(ABORT, 'Las reglas de la mesa no se borran: se ponen otras'); END;

CREATE TABLE lote (
    id                  INTEGER PRIMARY KEY,
    origen              TEXT NOT NULL CHECK (length(origen) BETWEEN 2 AND 80),
    numero              TEXT CHECK (numero IS NULL OR length(numero) BETWEEN 1 AND 40),
    marca               TEXT NOT NULL CHECK (length(marca) BETWEEN 1 AND 40),
    modelo              TEXT NOT NULL CHECK (length(modelo) BETWEEN 1 AND 60),
    version             TEXT CHECK (version IS NULL OR length(version) <= 60),
    matricula           TEXT CHECK (matricula IS NULL OR length(matricula) BETWEEN 1 AND 12),
    bastidor            TEXT CHECK (bastidor IS NULL OR length(bastidor) BETWEEN 1 AND 20),
    combustible         TEXT CHECK (combustible IS NULL OR combustible IN
                                    ('gasolina', 'diesel', 'hibrido', 'electrico', 'glp', 'otro')),
    cambio              TEXT CHECK (cambio IS NULL OR cambio IN ('manual', 'automatico')),
    matriculado         TEXT CHECK (matriculado IS NULL
                                    OR matriculado GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]'),
    km                  INTEGER CHECK (km IS NULL OR km BETWEEN 0 AND 3000000),
    danos               TEXT CHECK (danos IS NULL OR length(danos) <= 1000),
    enlace              TEXT CHECK (enlace IS NULL OR (enlace LIKE 'https://%' AND length(enlace) <= 500)),
    cierra              TEXT CHECK (cierra IS NULL
                                    OR cierra GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]T[0-9][0-9]:[0-9][0-9]'),
    tributacion         TEXT NOT NULL CHECK (tributacion IN
                                             ('particular', 'rebu', 'exenta', 'franquicia', 'iva', 'fuera')),
    -- En un lote con IVA, si las pujas llevan ya el IVA dentro (1) o van sin él (0).
    puja_con_iva        INTEGER NOT NULL DEFAULT 0 CHECK (puja_con_iva IN (0, 1)),
    salida_cent         INTEGER CHECK (salida_cent IS NULL OR salida_cent BETWEEN 1 AND 10000000000),
    venta_prevista_cent INTEGER CHECK (venta_prevista_cent IS NULL OR venta_prevista_cent BETWEEN 1 AND 10000000000),
    -- Lo de este lote; sin decir (NULL), lo de las reglas.
    transporte_cent     INTEGER CHECK (transporte_cent IS NULL OR transporte_cent BETWEEN 0 AND 100000000),
    puesta_a_punto_cent INTEGER CHECK (puesta_a_punto_cent IS NULL OR puesta_a_punto_cent BETWEEN 0 AND 100000000),
    gestoria_cent       INTEGER CHECK (gestoria_cent IS NULL OR gestoria_cent BETWEEN 0 AND 100000000),
    garantia_cent       INTEGER CHECK (garantia_cent IS NULL OR garantia_cent BETWEEN 0 AND 100000000),
    estado              TEXT NOT NULL DEFAULT 'estudio'
                        CHECK (estado IN ('estudio', 'pujado', 'ganado', 'perdido', 'descartado')),
    remate_cent         INTEGER CHECK (remate_cent IS NULL OR remate_cent BETWEEN 1 AND 10000000000),
    motivo              TEXT CHECK (motivo IS NULL OR length(motivo) BETWEEN 3 AND 300),
    coche_id            INTEGER UNIQUE REFERENCES coche(id),
    creado_por          INTEGER NOT NULL REFERENCES persona(id),
    creado              TEXT NOT NULL,
    CHECK (coche_id IS NULL OR estado = 'ganado'),
    CHECK (estado != 'ganado' OR remate_cent IS NOT NULL)
);
CREATE INDEX lote_estado ON lote (estado, cierra);
CREATE TRIGGER lote_sin_borrar BEFORE DELETE ON lote
BEGIN SELECT RAISE(ABORT, 'Un lote no se borra: se descarta'); END;
CREATE TRIGGER lote_en_stock_fijo BEFORE UPDATE ON lote
WHEN OLD.coche_id IS NOT NULL
BEGIN SELECT RAISE(ABORT, 'Ese lote ya es un coche del stock: no cambia'); END;

CREATE TABLE lote_calculo (
    id                  INTEGER PRIMARY KEY,
    lote_id             INTEGER NOT NULL REFERENCES lote(id),
    reglas_id           INTEGER NOT NULL REFERENCES mesa_reglas(id),
    accion              TEXT NOT NULL CHECK (accion IN ('pujado', 'ganado')),
    puja_cent           INTEGER NOT NULL CHECK (puja_cent > 0),
    puja_maxima_cent    INTEGER CHECK (puja_maxima_cent IS NULL OR puja_maxima_cent > 0),
    venta_prevista_cent INTEGER NOT NULL CHECK (venta_prevista_cent > 0),
    gastos_cent         INTEGER NOT NULL CHECK (gastos_cent >= 0),
    dias_previstos      INTEGER NOT NULL CHECK (dias_previstos >= 0),
    margen_cent         INTEGER NOT NULL,
    regimen             TEXT NOT NULL CHECK (regimen IN ('rebu', 'general')),
    cuenta              TEXT NOT NULL,
    motivo              TEXT CHECK (motivo IS NULL OR length(motivo) BETWEEN 5 AND 300),
    persona_id          INTEGER NOT NULL REFERENCES persona(id),
    momento             TEXT NOT NULL,
    -- Pujar por encima de la máxima (o sin que haya ninguna que cumpla) pide el motivo.
    CHECK (accion = 'ganado' OR (puja_maxima_cent IS NOT NULL AND puja_cent <= puja_maxima_cent)
           OR motivo IS NOT NULL)
);
CREATE INDEX lote_calculo_lote ON lote_calculo (lote_id, id);
CREATE TRIGGER lote_calculo_sin_cambios BEFORE UPDATE ON lote_calculo
BEGIN SELECT RAISE(ABORT, 'Un cálculo guardado no cambia'); END;
CREATE TRIGGER lote_calculo_sin_borrar BEFORE DELETE ON lote_calculo
BEGIN SELECT RAISE(ABORT, 'Un cálculo guardado no se borra'); END;
