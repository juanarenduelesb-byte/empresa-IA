-- Migración 0036: Taller, orden de reparación (T5, 13/12/2026; TA8 y TA1 de TERMINADO.md, primera versión).
-- Se aplica a todos los centros, pero solo el taller usa estas tablas y columnas: en los demás se quedan vacías.
--
-- - Aceptación por partes (TA8): cada trabajo del presupuesto se acepta o se rechaza al firmar. Un trabajo aceptado
--   o rechazado ya no cambia de estado. El rechazo dice quién lo quitó: el cliente (no lo quiere) o el taller (lo
--   retiró antes de presentar). Lo que rechaza el cliente se ofrece en la siguiente visita de ese coche: la copia
--   apunta al trabajo del que viene (`viene_de_trabajo_id`), y cada trabajo rechazado se vuelve a ofrecer una vez.
-- - El presupuesto aceptado guarda el importe que se acepta (`aceptado_cent`): puede ser menos que el total.
-- - Entrega del coche (RD 1457/1986, art. 14.7.2 y 14.7.3): quién lo recoge, si enseña el resguardo (o el
--   presupuesto firmado, que hace de resguardo, art. 14.7) o, si lo ha perdido, cómo se identifica; su firma y el
--   documento con su huella. No cambia ni se borra. Que una orden solo pase a «entregado» con su entrega lo
--   comprueba `orden_taller.py`.

ALTER TABLE orden_trabajo ADD COLUMN rechazo TEXT CHECK (rechazo IS NULL OR rechazo IN ('cliente', 'taller'));
ALTER TABLE orden_trabajo ADD COLUMN viene_de_trabajo_id INTEGER REFERENCES orden_trabajo(id);
CREATE UNIQUE INDEX orden_trabajo_ofrecido_una_vez ON orden_trabajo (viene_de_trabajo_id)
    WHERE viene_de_trabajo_id IS NOT NULL;
CREATE TRIGGER orden_trabajo_decidido BEFORE UPDATE OF estado, rechazo ON orden_trabajo
WHEN (OLD.estado != 'propuesto' AND NEW.estado IS NOT OLD.estado) OR (OLD.rechazo IS NOT NULL
      AND NEW.rechazo IS NOT OLD.rechazo)
BEGIN SELECT RAISE(ABORT, 'Un trabajo aceptado o rechazado ya no cambia: apunta otro'); END;
CREATE TRIGGER orden_trabajo_rechazo_coherente BEFORE UPDATE OF estado, rechazo ON orden_trabajo
WHEN NEW.rechazo IS NOT NULL AND NEW.estado != 'rechazado'
BEGIN SELECT RAISE(ABORT, 'Solo un trabajo rechazado dice quién lo rechazó'); END;
CREATE TRIGGER orden_trabajo_viene_de BEFORE UPDATE OF viene_de_trabajo_id ON orden_trabajo
WHEN NEW.viene_de_trabajo_id IS NOT OLD.viene_de_trabajo_id
BEGIN SELECT RAISE(ABORT, 'Un trabajo apuntado no cambia: recházalo y apunta otro'); END;

ALTER TABLE orden_presupuesto ADD COLUMN aceptado_cent INTEGER CHECK (aceptado_cent IS NULL OR aceptado_cent >= 0);
CREATE TRIGGER orden_presupuesto_aceptado_importe BEFORE UPDATE OF estado ON orden_presupuesto
WHEN NEW.estado = 'aceptado' AND (NEW.aceptado_cent IS NULL OR NEW.aceptado_cent > NEW.total_cent)
BEGIN SELECT RAISE(ABORT, 'Un presupuesto aceptado dice qué importe se acepta'); END;

CREATE TABLE orden_entrega (
    orden_id            INTEGER PRIMARY KEY REFERENCES orden(id),
    sin_reparar         INTEGER NOT NULL CHECK (sin_reparar IN (0, 1)),
    acredita            TEXT NOT NULL CHECK (acredita IN ('documento', 'identificacion')),
    deposito_numero     TEXT CHECK (deposito_numero IS NULL OR deposito_numero GLOB '[PR][TD]-[0-9][0-9][0-9][0-9]-*'),
    identificacion      TEXT CHECK (identificacion IS NULL OR length(identificacion) BETWEEN 5 AND 300),
    recoge_nombre       TEXT NOT NULL CHECK (length(recoge_nombre) BETWEEN 2 AND 120),
    recoge_autorizado   INTEGER NOT NULL CHECK (recoge_autorizado IN (0, 1)),
    documento           TEXT NOT NULL,
    documento_sha256    TEXT NOT NULL CHECK (length(documento_sha256) = 64),
    firma_png           BLOB NOT NULL,
    firma_sha256        TEXT NOT NULL CHECK (length(firma_sha256) = 64),
    entregado_en        TEXT NOT NULL,
    persona_id          INTEGER NOT NULL REFERENCES persona(id),
    CHECK ((acredita = 'documento') = (deposito_numero IS NOT NULL)),
    CHECK ((acredita = 'identificacion') = (identificacion IS NOT NULL))
);
CREATE TRIGGER orden_entrega_sin_cambios BEFORE UPDATE ON orden_entrega
BEGIN SELECT RAISE(ABORT, 'La entrega firmada no cambia'); END;
CREATE TRIGGER orden_entrega_sin_borrar BEFORE DELETE ON orden_entrega
BEGIN SELECT RAISE(ABORT, 'La entrega firmada no se borra'); END;
