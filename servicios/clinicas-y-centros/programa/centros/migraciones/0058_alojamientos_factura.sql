-- Migración 0058: Alojamientos, la factura de la estancia con su IVA (A7, 18/12/2026; AL6 y AL16 de
-- servicios/oficios/TERMINADO.md). Normas leídas en el BOE el 18/12/2026 (copia en
-- servicios/oficios/alojamientos/normativa.md, §1 bis y §1 quater):
--
-- 1. `unidad_iva`: lo que el dueño dice de cada unidad para el IVA (Ley 37/1992, art. 20.Uno.23.º e', en la redacción
--    del RDL 29/2026, art. 7.Uno, desde el 1/12/2026): si está **amueblada**, si el dueño se obliga a prestar
--    **servicios complementarios propios de la industria hotelera** (restaurante, limpieza, lavado de ropa u otros
--    análogos) y cuáles, y si es donde el dueño tiene su **residencia habitual**. No se cambia ni se borra: cada
--    cambio es una fila nueva, la última vale (así queda quién lo dijo y cuándo).
-- 2. `reserva_factura`: la factura de una reserva (la de la caja, `factura`, migración 0005, con su serie y su
--    numeración) con el régimen de IVA elegido, el que proponía el programa con sus requisitos y, si no coinciden, el
--    motivo. Como mucho una vigente por reserva (la rectificada ya no cuenta). No cambia ni se borra: se rectifica la
--    factura.

CREATE TABLE unidad_iva (
    id                  INTEGER PRIMARY KEY,
    unidad_id           INTEGER NOT NULL REFERENCES unidad(id),
    amueblada           INTEGER NOT NULL CHECK (amueblada IN (0, 1)),
    servicios_hoteleros INTEGER NOT NULL CHECK (servicios_hoteleros IN (0, 1)),
    servicios           TEXT CHECK (servicios IS NULL OR length(servicios) BETWEEN 3 AND 300),
    residencia_dueno    INTEGER NOT NULL CHECK (residencia_dueno IN (0, 1)),
    persona_id          INTEGER NOT NULL REFERENCES persona(id),
    momento             TEXT NOT NULL,
    CHECK ((servicios_hoteleros = 1) = (servicios IS NOT NULL))
);
CREATE INDEX unidad_iva_unidad ON unidad_iva (unidad_id, id);
CREATE TRIGGER unidad_iva_sin_cambios BEFORE UPDATE ON unidad_iva
BEGIN SELECT RAISE(ABORT, 'Lo dicho del IVA de una unidad no se cambia: se apunta otra vez'); END;
CREATE TRIGGER unidad_iva_sin_borrar BEFORE DELETE ON unidad_iva
BEGIN SELECT RAISE(ABORT, 'Lo dicho del IVA de una unidad no se borra: se apunta otra vez'); END;

CREATE TABLE reserva_factura (
    id                  INTEGER PRIMARY KEY,
    reserva_id          INTEGER NOT NULL REFERENCES reserva(id),
    reserva_version     INTEGER NOT NULL CHECK (reserva_version >= 1),
    factura_id          INTEGER NOT NULL UNIQUE REFERENCES factura(id),
    -- exenta: art. 20.Uno.23.º (tipo 0, todo en `exento_cent`); reducido: art. 91.Uno.2.2.º (10 %); general: 21 %.
    regimen             TEXT NOT NULL CHECK (regimen IN ('exenta', 'reducido', 'general')),
    propuesto           TEXT CHECK (propuesto IS NULL OR propuesto IN ('exenta', 'reducido', 'general')),
    motivo              TEXT CHECK (motivo IS NULL OR length(motivo) BETWEEN 5 AND 300),
    requisitos          TEXT NOT NULL,
    noches              INTEGER NOT NULL CHECK (noches >= 1),
    documento           TEXT NOT NULL,
    documento_sha256    TEXT NOT NULL CHECK (length(documento_sha256) = 64),
    persona_id          INTEGER NOT NULL REFERENCES persona(id),
    creado              TEXT NOT NULL,
    -- Si no se elige lo propuesto (o no había propuesta), el motivo queda escrito.
    CHECK (regimen = propuesto OR motivo IS NOT NULL)
);
CREATE INDEX reserva_factura_reserva ON reserva_factura (reserva_id);
-- La factura es de la misma persona que la reserva, no es rectificativa y cuadra con el régimen: exenta sin base ni
-- cuota; 10 % o 21 % sin nada exento.
CREATE TRIGGER reserva_factura_cuadra BEFORE INSERT ON reserva_factura
WHEN NOT EXISTS (SELECT 1 FROM factura f JOIN reserva r ON r.id = NEW.reserva_id
                 WHERE f.id = NEW.factura_id AND f.tipo IN ('simplificada', 'completa')
                 AND f.cliente_id = r.cliente_id AND r.estado = 'confirmada' AND f.inversion_sp = 0
                 AND ((NEW.regimen = 'exenta' AND f.tipo_iva_bp = 0 AND f.base_cent = 0 AND f.cuota_cent = 0)
                      OR (NEW.regimen = 'reducido' AND f.tipo_iva_bp = 1000 AND f.exento_cent = 0)
                      OR (NEW.regimen = 'general' AND f.tipo_iva_bp = 2100 AND f.exento_cent = 0)))
BEGIN SELECT RAISE(ABORT, 'La factura de la estancia no cuadra con la reserva o con su IVA'); END;
CREATE TRIGGER reserva_factura_una_vigente BEFORE INSERT ON reserva_factura
WHEN EXISTS (SELECT 1 FROM reserva_factura x WHERE x.reserva_id = NEW.reserva_id
             AND NOT EXISTS (SELECT 1 FROM factura r WHERE r.rectifica_id = x.factura_id))
BEGIN SELECT RAISE(ABORT, 'La reserva ya tiene una factura vigente: rectifícala antes'); END;
CREATE TRIGGER reserva_factura_sin_cambios BEFORE UPDATE ON reserva_factura
BEGIN SELECT RAISE(ABORT, 'La factura de una estancia no cambia: se rectifica'); END;
CREATE TRIGGER reserva_factura_sin_borrar BEFORE DELETE ON reserva_factura
BEGIN SELECT RAISE(ABORT, 'La factura de una estancia no se borra: se rectifica'); END;
