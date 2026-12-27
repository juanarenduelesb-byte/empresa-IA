-- Migración 0086: la bandeja de facturas de proveedores (E3, 25/12/2026; FA2 a FA4 y LI1 a LI3 de los TERMINADO.md de
-- empresas-y-autonomos y complementos-ia; D-066, propuesta). Solo la usa quien tenga el módulo `facturas`.
--
-- Cada documento entra una vez (por su huella), arrastrado o desde la carpeta vigilada, y espera a que una persona lo
-- apunte como gasto o lo descarte con su motivo. `lectura` es lo que propuso el lector, si lo hay: nunca se apunta solo.
CREATE TABLE factura_recibida (
    id              INTEGER PRIMARY KEY,
    nombre          TEXT NOT NULL CHECK (length(nombre) BETWEEN 1 AND 200),
    sha256          TEXT NOT NULL UNIQUE CHECK (length(sha256) = 64),
    mime            TEXT NOT NULL,
    tamano          INTEGER NOT NULL CHECK (tamano > 0),
    origen          TEXT NOT NULL CHECK (origen IN ('subida', 'carpeta')),
    llegada         TEXT NOT NULL,
    persona_id      INTEGER REFERENCES persona(id),  -- quién la subió; de la carpeta, nadie
    lectura         TEXT,  -- JSON con lo que propuso el lector
    lectura_de      TEXT CHECK (lectura_de IS NULL OR length(lectura_de) BETWEEN 1 AND 80),
    estado          TEXT NOT NULL DEFAULT 'pendiente' CHECK (estado IN ('pendiente', 'apuntada', 'descartada')),
    gasto_id        INTEGER REFERENCES gestion_gasto(id),
    motivo          TEXT CHECK (motivo IS NULL OR length(motivo) BETWEEN 3 AND 200),
    decidida_en     TEXT,
    decidida_por    INTEGER REFERENCES persona(id),
    CHECK ((lectura IS NULL) = (lectura_de IS NULL)),
    CHECK ((estado = 'apuntada') = (gasto_id IS NOT NULL) AND (estado = 'descartada') = (motivo IS NOT NULL)),
    CHECK ((estado = 'pendiente') = (decidida_en IS NULL) AND (decidida_en IS NULL) = (decidida_por IS NULL))
);
CREATE INDEX factura_recibida_estado ON factura_recibida (estado, id);
CREATE TRIGGER factura_recibida_sin_cambios BEFORE UPDATE ON factura_recibida
WHEN NEW.id IS NOT OLD.id OR NEW.nombre IS NOT OLD.nombre OR NEW.sha256 IS NOT OLD.sha256 OR NEW.mime IS NOT OLD.mime
     OR NEW.tamano IS NOT OLD.tamano OR NEW.origen IS NOT OLD.origen OR NEW.llegada IS NOT OLD.llegada
     OR NEW.persona_id IS NOT OLD.persona_id
     -- Apuntada, solo vuelve a la bandeja si su gasto se anuló (corregirlo no lo anula: hay otro con su recepción).
     OR (OLD.estado = 'apuntada' AND (NEW.estado <> 'pendiente' OR EXISTS (
         SELECT 1 FROM gestion_gasto v JOIN gestion_gasto a ON a.recepcion = v.recepcion
         WHERE a.id = OLD.gasto_id AND v.anulado_en IS NULL)))
     OR (OLD.estado = 'descartada' AND NEW.estado <> 'pendiente')
BEGIN SELECT RAISE(ABORT, 'Un documento recibido no cambia: se apunta o se descarta'); END;
CREATE TRIGGER factura_recibida_sin_borrar BEFORE DELETE ON factura_recibida
BEGIN SELECT RAISE(ABORT, 'Un documento recibido no se borra: se descarta con su motivo'); END;
CREATE TRIGGER factura_recibida_sin_sustituir BEFORE INSERT ON factura_recibida
WHEN EXISTS (SELECT 1 FROM factura_recibida WHERE id = NEW.id OR sha256 = NEW.sha256)
BEGIN SELECT RAISE(ABORT, 'Ese documento ya está en la bandeja'); END;
