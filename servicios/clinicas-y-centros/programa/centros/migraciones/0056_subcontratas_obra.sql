-- Migración 0056: Reformas, subcontratas por obra (R7, 16/12/2026; RE14 de servicios/oficios/TERMINADO.md). Perfil
-- `reformas` del programa de centros (D-051). Se aplica a todos los centros, pero solo Reformas usa lo nuevo.
--
-- 1. Subcontrata de una obra (`obra_subcontrata`): a quién se encarga una parte de la obra, qué hace (sus partidas de
--    lo aceptado, `obra_subcontrata_partida`), su presupuesto aceptado (número, fecha, importe sin IVA y cuándo se
--    aceptó) y cuándo empieza. Con lo que pide la Ley 32/2006 (leída en el BOE el 16/12/2026, texto en
--    servicios/oficios/reformas/normativa.md): su nivel de subcontratación (arts. 3.i y 5.2) y quién dirige su trabajo
--    en la obra (art. 8.1); si es una empresa o un trabajador autónomo sin trabajadores (art. 3.g y 5.2.e); la
--    certificación de su inscripción en el Registro de Empresas Acreditadas (art. 4.2.b y 7.1; RD 1109/2007, art. 6.3
--    y 6.4) y cuándo se anotó en el Libro de Subcontratación o se comunicó al contratista (Ley 32/2006, arts. 7.1 y 8.1;
--    RD 1109/2007, art. 15.2). El cuarto nivel solo con la aprobación de la dirección facultativa (art. 5.3).
--    Lo apuntado no cambia ni se borra; solo se anula con el motivo, y no si tiene facturas vigentes. Lo del REA y el
--    Libro se completa después, una vez (de vacío a dato).
-- 2. Las facturas de las subcontratas (`obra_gasto`, migración 0053) pueden ir a su subcontrata (`subcontrata_id`):
--    misma obra, tipo «subcontrata» y la subcontrata sin anular. El gasto sigue sin cambiar: solo se anula.

CREATE TABLE obra_subcontrata (
    id                  INTEGER PRIMARY KEY,
    obra_id             INTEGER NOT NULL REFERENCES obra(id),
    proveedor_id        INTEGER REFERENCES proveedor(id),
    nombre              TEXT NOT NULL CHECK (length(nombre) BETWEEN 2 AND 120),
    nif                 TEXT CHECK (nif IS NULL OR length(nif) BETWEEN 5 AND 20),
    -- Ley 32/2006, art. 3.f y 3.g: empresa subcontratista o trabajador autónomo (sin trabajadores en la obra).
    forma               TEXT NOT NULL CHECK (forma IN ('empresa', 'autonomo')),
    objeto              TEXT NOT NULL CHECK (length(objeto) BETWEEN 2 AND 200),
    -- Art. 8.1: la persona que ejerce las facultades de organización y dirección de cada subcontratista.
    responsable         TEXT NOT NULL CHECK (length(responsable) BETWEEN 2 AND 120),
    -- Art. 3.i y 5.2: 1 = su comitente es el contratista; 4 solo con la aprobación de la dirección facultativa (5.3).
    nivel               INTEGER NOT NULL CHECK (nivel BETWEEN 1 AND 4),
    excepcional_nota    TEXT CHECK (excepcional_nota IS NULL OR length(excepcional_nota) BETWEEN 10 AND 300),
    excepcional_fecha   TEXT CHECK (excepcional_fecha IS NULL
                                    OR excepcional_fecha GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]'),
    presupuesto_numero  TEXT NOT NULL CHECK (length(presupuesto_numero) BETWEEN 1 AND 60),
    presupuesto_fecha   TEXT NOT NULL CHECK (presupuesto_fecha GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]'),
    importe_cent        INTEGER NOT NULL CHECK (importe_cent BETWEEN 1 AND 10000000000),
    aceptado_el         TEXT NOT NULL CHECK (aceptado_el GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]'),
    inicio              TEXT NOT NULL CHECK (inicio GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]'),
    -- RD 1109/2007, art. 6.3 y 6.4: certificación de la inscripción en el REA, pedida en el mes antes del inicio.
    rea_numero          TEXT CHECK (rea_numero IS NULL OR length(rea_numero) BETWEEN 3 AND 40),
    rea_solicitada      TEXT CHECK (rea_solicitada IS NULL
                                    OR rea_solicitada GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]'),
    -- RD 1109/2007, art. 15.2 (anotada en el Libro antes del inicio) o Ley 32/2006, art. 7.1 (comunicada al
    -- contratista, si la empresa es a su vez subcontratista).
    libro_el            TEXT CHECK (libro_el IS NULL OR libro_el GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]'),
    persona_id          INTEGER NOT NULL REFERENCES persona(id),
    momento             TEXT NOT NULL,
    anulado_por         INTEGER REFERENCES persona(id),
    anulado_en          TEXT,
    nota_anulacion      TEXT CHECK (nota_anulacion IS NULL OR length(nota_anulacion) BETWEEN 3 AND 300),
    CHECK ((anulado_por IS NULL) = (anulado_en IS NULL) AND (anulado_por IS NULL) = (nota_anulacion IS NULL)),
    CHECK ((rea_numero IS NULL) = (rea_solicitada IS NULL)),
    CHECK (presupuesto_fecha <= aceptado_el),
    CHECK ((nivel = 4) = (excepcional_nota IS NOT NULL) AND (excepcional_nota IS NULL) = (excepcional_fecha IS NULL))
);
CREATE INDEX obra_subcontrata_obra ON obra_subcontrata (obra_id, inicio);
CREATE TRIGGER obra_subcontrata_sin_borrar BEFORE DELETE ON obra_subcontrata
BEGIN SELECT RAISE(ABORT, 'Una subcontrata apuntada no se borra: se anula'); END;
-- Lo apuntado no cambia. El REA y el Libro pasan una vez de vacío a dato; anular, una vez.
CREATE TRIGGER obra_subcontrata_fija BEFORE UPDATE ON obra_subcontrata
WHEN OLD.anulado_por IS NOT NULL
  OR NEW.obra_id IS NOT OLD.obra_id OR NEW.proveedor_id IS NOT OLD.proveedor_id OR NEW.nombre IS NOT OLD.nombre
  OR NEW.nif IS NOT OLD.nif OR NEW.forma IS NOT OLD.forma OR NEW.objeto IS NOT OLD.objeto
  OR NEW.responsable IS NOT OLD.responsable OR NEW.nivel IS NOT OLD.nivel
  OR NEW.excepcional_nota IS NOT OLD.excepcional_nota OR NEW.excepcional_fecha IS NOT OLD.excepcional_fecha
  OR NEW.presupuesto_numero IS NOT OLD.presupuesto_numero OR NEW.presupuesto_fecha IS NOT OLD.presupuesto_fecha
  OR NEW.importe_cent IS NOT OLD.importe_cent OR NEW.aceptado_el IS NOT OLD.aceptado_el
  OR NEW.inicio IS NOT OLD.inicio OR NEW.persona_id IS NOT OLD.persona_id OR NEW.momento IS NOT OLD.momento
  OR (OLD.rea_numero IS NOT NULL AND (NEW.rea_numero IS NOT OLD.rea_numero
                                      OR NEW.rea_solicitada IS NOT OLD.rea_solicitada))
  OR (OLD.libro_el IS NOT NULL AND NEW.libro_el IS NOT OLD.libro_el)
BEGIN SELECT RAISE(ABORT, 'Una subcontrata apuntada no cambia: se anula con el motivo y se apunta otra'); END;
-- No se anula con facturas vigentes: se anulan antes.
CREATE TRIGGER obra_subcontrata_anular_sin_facturas BEFORE UPDATE OF anulado_por ON obra_subcontrata
WHEN NEW.anulado_por IS NOT NULL AND EXISTS (SELECT 1 FROM obra_gasto g WHERE g.subcontrata_id = OLD.id
                                             AND g.anulado_por IS NULL)
BEGIN SELECT RAISE(ABORT, 'La subcontrata tiene facturas vigentes: anúlalas antes'); END;

CREATE TABLE obra_subcontrata_partida (
    subcontrata_id      INTEGER NOT NULL REFERENCES obra_subcontrata(id),
    linea_id            INTEGER NOT NULL REFERENCES obra_presupuesto_linea(id),
    PRIMARY KEY (subcontrata_id, linea_id)
);
CREATE TRIGGER obra_subcontrata_partida_sin_cambios BEFORE UPDATE ON obra_subcontrata_partida
BEGIN SELECT RAISE(ABORT, 'Las partidas de una subcontrata no cambian'); END;
CREATE TRIGGER obra_subcontrata_partida_sin_borrar BEFORE DELETE ON obra_subcontrata_partida
BEGIN SELECT RAISE(ABORT, 'Las partidas de una subcontrata no se borran'); END;

ALTER TABLE obra_gasto ADD COLUMN subcontrata_id INTEGER REFERENCES obra_subcontrata(id);
-- La factura de una subcontrata va a una subcontrata vigente de la misma obra.
CREATE TRIGGER obra_gasto_subcontrata BEFORE INSERT ON obra_gasto
WHEN NEW.subcontrata_id IS NOT NULL AND (NEW.tipo != 'subcontrata' OR NOT EXISTS (
    SELECT 1 FROM obra_subcontrata s WHERE s.id = NEW.subcontrata_id AND s.obra_id = NEW.obra_id
                                       AND s.anulado_por IS NULL))
BEGIN SELECT RAISE(ABORT, 'La factura de una subcontrata va a una subcontrata vigente de la misma obra'); END;
-- El gasto sigue sin cambiar (migración 0053): se añade la columna nueva a la lista.
DROP TRIGGER obra_gasto_fijo;
CREATE TRIGGER obra_gasto_fijo BEFORE UPDATE ON obra_gasto
WHEN OLD.anulado_por IS NOT NULL OR NEW.anulado_por IS NULL
  OR NEW.obra_id IS NOT OLD.obra_id OR NEW.tipo IS NOT OLD.tipo OR NEW.proveedor_id IS NOT OLD.proveedor_id
  OR NEW.proveedor_nombre IS NOT OLD.proveedor_nombre OR NEW.concepto IS NOT OLD.concepto
  OR NEW.factura_numero IS NOT OLD.factura_numero OR NEW.factura_fecha IS NOT OLD.factura_fecha
  OR NEW.importe_cent IS NOT OLD.importe_cent OR NEW.linea_id IS NOT OLD.linea_id
  OR NEW.persona_id IS NOT OLD.persona_id OR NEW.momento IS NOT OLD.momento
  OR NEW.subcontrata_id IS NOT OLD.subcontrata_id
BEGIN SELECT RAISE(ABORT, 'Un gasto apuntado no cambia: se anula con el motivo y se apunta otro'); END;
