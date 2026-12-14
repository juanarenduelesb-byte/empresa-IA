-- Migración 0043: Taller, siniestros (T12, 14/12/2026; TA3 de TERMINADO.md).
-- Se aplica a todos los centros, pero solo el taller usa estas tablas: en los demás se quedan vacías.
--
-- El RD 1457/1986 (arts. 9, 14, 15 y 16, leídos del BOE) no habla de aseguradoras ni de peritos: lo que se guarda aquí
-- son los datos que apunta el taller, a mano. La única regla de la norma que se aplica es el 16.7 (devolver «las
-- cantidades percibidas en exceso [...] sobre los presupuestos aceptados»): lo que paguen la aseguradora y el cliente
-- juntos nunca pasa de lo aceptado. Eso lo comprueba `siniestro_taller.py`, que es quien reparte.
--
-- - Aseguradoras (`aseguradora`): a quién se le factura su parte. El nombre no cambia (los siniestros lo citan) y no se
--   borran: se dan de baja (`activa = 0`).
-- - Siniestro de una orden (`orden_siniestro`): uno por orden, con la aseguradora, el número de siniestro, la póliza,
--   el día del siniestro y el perito que lo lleva (nombre, empresa, teléfono, correo). No cambia ni se borra.
-- - Valoración del perito (`siniestro_valoracion`): el importe que da el perito (IVA incluido, como todos los precios
--   del programa) y la franquicia que paga el cliente, apuntados a mano con el perito, el día y su referencia. No
--   cambian ni se borran: si el perito amplía o corrige, se apunta otra y manda la última.
-- - Cómo se factura un siniestro (`siniestro_ajuste`, una fila, y su historia `siniestro_ajuste_historia`): lo dice el
--   asesor fiscal del taller. Empieza «sin decidir» y así la orden con siniestro no se factura desde el programa. Las
--   dos formas preparadas: «dos facturas» (a la aseguradora su parte y al cliente la franquicia y lo que no cubra la
--   valoración) y «una al cliente» (la factura entera al cliente, con lo que paga la aseguradora apuntado). Solo la
--   cambia dirección, con quién lo ha dicho; cada cambio queda en la historia, que no se cambia ni se borra.
-- - Facturas de un siniestro (`siniestro_factura`): de cada factura del taller de una orden con siniestro, para quién
--   es (aseguradora o cliente), con qué forma y el reparto con el que se hizo. No cambia ni se borra.

CREATE TABLE aseguradora (
    id              INTEGER PRIMARY KEY,
    nombre          TEXT NOT NULL UNIQUE CHECK (length(nombre) BETWEEN 2 AND 120),
    nif             TEXT CHECK (nif IS NULL OR length(nif) BETWEEN 1 AND 20),
    direccion       TEXT CHECK (direccion IS NULL OR length(direccion) BETWEEN 3 AND 200),
    telefono        TEXT CHECK (telefono IS NULL OR length(telefono) BETWEEN 1 AND 30),
    email           TEXT CHECK (email IS NULL OR length(email) BETWEEN 3 AND 200),
    nota            TEXT CHECK (nota IS NULL OR length(nota) BETWEEN 1 AND 300),
    activa          INTEGER NOT NULL DEFAULT 1 CHECK (activa IN (0, 1)),
    persona_id      INTEGER NOT NULL REFERENCES persona(id),
    creado          TEXT NOT NULL
);
CREATE TRIGGER aseguradora_sin_borrar BEFORE DELETE ON aseguradora
BEGIN SELECT RAISE(ABORT, 'Las aseguradoras no se borran: se dan de baja'); END;
CREATE TRIGGER aseguradora_mismo_nombre BEFORE UPDATE OF nombre ON aseguradora
WHEN NEW.nombre IS NOT OLD.nombre
BEGIN SELECT RAISE(ABORT, 'El nombre de una aseguradora no cambia: los siniestros lo citan'); END;

CREATE TABLE orden_siniestro (
    orden_id        INTEGER PRIMARY KEY REFERENCES orden(id),
    aseguradora_id  INTEGER NOT NULL REFERENCES aseguradora(id),
    numero          TEXT NOT NULL CHECK (length(numero) BETWEEN 1 AND 40),
    poliza          TEXT CHECK (poliza IS NULL OR length(poliza) BETWEEN 1 AND 40),
    fecha_siniestro TEXT CHECK (fecha_siniestro IS NULL
                                OR fecha_siniestro GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]'),
    perito_nombre   TEXT CHECK (perito_nombre IS NULL OR length(perito_nombre) BETWEEN 2 AND 120),
    perito_empresa  TEXT CHECK (perito_empresa IS NULL OR length(perito_empresa) BETWEEN 2 AND 120),
    perito_telefono TEXT CHECK (perito_telefono IS NULL OR length(perito_telefono) BETWEEN 1 AND 30),
    perito_email    TEXT CHECK (perito_email IS NULL OR length(perito_email) BETWEEN 3 AND 200),
    nota            TEXT CHECK (nota IS NULL OR length(nota) BETWEEN 1 AND 300),
    persona_id      INTEGER NOT NULL REFERENCES persona(id),
    creado          TEXT NOT NULL
);
CREATE TRIGGER orden_siniestro_abierta BEFORE INSERT ON orden_siniestro
WHEN EXISTS (SELECT 1 FROM orden WHERE id = NEW.orden_id AND estado IN ('entregado', 'anulada'))
     OR EXISTS (SELECT 1 FROM orden_factura x WHERE x.orden_id = NEW.orden_id
                AND NOT EXISTS (SELECT 1 FROM factura r WHERE r.rectifica_id = x.factura_id))
BEGIN SELECT RAISE(ABORT, 'El siniestro se apunta con la orden abierta y antes de facturarla'); END;
CREATE TRIGGER orden_siniestro_sin_cambios BEFORE UPDATE ON orden_siniestro
BEGIN SELECT RAISE(ABORT, 'Los datos del siniestro no cambian'); END;
CREATE TRIGGER orden_siniestro_sin_borrar BEFORE DELETE ON orden_siniestro
BEGIN SELECT RAISE(ABORT, 'Los datos del siniestro no se borran'); END;

CREATE TABLE siniestro_valoracion (
    id              INTEGER PRIMARY KEY,
    orden_id        INTEGER NOT NULL REFERENCES orden_siniestro(orden_id),
    importe_cent    INTEGER NOT NULL CHECK (importe_cent BETWEEN 1 AND 100000000),        -- IVA incluido
    franquicia_cent INTEGER NOT NULL CHECK (franquicia_cent BETWEEN 0 AND 100000000),
    perito_nombre   TEXT NOT NULL CHECK (length(perito_nombre) BETWEEN 2 AND 120),
    fecha           TEXT NOT NULL CHECK (fecha GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]'),
    referencia      TEXT CHECK (referencia IS NULL OR length(referencia) BETWEEN 1 AND 60),
    nota            TEXT CHECK (nota IS NULL OR length(nota) BETWEEN 1 AND 300),
    persona_id      INTEGER NOT NULL REFERENCES persona(id),
    creado          TEXT NOT NULL,
    CHECK (franquicia_cent <= importe_cent)
);
CREATE INDEX siniestro_valoracion_orden ON siniestro_valoracion (orden_id, id);
CREATE TRIGGER siniestro_valoracion_antes_de_facturar BEFORE INSERT ON siniestro_valoracion
WHEN EXISTS (SELECT 1 FROM orden_factura x WHERE x.orden_id = NEW.orden_id
             AND NOT EXISTS (SELECT 1 FROM factura r WHERE r.rectifica_id = x.factura_id))
BEGIN SELECT RAISE(ABORT, 'La orden ya está facturada: la valoración se apunta antes'); END;
CREATE TRIGGER siniestro_valoracion_sin_cambios BEFORE UPDATE ON siniestro_valoracion
BEGIN SELECT RAISE(ABORT, 'Una valoración apuntada no cambia: se apunta otra'); END;
CREATE TRIGGER siniestro_valoracion_sin_borrar BEFORE DELETE ON siniestro_valoracion
BEGIN SELECT RAISE(ABORT, 'Una valoración apuntada no se borra: se apunta otra'); END;

CREATE TABLE siniestro_ajuste (
    id              INTEGER PRIMARY KEY CHECK (id = 1),
    forma           TEXT NOT NULL DEFAULT 'sin_decidir'
                    CHECK (forma IN ('sin_decidir', 'dos_facturas', 'una_al_cliente')),
    quien_lo_dijo   TEXT CHECK (quien_lo_dijo IS NULL OR length(quien_lo_dijo) BETWEEN 3 AND 200),
    persona_id      INTEGER REFERENCES persona(id),
    cambiado        TEXT,
    CHECK ((forma = 'sin_decidir') OR (quien_lo_dijo IS NOT NULL AND persona_id IS NOT NULL AND cambiado IS NOT NULL))
);
INSERT INTO siniestro_ajuste (id) VALUES (1);
CREATE TRIGGER siniestro_ajuste_sin_borrar BEFORE DELETE ON siniestro_ajuste
BEGIN SELECT RAISE(ABORT, 'El ajuste de siniestros no se borra'); END;

CREATE TABLE siniestro_ajuste_historia (
    id              INTEGER PRIMARY KEY,
    desde           TEXT NOT NULL,
    hasta           TEXT NOT NULL CHECK (hasta IN ('sin_decidir', 'dos_facturas', 'una_al_cliente')),
    quien_lo_dijo   TEXT NOT NULL CHECK (length(quien_lo_dijo) BETWEEN 3 AND 200),
    persona_id      INTEGER NOT NULL REFERENCES persona(id),
    momento         TEXT NOT NULL
);
CREATE TRIGGER siniestro_ajuste_historia_sin_cambios BEFORE UPDATE ON siniestro_ajuste_historia
BEGIN SELECT RAISE(ABORT, 'La historia del ajuste no cambia'); END;
CREATE TRIGGER siniestro_ajuste_historia_sin_borrar BEFORE DELETE ON siniestro_ajuste_historia
BEGIN SELECT RAISE(ABORT, 'La historia del ajuste no se borra'); END;

CREATE TABLE siniestro_factura (
    factura_id      INTEGER PRIMARY KEY REFERENCES orden_factura(factura_id),
    orden_id        INTEGER NOT NULL REFERENCES orden_siniestro(orden_id),
    para            TEXT NOT NULL CHECK (para IN ('aseguradora', 'cliente')),
    forma           TEXT NOT NULL CHECK (forma IN ('dos_facturas', 'una_al_cliente')),
    valoracion_id   INTEGER NOT NULL REFERENCES siniestro_valoracion(id),
    reparacion_cent INTEGER NOT NULL,          -- lo aceptado de la reparación, sin otros cargos
    aseguradora_cent INTEGER NOT NULL CHECK (aseguradora_cent >= 0),
    cliente_cent    INTEGER NOT NULL CHECK (cliente_cent >= 0),
    -- RD 1457/1986, art. 16.7: entre los dos, nunca más de lo aceptado.
    CHECK (aseguradora_cent + cliente_cent = reparacion_cent),
    CHECK (forma != 'una_al_cliente' OR para = 'cliente')
);
CREATE INDEX siniestro_factura_orden ON siniestro_factura (orden_id, factura_id);
CREATE TRIGGER siniestro_factura_sin_cambios BEFORE UPDATE ON siniestro_factura
BEGIN SELECT RAISE(ABORT, 'Una factura emitida no se modifica: se rectifica'); END;
CREATE TRIGGER siniestro_factura_sin_borrar BEFORE DELETE ON siniestro_factura
BEGIN SELECT RAISE(ABORT, 'Una factura emitida no se borra: se rectifica'); END;
