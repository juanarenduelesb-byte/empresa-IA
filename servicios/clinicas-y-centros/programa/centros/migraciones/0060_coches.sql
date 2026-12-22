-- Migración 0060: Concesionario, el stock de coches con su compra, sus gastos y sus papeles (K1, 22/12/2026; CO4,
-- CO7, CO9 y CO10 de servicios/oficios/TERMINADO.md). Perfil `concesionario` del programa de centros (D-051). Se
-- aplica a todos los centros, pero solo Concesionario usa estas tablas. No se mezcla con `vehiculo` (migración 0032),
-- que son los coches de los clientes del Taller: aquí el coche es de la casa.
--
-- Normas en servicios/oficios/concesionario/normativa.md (BOE, leídas el 22/12/2026):
-- 1. `coche_compra.tributacion` dice cómo se compró, porque eso decide el IVA de la venta (Ley 37/1992, art.
--    135.Uno.1.º). El precio de compra es lo pagado con su IVA (art. 137.Uno, párrafo cuarto). No cambia ni se borra:
--    una compra mal apuntada se corrige con otra fila y su motivo, y vale la última.
-- 2. `coche_gasto`: base sin IVA e IVA aparte. No restan del margen del REBU (art. 137.Uno), pero sí del beneficio.
-- 3. `coche_documento`: papeles con su fecha y, si se quiere, el archivo (por su huella, como los de la ficha).

CREATE TABLE coche (
    id                  INTEGER PRIMARY KEY,
    referencia          TEXT NOT NULL UNIQUE,
    matricula           TEXT UNIQUE CHECK (matricula IS NULL OR length(matricula) BETWEEN 1 AND 12),
    bastidor            TEXT UNIQUE CHECK (bastidor IS NULL OR length(bastidor) BETWEEN 1 AND 20),
    marca               TEXT NOT NULL CHECK (length(marca) BETWEEN 1 AND 40),
    modelo              TEXT NOT NULL CHECK (length(modelo) BETWEEN 1 AND 60),
    version             TEXT CHECK (version IS NULL OR length(version) <= 60),
    combustible         TEXT CHECK (combustible IS NULL OR combustible IN
                                    ('gasolina', 'diesel', 'hibrido', 'electrico', 'glp', 'otro')),
    cambio              TEXT CHECK (cambio IS NULL OR cambio IN ('manual', 'automatico')),
    matriculado         TEXT CHECK (matriculado IS NULL
                                    OR matriculado GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]'),
    km                  INTEGER CHECK (km IS NULL OR km BETWEEN 0 AND 3000000),
    color               TEXT CHECK (color IS NULL OR length(color) <= 40),
    notas               TEXT CHECK (notas IS NULL OR length(notas) <= 1000),
    defectos            TEXT CHECK (defectos IS NULL OR length(defectos) <= 2000),
    -- 1: la casa lo ha usado (cortesía, empresa); art. 136.Uno.1.º b)
    uso_propio          INTEGER NOT NULL DEFAULT 0 CHECK (uso_propio IN (0, 1)),
    estado              TEXT NOT NULL DEFAULT 'en_camino'
                        CHECK (estado IN ('en_camino', 'preparacion', 'a_la_venta', 'reservado', 'vendido', 'baja')),
    baja_motivo         TEXT CHECK (baja_motivo IS NULL OR length(baja_motivo) BETWEEN 5 AND 300),
    creado_por          INTEGER NOT NULL REFERENCES persona(id),
    creado              TEXT NOT NULL,
    CHECK (matricula IS NOT NULL OR bastidor IS NOT NULL),
    CHECK ((estado = 'baja') = (baja_motivo IS NOT NULL))
);
CREATE INDEX coche_estado ON coche (estado);
CREATE TRIGGER coche_sin_borrar BEFORE DELETE ON coche
BEGIN SELECT RAISE(ABORT, 'Un coche no se borra: se da de baja'); END;

CREATE TABLE coche_compra (
    id                  INTEGER PRIMARY KEY,
    coche_id            INTEGER NOT NULL REFERENCES coche(id),
    fecha               TEXT NOT NULL CHECK (fecha GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]'),
    canal               TEXT NOT NULL CHECK (canal IN ('subasta', 'particular', 'empresa', 'cambio')),
    tributacion         TEXT NOT NULL CHECK (tributacion IN
                                             ('particular', 'rebu', 'exenta', 'franquicia', 'iva', 'fuera')),
    vendedor_nombre     TEXT NOT NULL CHECK (length(vendedor_nombre) BETWEEN 2 AND 120),
    vendedor_nif        TEXT CHECK (vendedor_nif IS NULL OR length(vendedor_nif) BETWEEN 5 AND 20),
    documento_numero    TEXT NOT NULL CHECK (length(documento_numero) BETWEEN 1 AND 60),
    precio_cent         INTEGER NOT NULL CHECK (precio_cent BETWEEN 1 AND 10000000000),
    iva_cent            INTEGER NOT NULL DEFAULT 0 CHECK (iva_cent >= 0 AND iva_cent < precio_cent),
    motivo              TEXT CHECK (motivo IS NULL OR length(motivo) BETWEEN 5 AND 300),
    persona_id          INTEGER NOT NULL REFERENCES persona(id),
    momento             TEXT NOT NULL,
    CHECK ((tributacion = 'iva') = (iva_cent > 0))
);
CREATE INDEX coche_compra_coche ON coche_compra (coche_id, id);
CREATE TRIGGER coche_compra_correccion BEFORE INSERT ON coche_compra
WHEN NEW.motivo IS NULL AND EXISTS (SELECT 1 FROM coche_compra WHERE coche_id = NEW.coche_id)
BEGIN SELECT RAISE(ABORT, 'Corregir una compra pide el motivo'); END;
CREATE TRIGGER coche_compra_sin_cambios BEFORE UPDATE ON coche_compra
BEGIN SELECT RAISE(ABORT, 'Una compra apuntada no cambia: se corrige con otra y su motivo'); END;
CREATE TRIGGER coche_compra_sin_borrar BEFORE DELETE ON coche_compra
BEGIN SELECT RAISE(ABORT, 'Una compra apuntada no se borra'); END;

CREATE TABLE coche_gasto (
    id                  INTEGER PRIMARY KEY,
    coche_id            INTEGER NOT NULL REFERENCES coche(id),
    tipo                TEXT NOT NULL CHECK (tipo IN
                                             ('transporte', 'taller', 'gestoria', 'subasta', 'garantia', 'otro')),
    concepto            TEXT NOT NULL CHECK (length(concepto) BETWEEN 2 AND 200),
    proveedor           TEXT CHECK (proveedor IS NULL OR length(proveedor) <= 120),
    factura_numero      TEXT CHECK (factura_numero IS NULL OR length(factura_numero) <= 60),
    fecha               TEXT NOT NULL CHECK (fecha GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]'),
    base_cent           INTEGER NOT NULL CHECK (base_cent BETWEEN 1 AND 1000000000),
    iva_cent            INTEGER NOT NULL DEFAULT 0 CHECK (iva_cent >= 0 AND iva_cent <= base_cent),
    persona_id          INTEGER NOT NULL REFERENCES persona(id),
    momento             TEXT NOT NULL,
    anulado_por         INTEGER REFERENCES persona(id),
    anulado_en          TEXT,
    nota_anulacion      TEXT CHECK (nota_anulacion IS NULL OR length(nota_anulacion) BETWEEN 5 AND 300),
    CHECK ((anulado_por IS NULL) = (anulado_en IS NULL) AND (anulado_por IS NULL) = (nota_anulacion IS NULL))
);
CREATE INDEX coche_gasto_coche ON coche_gasto (coche_id, fecha);
CREATE TRIGGER coche_gasto_sin_borrar BEFORE DELETE ON coche_gasto
BEGIN SELECT RAISE(ABORT, 'Los gastos de un coche no se borran: se anulan'); END;
CREATE TRIGGER coche_gasto_fijo BEFORE UPDATE ON coche_gasto
WHEN OLD.anulado_por IS NOT NULL OR NEW.anulado_por IS NULL
  OR NEW.coche_id IS NOT OLD.coche_id OR NEW.tipo IS NOT OLD.tipo OR NEW.concepto IS NOT OLD.concepto
  OR NEW.proveedor IS NOT OLD.proveedor OR NEW.factura_numero IS NOT OLD.factura_numero
  OR NEW.fecha IS NOT OLD.fecha OR NEW.base_cent IS NOT OLD.base_cent OR NEW.iva_cent IS NOT OLD.iva_cent
  OR NEW.persona_id IS NOT OLD.persona_id OR NEW.momento IS NOT OLD.momento
BEGIN SELECT RAISE(ABORT, 'Un gasto apuntado no cambia: se anula con el motivo y se apunta otro'); END;

-- Precio de venta al público, con todo dentro. Cada cambio es una fila: así se ve cuánto se ha bajado.
CREATE TABLE coche_precio (
    id                  INTEGER PRIMARY KEY,
    coche_id            INTEGER NOT NULL REFERENCES coche(id),
    precio_cent         INTEGER NOT NULL CHECK (precio_cent BETWEEN 1 AND 10000000000),
    persona_id          INTEGER NOT NULL REFERENCES persona(id),
    momento             TEXT NOT NULL
);
CREATE INDEX coche_precio_coche ON coche_precio (coche_id, id);
CREATE TRIGGER coche_precio_sin_cambios BEFORE UPDATE ON coche_precio
BEGIN SELECT RAISE(ABORT, 'Un precio apuntado no cambia: se pone otro'); END;
CREATE TRIGGER coche_precio_sin_borrar BEFORE DELETE ON coche_precio
BEGIN SELECT RAISE(ABORT, 'Un precio apuntado no se borra'); END;

CREATE TABLE coche_documento (
    id                  INTEGER PRIMARY KEY,
    coche_id            INTEGER NOT NULL REFERENCES coche(id),
    tipo                TEXT NOT NULL CHECK (tipo IN ('permiso', 'ficha_tecnica', 'compra', 'itv', 'informe_dgt',
                                                      'entrega_dgt', 'otro')),
    fecha               TEXT NOT NULL CHECK (fecha GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]'),
    caduca              TEXT CHECK (caduca IS NULL OR caduca GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]'),
    nota                TEXT CHECK (nota IS NULL OR length(nota) <= 300),
    sha256              TEXT CHECK (sha256 IS NULL OR length(sha256) = 64),
    mime                TEXT,
    tamano              INTEGER,
    persona_id          INTEGER NOT NULL REFERENCES persona(id),
    momento             TEXT NOT NULL,
    retirado_por        INTEGER REFERENCES persona(id),
    retirado_en         TEXT,
    retirado_motivo     TEXT CHECK (retirado_motivo IS NULL OR length(retirado_motivo) BETWEEN 5 AND 300),
    CHECK (caduca IS NULL OR caduca >= fecha),
    CHECK ((sha256 IS NULL) = (mime IS NULL) AND (sha256 IS NULL) = (tamano IS NULL)),
    CHECK ((retirado_por IS NULL) = (retirado_en IS NULL) AND (retirado_por IS NULL) = (retirado_motivo IS NULL))
);
CREATE INDEX coche_documento_coche ON coche_documento (coche_id, tipo, id);
CREATE TRIGGER coche_documento_sin_borrar BEFORE DELETE ON coche_documento
BEGIN SELECT RAISE(ABORT, 'Un documento apuntado no se borra: se retira'); END;
CREATE TRIGGER coche_documento_fijo BEFORE UPDATE ON coche_documento
WHEN OLD.retirado_por IS NOT NULL OR NEW.retirado_por IS NULL
  OR NEW.coche_id IS NOT OLD.coche_id OR NEW.tipo IS NOT OLD.tipo OR NEW.fecha IS NOT OLD.fecha
  OR NEW.caduca IS NOT OLD.caduca OR NEW.nota IS NOT OLD.nota OR NEW.sha256 IS NOT OLD.sha256
  OR NEW.mime IS NOT OLD.mime OR NEW.tamano IS NOT OLD.tamano
  OR NEW.persona_id IS NOT OLD.persona_id OR NEW.momento IS NOT OLD.momento
BEGIN SELECT RAISE(ABORT, 'Un documento apuntado no cambia: se retira y se apunta otro'); END;
