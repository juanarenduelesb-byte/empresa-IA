-- rehace-tablas (ver db.py: se aplica con las claves ajenas apagadas y se comprueban todas antes de confirmar)
-- Migración 0055: Reformas, inversión del sujeto pasivo en las certificaciones (R6, 15/12/2026; RE13 de
-- servicios/oficios/TERMINADO.md). Normas leídas en el BOE el 15/12/2026 y copiadas en
-- servicios/oficios/reformas/normativa.md:
--
-- * Ley 37/1992, art. 84.Uno.2.º f): son sujetos pasivos los empresarios o profesionales para quienes se realizan
--   «ejecuciones de obra, con o sin aportación de materiales, […] consecuencia de contratos directamente formalizados
--   entre el promotor y el contratista que tengan por objeto la urbanización de terrenos o la construcción o
--   rehabilitación de edificaciones», y también «cuando los destinatarios de las operaciones sean a su vez el
--   contratista principal u otros subcontratistas en las condiciones señaladas».
-- * Reglamento del IVA (RD 1624/1992), art. 24 quater, apartados 3, 4, 6 y 7: el destinatario comunica «expresa y
--   fehacientemente» que actúa como empresario o profesional y que la obra es de urbanización, construcción o
--   rehabilitación, «con carácter previo o simultáneo», y puede acreditarlo con una «declaración escrita firmada».
-- * RD 1619/2012, art. 6.1.d) 2.º (NIF del destinatario) y 6.1.m) (la mención «inversión del sujeto pasivo»).
--
-- 1. `obra_isp`: lo que la empresa apunta de cada obra (si va con inversión, quién es el destinatario para ella, qué
--    obra es y cuándo y cómo lo comunicó el destinatario). No cambia ni se borra: lo nuevo se apunta encima, y vale
--    lo último.
-- 2. `factura.inversion_sp`: la factura va sin cuota porque el sujeto pasivo es el destinatario. Solo completa o
--    rectificativa, con NIF del destinatario, tipo 0 y cuota 0 (art. 6.1.d 2.º; la cuota no se repercute).
-- 3. `obra_certificacion` se rehace para admitir el tipo 0 (sin cuota) cuando va con inversión, y solo entonces.

CREATE TABLE obra_isp (
    id              INTEGER PRIMARY KEY,
    obra_id         INTEGER NOT NULL REFERENCES obra(id),
    aplica          INTEGER NOT NULL CHECK (aplica IN (0, 1)),
    -- Quién es el destinatario de la factura para la empresa: el promotor (art. 84.Uno.2.º f, párrafo primero) o el
    -- contratista principal u otro subcontratista (párrafo segundo).
    relacion        TEXT CHECK (relacion IS NULL OR relacion IN ('promotor', 'contratista_principal', 'subcontratista')),
    objeto          TEXT CHECK (objeto IS NULL OR objeto IN ('urbanizacion', 'construccion', 'rehabilitacion')),
    -- RIVA art. 24 quater.6: la comunicación del destinatario, antes o a la vez; 24 quater.7: declaración firmada.
    comunicado_el   TEXT CHECK (comunicado_el IS NULL
                                OR comunicado_el GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]'),
    forma           TEXT CHECK (forma IS NULL OR forma IN ('declaracion_firmada', 'otra')),
    nota            TEXT CHECK (nota IS NULL OR length(nota) BETWEEN 5 AND 300),
    persona_id      INTEGER NOT NULL REFERENCES persona(id),
    creado          TEXT NOT NULL,
    CHECK (aplica = 0 OR (relacion IS NOT NULL AND objeto IS NOT NULL AND comunicado_el IS NOT NULL
                          AND forma IS NOT NULL)),
    CHECK (aplica = 1 OR (relacion IS NULL AND objeto IS NULL AND comunicado_el IS NULL AND forma IS NULL
                          AND nota IS NOT NULL)),
    CHECK (forma IS NOT 'otra' OR nota IS NOT NULL)
);
CREATE INDEX obra_isp_obra ON obra_isp (obra_id, id);
CREATE TRIGGER obra_isp_tipo_de_obra BEFORE INSERT ON obra_isp
WHEN NEW.aplica = 1 AND (SELECT tipo FROM obra WHERE id = NEW.obra_id) NOT IN ('otra_constructora', 'local')
BEGIN SELECT RAISE(ABORT, 'La inversión del sujeto pasivo es para obras de otra constructora o de un promotor'); END;
CREATE TRIGGER obra_isp_sin_cambios BEFORE UPDATE ON obra_isp
BEGIN SELECT RAISE(ABORT, 'Lo apuntado de la inversión del sujeto pasivo no cambia: se apunta otra vez'); END;
CREATE TRIGGER obra_isp_sin_borrar BEFORE DELETE ON obra_isp
BEGIN SELECT RAISE(ABORT, 'Lo apuntado de la inversión del sujeto pasivo no se borra: se apunta otra vez'); END;

ALTER TABLE factura ADD COLUMN inversion_sp INTEGER NOT NULL DEFAULT 0 CHECK (inversion_sp IN (0, 1));
CREATE TRIGGER factura_inversion_sp BEFORE INSERT ON factura
WHEN NEW.inversion_sp = 1 AND (NEW.tipo NOT IN ('completa', 'rectificativa') OR NEW.tipo_iva_bp <> 0
                               OR NEW.cuota_cent <> 0 OR NEW.exento_cent <> 0
                               OR trim(IFNULL(NEW.destinatario_nif, '')) = '')
BEGIN SELECT RAISE(ABORT, 'Con inversión del sujeto pasivo la factura es completa, sin cuota y con el NIF del destinatario'); END;

PRAGMA legacy_alter_table = ON;
CREATE TABLE obra_certificacion_nueva (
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
    -- 0: sin cuota, con inversión del sujeto pasivo (R6).
    tipo_iva_bp         INTEGER NOT NULL CHECK (tipo_iva_bp IN (0, 1000, 2100)),
    cuota_cent          INTEGER NOT NULL CHECK (cuota_cent >= 0),
    total_cent          INTEGER NOT NULL,
    iva_propuesto_bp    INTEGER NOT NULL CHECK (iva_propuesto_bp IN (0, 1000, 2100)),
    iva_motivo          TEXT CHECK (iva_motivo IS NULL OR length(iva_motivo) BETWEEN 5 AND 300),
    requisitos          TEXT NOT NULL,
    material_cent       INTEGER NOT NULL CHECK (material_cent >= 0),
    documento           TEXT NOT NULL,
    documento_sha256    TEXT NOT NULL CHECK (length(documento_sha256) = 64),
    persona_id          INTEGER NOT NULL REFERENCES persona(id),
    creado              TEXT NOT NULL,
    inversion_sp        INTEGER NOT NULL DEFAULT 0 CHECK (inversion_sp IN (0, 1)),
    UNIQUE (obra_id, numero),
    CHECK (periodo_desde <= periodo_hasta),
    CHECK (origen_cent = anterior_cent + base_cent),
    CHECK (total_cent = base_cent + cuota_cent),
    CHECK (tipo_iva_bp = iva_propuesto_bp OR iva_motivo IS NOT NULL),
    -- Con inversión, tipo 0 y sin cuota; sin ella, 10 % o 21 %. La inversión no se elige con un motivo: va o no va.
    CHECK ((inversion_sp = 1) = (tipo_iva_bp = 0)),
    CHECK ((inversion_sp = 1) = (iva_propuesto_bp = 0)),
    CHECK (inversion_sp = 0 OR cuota_cent = 0)
);
INSERT INTO obra_certificacion_nueva (id, obra_id, presupuesto_id, numero, factura_id, periodo_desde, periodo_hasta,
    origen_cent, anterior_cent, base_cent, tipo_iva_bp, cuota_cent, total_cent, iva_propuesto_bp, iva_motivo,
    requisitos, material_cent, documento, documento_sha256, persona_id, creado, inversion_sp)
SELECT id, obra_id, presupuesto_id, numero, factura_id, periodo_desde, periodo_hasta, origen_cent, anterior_cent,
    base_cent, tipo_iva_bp, cuota_cent, total_cent, iva_propuesto_bp, iva_motivo, requisitos, material_cent,
    documento, documento_sha256, persona_id, creado, 0 FROM obra_certificacion;
DROP TABLE obra_certificacion;
ALTER TABLE obra_certificacion_nueva RENAME TO obra_certificacion;
PRAGMA legacy_alter_table = OFF;

CREATE INDEX obra_certificacion_obra ON obra_certificacion (obra_id, numero);
-- La factura de la certificación es completa, del mismo cliente, por la misma base, cuota y tipo, y con la misma
-- inversión del sujeto pasivo.
CREATE TRIGGER obra_certificacion_de_factura BEFORE INSERT ON obra_certificacion
WHEN NOT EXISTS (SELECT 1 FROM factura f JOIN obra o ON o.id = NEW.obra_id
                 WHERE f.id = NEW.factura_id AND f.tipo = 'completa' AND f.cliente_id = o.cliente_id
                   AND f.base_cent = NEW.base_cent AND f.cuota_cent = NEW.cuota_cent
                   AND f.tipo_iva_bp = NEW.tipo_iva_bp AND f.exento_cent = 0 AND f.inversion_sp = NEW.inversion_sp)
BEGIN SELECT RAISE(ABORT, 'La factura de la certificación no cuadra con ella'); END;
CREATE TRIGGER obra_certificacion_del_aceptado BEFORE INSERT ON obra_certificacion
WHEN NOT EXISTS (SELECT 1 FROM obra_presupuesto WHERE id = NEW.presupuesto_id AND obra_id = NEW.obra_id
                 AND estado = 'aceptado')
BEGIN SELECT RAISE(ABORT, 'Se certifica sobre el presupuesto aceptado de la obra'); END;
-- Con inversión solo si lo último apuntado de la obra dice que aplica; sin ella, solo si no lo dice.
CREATE TRIGGER obra_certificacion_isp_apuntada BEFORE INSERT ON obra_certificacion
WHEN NEW.inversion_sp <> IFNULL((SELECT aplica FROM obra_isp WHERE obra_id = NEW.obra_id ORDER BY id DESC LIMIT 1), 0)
BEGIN SELECT RAISE(ABORT, 'La inversión del sujeto pasivo de la certificación no es la apuntada en la obra'); END;
CREATE TRIGGER obra_certificacion_sin_cambios BEFORE UPDATE ON obra_certificacion
BEGIN SELECT RAISE(ABORT, 'Una certificación emitida no cambia: se rectifica su factura'); END;
CREATE TRIGGER obra_certificacion_sin_borrar BEFORE DELETE ON obra_certificacion
BEGIN SELECT RAISE(ABORT, 'Una certificación emitida no se borra: se rectifica su factura'); END;
