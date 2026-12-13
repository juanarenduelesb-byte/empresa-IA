-- Migración 0039: Taller, recambios (T8, 13/12/2026; TA14 de TERMINADO.md).
-- Se aplica a todos los centros, pero solo el taller usa estas tablas: en los demás se quedan vacías.
--
-- - Proveedores (`proveedor`): a quién se piden las piezas. El nombre no cambia (los pedidos lo citan) y no se
--   borran: se dan de baja (`activo = 0`).
-- - Pedidos (`pedido_pieza`): uno por cada pieza (trabajo de tipo `pieza`) de una orden, a un proveedor, con la
--   cantidad de la pieza. Estados: pedido → recibido (llega con su factura: número, fecha y coste por unidad sin IVA)
--   o pedido → anulado (con su motivo). Una pieza tiene como mucho un pedido vivo (pedido o recibido); si se anula, se
--   puede volver a pedir. Lo pedido y lo recibido no cambian ni se borran: es lo que justifica de dónde salió la pieza
--   y a qué precio. Que la pieza esté aceptada (o con la renuncia firmada) lo comprueba `recambios_taller.py`.

CREATE TABLE proveedor (
    id              INTEGER PRIMARY KEY,
    nombre          TEXT NOT NULL UNIQUE CHECK (length(nombre) BETWEEN 2 AND 120),
    nif             TEXT CHECK (nif IS NULL OR length(nif) BETWEEN 1 AND 20),
    telefono        TEXT CHECK (telefono IS NULL OR length(telefono) BETWEEN 1 AND 30),
    email           TEXT CHECK (email IS NULL OR length(email) BETWEEN 3 AND 200),
    nota            TEXT CHECK (nota IS NULL OR length(nota) BETWEEN 1 AND 300),
    activo          INTEGER NOT NULL DEFAULT 1 CHECK (activo IN (0, 1)),
    persona_id      INTEGER NOT NULL REFERENCES persona(id),
    creado          TEXT NOT NULL
);
CREATE TRIGGER proveedor_sin_borrar BEFORE DELETE ON proveedor
BEGIN SELECT RAISE(ABORT, 'Los proveedores no se borran: se dan de baja'); END;
CREATE TRIGGER proveedor_mismo_nombre BEFORE UPDATE OF nombre ON proveedor
WHEN NEW.nombre IS NOT OLD.nombre
BEGIN SELECT RAISE(ABORT, 'El nombre de un proveedor no cambia: los pedidos lo citan'); END;

CREATE TABLE pedido_pieza (
    id              INTEGER PRIMARY KEY,
    orden_id        INTEGER NOT NULL REFERENCES orden(id),
    trabajo_id      INTEGER NOT NULL REFERENCES orden_trabajo(id),
    proveedor_id    INTEGER NOT NULL REFERENCES proveedor(id),
    referencia      TEXT CHECK (referencia IS NULL OR length(referencia) BETWEEN 1 AND 60),
    cantidad        INTEGER NOT NULL CHECK (cantidad BETWEEN 1 AND 999),
    llegada_prevista TEXT CHECK (llegada_prevista IS NULL
                                 OR llegada_prevista GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]'),
    estado          TEXT NOT NULL DEFAULT 'pedido' CHECK (estado IN ('pedido', 'recibido', 'anulado')),
    pedido_por      INTEGER NOT NULL REFERENCES persona(id),
    pedido_en       TEXT NOT NULL,
    recibido_por    INTEGER REFERENCES persona(id),
    recibido_en     TEXT,
    factura_numero  TEXT CHECK (factura_numero IS NULL OR length(factura_numero) BETWEEN 1 AND 60),
    factura_fecha   TEXT CHECK (factura_fecha IS NULL
                                OR factura_fecha GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]'),
    coste_unit_cent INTEGER CHECK (coste_unit_cent IS NULL OR coste_unit_cent BETWEEN 0 AND 100000000),
    anulado_por     INTEGER REFERENCES persona(id),
    anulado_en      TEXT,
    nota_anulacion  TEXT CHECK (nota_anulacion IS NULL OR length(nota_anulacion) BETWEEN 3 AND 300),
    -- Recibido: con quién, cuándo y su factura entera. Anulado: con quién, cuándo y por qué.
    CHECK (estado != 'recibido' OR (recibido_por IS NOT NULL AND recibido_en IS NOT NULL AND factura_numero IS NOT NULL
                                    AND factura_fecha IS NOT NULL AND coste_unit_cent IS NOT NULL)),
    CHECK (estado != 'anulado' OR (anulado_por IS NOT NULL AND anulado_en IS NOT NULL AND nota_anulacion IS NOT NULL))
);
CREATE INDEX pedido_pieza_orden ON pedido_pieza (orden_id, id);
CREATE INDEX pedido_pieza_estado ON pedido_pieza (estado, pedido_en);
CREATE UNIQUE INDEX pedido_pieza_uno_vivo ON pedido_pieza (trabajo_id) WHERE estado != 'anulado';
CREATE TRIGGER pedido_pieza_sin_borrar BEFORE DELETE ON pedido_pieza
BEGIN SELECT RAISE(ABORT, 'Los pedidos de piezas no se borran: se anulan'); END;
CREATE TRIGGER pedido_pieza_solo_piezas BEFORE INSERT ON pedido_pieza
WHEN NOT EXISTS (SELECT 1 FROM orden_trabajo WHERE id = NEW.trabajo_id AND orden_id = NEW.orden_id AND tipo = 'pieza'
                 AND estado != 'rechazado')
     OR NEW.estado != 'pedido'
BEGIN SELECT RAISE(ABORT, 'Se pide una pieza de la orden que no esté rechazada, y empieza como pedida'); END;
CREATE TRIGGER pedido_pieza_cerrado BEFORE UPDATE ON pedido_pieza
WHEN OLD.estado != 'pedido'
BEGIN SELECT RAISE(ABORT, 'Un pedido recibido o anulado ya no cambia'); END;
CREATE TRIGGER pedido_pieza_lo_pedido BEFORE UPDATE OF orden_id, trabajo_id, proveedor_id, referencia, cantidad,
    llegada_prevista, pedido_por, pedido_en ON pedido_pieza
WHEN NEW.orden_id IS NOT OLD.orden_id OR NEW.trabajo_id IS NOT OLD.trabajo_id
     OR NEW.proveedor_id IS NOT OLD.proveedor_id OR NEW.referencia IS NOT OLD.referencia
     OR NEW.cantidad IS NOT OLD.cantidad OR NEW.llegada_prevista IS NOT OLD.llegada_prevista
     OR NEW.pedido_por IS NOT OLD.pedido_por OR NEW.pedido_en IS NOT OLD.pedido_en
BEGIN SELECT RAISE(ABORT, 'Lo pedido no cambia: anula el pedido y pide otra vez'); END;
