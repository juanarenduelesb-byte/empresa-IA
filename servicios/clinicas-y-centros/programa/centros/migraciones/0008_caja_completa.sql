-- Migración 0008: caja completa (B1, 04/12/2026).
-- Anular un ticket con motivo (devuelve stock y sesiones de bono), datos fiscales del cliente para la factura
-- completa, gastar una sesión de bono sin cita (en la caja) y bonos anulados.

-- Anulación del ticket: quién, cuándo y por qué. Un ticket anulado no vuelve atrás ni se borra.
ALTER TABLE ticket ADD COLUMN anulado_en TEXT;
ALTER TABLE ticket ADD COLUMN anulado_por INTEGER REFERENCES persona(id);
ALTER TABLE ticket ADD COLUMN motivo_anulacion TEXT;

CREATE TRIGGER ticket_anulacion_completa BEFORE UPDATE OF anulado ON ticket
WHEN NEW.anulado = 1 AND (NEW.anulado_en IS NULL OR NEW.anulado_por IS NULL
                          OR length(trim(IFNULL(NEW.motivo_anulacion, ''))) < 5)
BEGIN SELECT RAISE(ABORT, 'Un ticket se anula con fecha, persona y motivo'); END;

CREATE TRIGGER ticket_anulado_fijo BEFORE UPDATE ON ticket WHEN OLD.anulado = 1
BEGIN SELECT RAISE(ABORT, 'Un ticket anulado no se cambia'); END;

CREATE TRIGGER ticket_sin_borrar BEFORE DELETE ON ticket
BEGIN SELECT RAISE(ABORT, 'Los tickets no se borran: se anulan'); END;

-- Datos fiscales del cliente (nombre o razón social, NIF y dirección) para la factura completa.
ALTER TABLE cliente ADD COLUMN fiscal_nombre TEXT;
ALTER TABLE cliente ADD COLUMN fiscal_nif TEXT;
ALTER TABLE cliente ADD COLUMN fiscal_direccion TEXT;

-- Un bono vendido en un ticket que se anula queda anulado (solo si no se ha gastado ninguna sesión).
ALTER TABLE bono ADD COLUMN anulado INTEGER NOT NULL DEFAULT 0 CHECK (anulado IN (0, 1));

-- Sesiones de bono: la cita pasa a ser opcional (se puede gastar una sesión desde la caja sin cita) y cada uso
-- apunta el ticket que la gastó, para devolverla si el ticket se anula.
CREATE TABLE bono_uso_nuevo (
    id              INTEGER PRIMARY KEY,
    bono_id         INTEGER NOT NULL REFERENCES bono(id),
    cita_id         INTEGER UNIQUE REFERENCES cita(id),
    ticket_id       INTEGER REFERENCES ticket(id),
    fecha           TEXT NOT NULL
);
INSERT INTO bono_uso_nuevo (id, bono_id, cita_id, ticket_id, fecha)
SELECT u.id, u.bono_id, u.cita_id,
       (SELECT l.ticket_id FROM linea_ticket l JOIN ticket t ON t.id = l.ticket_id
         WHERE l.cita_id = u.cita_id AND l.bono_id = u.bono_id ORDER BY t.anulado, l.id LIMIT 1),
       u.fecha
  FROM bono_uso u;
DROP TABLE bono_uso;
ALTER TABLE bono_uso_nuevo RENAME TO bono_uso;
CREATE INDEX bono_uso_ticket ON bono_uso (ticket_id);

-- Movimientos de stock: nuevo motivo «anulacion» (lo que vuelve al anular un ticket con productos).
CREATE TABLE movimiento_stock_nuevo (
    id              INTEGER PRIMARY KEY,
    producto_id     INTEGER NOT NULL REFERENCES producto(id),
    cantidad        INTEGER NOT NULL CHECK (cantidad != 0),
    motivo          TEXT NOT NULL CHECK (motivo IN ('entrada', 'venta', 'ajuste', 'anulacion')),
    stock_despues   INTEGER NOT NULL CHECK (stock_despues >= 0),
    persona_id      INTEGER NOT NULL REFERENCES persona(id),
    ticket_id       INTEGER REFERENCES ticket(id),
    nota            TEXT,
    momento         TEXT NOT NULL
);
INSERT INTO movimiento_stock_nuevo (id, producto_id, cantidad, motivo, stock_despues, persona_id, ticket_id, nota,
                                    momento)
SELECT id, producto_id, cantidad, motivo, stock_despues, persona_id, ticket_id, nota, momento FROM movimiento_stock;
DROP TABLE movimiento_stock;
ALTER TABLE movimiento_stock_nuevo RENAME TO movimiento_stock;
CREATE INDEX movimiento_stock_producto ON movimiento_stock (producto_id, id);
CREATE TRIGGER movimiento_stock_sin_cambios BEFORE UPDATE ON movimiento_stock
BEGIN SELECT RAISE(ABORT, 'Los movimientos de stock no se modifican'); END;
CREATE TRIGGER movimiento_stock_sin_borrar BEFORE DELETE ON movimiento_stock
BEGIN SELECT RAISE(ABORT, 'Los movimientos de stock no se borran'); END;
