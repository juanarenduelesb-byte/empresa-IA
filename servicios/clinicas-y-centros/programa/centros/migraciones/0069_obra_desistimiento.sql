-- Migración 0069: Reformas, el derecho a desistir del consumidor que firma fuera del local (repaso del 22/12/2026;
-- RDLeg 1/2007, arts. 92.2.a, 93.f, 97, 99.3, 102.1 y 104.a, leídos en el BOE; copia en
-- servicios/empresas-y-autonomos/presupuestos/normativa.md y servicios/oficios/reformas/normativa.md).
-- `contrato`: quién contrata y dónde firma, dicho al presentar. `desistimiento`: el texto que llevó el documento, tal
-- cual. `empezar_antes`: si al firmar pidió que se empiece antes de que acabe su plazo. Los presupuestos de antes se
-- quedan con las tres vacías y su documento no cambia.
ALTER TABLE obra_presupuesto ADD COLUMN contrato TEXT
    CHECK (contrato IS NULL OR contrato IN ('empresa', 'local', 'fuera', 'visita', 'urgente', 'sustancial'));
ALTER TABLE obra_presupuesto ADD COLUMN desistimiento TEXT CHECK (desistimiento IS NULL OR length(desistimiento) > 20);
ALTER TABLE obra_presupuesto ADD COLUMN empezar_antes INTEGER CHECK (empezar_antes IS NULL OR empezar_antes IN (0, 1));
CREATE TRIGGER obra_presupuesto_contrato_sin_cambios BEFORE UPDATE ON obra_presupuesto
WHEN NEW.contrato IS NOT OLD.contrato OR NEW.desistimiento IS NOT OLD.desistimiento
     OR (NEW.empezar_antes IS NOT OLD.empezar_antes AND NOT (OLD.estado = 'presentado' AND NEW.estado = 'aceptado'))
BEGIN SELECT RAISE(ABORT, 'Quién contrata y lo que se le dijo de su derecho a desistir no cambia'); END;
CREATE TRIGGER obra_presupuesto_contrato_al_presentar BEFORE INSERT ON obra_presupuesto
WHEN NEW.empezar_antes IS NOT NULL OR (NEW.contrato IN ('fuera', 'visita', 'urgente') AND NEW.desistimiento IS NULL)
BEGIN SELECT RAISE(ABORT, 'El presupuesto a un consumidor fuera del local lleva su derecho a desistir'); END;
