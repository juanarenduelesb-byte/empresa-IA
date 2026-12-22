-- Migración 0062: Concesionario, señal, venta con su factura en REBU o en régimen general, cobros, entrega y garantía
-- (K3, 22/12/2026; CO5, CO8, CO11, CO12 y CO13 de servicios/oficios/TERMINADO.md). Normas leídas en el BOE el
-- 22/12/2026, copiadas en servicios/oficios/concesionario/normativa.md:
--
-- * Ley 37/1992, arts. 135 a 139 (REBU). En REBU la factura no consigna aparte la cuota (art. 138) y lleva la mención
--   «régimen especial de los bienes usados» (RD 1619/2012, art. 6.1.o). Por eso `factura.rebu = 1` va con tipo 0,
--   cuota 0 y todo el importe en `base_cent`: es «el precio», no la base del impuesto. La base (el margen) y la cuota
--   de verdad viven solo en `coche_venta`: así ninguna pantalla ni copia de la factura enseña el margen de la casa.
-- * Ley 7/2012, art. 7.Uno: una venta de 1.000 € o más no se cobra en efectivo, ni en parte (10.000 € si quien paga
--   es una persona física que justifica que no tiene su domicilio fiscal en España).
-- * RDLeg 1/2007, arts. 115 ter.5, 120.1, 122 y 123.1 (defectos aceptados, plazo de garantía y su suspensión).

ALTER TABLE factura ADD COLUMN rebu INTEGER NOT NULL DEFAULT 0 CHECK (rebu IN (0, 1));
CREATE TRIGGER factura_rebu BEFORE INSERT ON factura
WHEN NEW.rebu = 1 AND (NEW.tipo NOT IN ('completa', 'rectificativa') OR NEW.tipo_iva_bp <> 0 OR NEW.cuota_cent <> 0
                       OR NEW.exento_cent <> 0 OR NEW.inversion_sp <> 0)
BEGIN SELECT RAISE(ABORT, 'Una factura en REBU no desglosa el IVA (Ley 37/1992, art. 138)'); END;

CREATE TABLE coche_reserva (
    id                  INTEGER PRIMARY KEY,
    coche_id            INTEGER NOT NULL REFERENCES coche(id),
    cliente_id          INTEGER NOT NULL REFERENCES cliente(id),
    precio_cent         INTEGER NOT NULL CHECK (precio_cent BETWEEN 1 AND 10000000000),
    senal_cent          INTEGER NOT NULL CHECK (senal_cent BETWEEN 0 AND 10000000000),
    hasta               TEXT NOT NULL CHECK (hasta GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]'),
    condiciones         TEXT NOT NULL CHECK (length(condiciones) BETWEEN 5 AND 500),
    estado              TEXT NOT NULL DEFAULT 'viva' CHECK (estado IN ('viva', 'vendida', 'anulada')),
    persona_id          INTEGER NOT NULL REFERENCES persona(id),
    momento             TEXT NOT NULL,
    anulada_por         INTEGER REFERENCES persona(id),
    anulada_en          TEXT,
    anulada_motivo      TEXT CHECK (anulada_motivo IS NULL OR length(anulada_motivo) BETWEEN 5 AND 300),
    CHECK (senal_cent <= precio_cent),
    CHECK ((estado = 'anulada') = (anulada_por IS NOT NULL) AND (anulada_por IS NULL) = (anulada_en IS NULL)
           AND (anulada_por IS NULL) = (anulada_motivo IS NULL))
);
CREATE UNIQUE INDEX coche_reserva_una_viva ON coche_reserva (coche_id) WHERE estado = 'viva';
CREATE TRIGGER coche_reserva_sin_borrar BEFORE DELETE ON coche_reserva
BEGIN SELECT RAISE(ABORT, 'Una reserva no se borra: se anula'); END;
CREATE TRIGGER coche_reserva_fija BEFORE UPDATE ON coche_reserva
WHEN OLD.estado = 'anulada' OR NEW.coche_id IS NOT OLD.coche_id OR NEW.cliente_id IS NOT OLD.cliente_id
  OR NEW.precio_cent IS NOT OLD.precio_cent OR NEW.senal_cent IS NOT OLD.senal_cent OR NEW.hasta IS NOT OLD.hasta
  OR NEW.condiciones IS NOT OLD.condiciones OR NEW.momento IS NOT OLD.momento
BEGIN SELECT RAISE(ABORT, 'Lo pactado en una reserva no cambia: se anula y se hace otra'); END;

CREATE TABLE coche_venta (
    id                  INTEGER PRIMARY KEY,
    coche_id            INTEGER NOT NULL REFERENCES coche(id),
    cliente_id          INTEGER NOT NULL REFERENCES cliente(id),
    factura_id          INTEGER NOT NULL UNIQUE REFERENCES factura(id),
    compra_id           INTEGER NOT NULL REFERENCES coche_compra(id),
    regimen             TEXT NOT NULL CHECK (regimen IN ('rebu', 'general')),
    propuesto           TEXT NOT NULL CHECK (propuesto IN ('rebu', 'general')),
    motivo              TEXT CHECK (motivo IS NULL OR length(motivo) BETWEEN 5 AND 300),
    norma               TEXT NOT NULL,
    precio_cent         INTEGER NOT NULL CHECK (precio_cent > 0),
    compra_cent         INTEGER NOT NULL CHECK (compra_cent > 0),
    -- La base y la cuota que se declaran: en REBU, las del margen (art. 137.Uno); no salen en la factura.
    base_cent           INTEGER NOT NULL CHECK (base_cent >= 0),
    cuota_cent          INTEGER NOT NULL CHECK (cuota_cent >= 0),
    consumidor          INTEGER NOT NULL CHECK (consumidor IN (0, 1)),
    garantia_meses      INTEGER NOT NULL CHECK (garantia_meses BETWEEN 0 AND 60),
    -- 1: el plazo menor de tres años está pactado por escrito con el consumidor (art. 120.1, párrafo segundo).
    garantia_pactada    INTEGER NOT NULL DEFAULT 0 CHECK (garantia_pactada IN (0, 1)),
    defectos            TEXT CHECK (defectos IS NULL OR length(defectos) <= 2000),
    persona_id          INTEGER NOT NULL REFERENCES persona(id),
    momento             TEXT NOT NULL,
    CHECK (regimen = propuesto OR motivo IS NOT NULL),
    CHECK (NOT (regimen = 'rebu' AND propuesto = 'general')),
    CHECK (consumidor = 0 OR garantia_meses >= 36 OR (garantia_meses >= 12 AND garantia_pactada = 1))
);
CREATE INDEX coche_venta_coche ON coche_venta (coche_id);
CREATE TRIGGER coche_venta_cuadra BEFORE INSERT ON coche_venta
WHEN NOT EXISTS (SELECT 1 FROM factura f JOIN coche_compra c ON c.id = NEW.compra_id
                 WHERE f.id = NEW.factura_id AND f.tipo = 'completa' AND f.cliente_id = NEW.cliente_id
                 AND f.total_cent = NEW.precio_cent AND c.coche_id = NEW.coche_id AND c.precio_cent = NEW.compra_cent
                 AND ((NEW.regimen = 'rebu' AND f.rebu = 1 AND c.tributacion IN
                                                ('particular', 'rebu', 'exenta', 'franquicia'))
                      OR (NEW.regimen = 'general' AND f.rebu = 0 AND f.tipo_iva_bp = 2100
                          AND f.base_cent = NEW.base_cent AND f.cuota_cent = NEW.cuota_cent)))
BEGIN SELECT RAISE(ABORT, 'La factura del coche no cuadra con la venta o con su IVA'); END;
CREATE TRIGGER coche_venta_una_vigente BEFORE INSERT ON coche_venta
WHEN EXISTS (SELECT 1 FROM coche_venta v WHERE v.coche_id = NEW.coche_id
             AND NOT EXISTS (SELECT 1 FROM factura r WHERE r.rectifica_id = v.factura_id))
BEGIN SELECT RAISE(ABORT, 'El coche ya tiene una factura vigente: rectifícala antes'); END;
CREATE TRIGGER coche_venta_sin_cambios BEFORE UPDATE ON coche_venta
BEGIN SELECT RAISE(ABORT, 'La venta de un coche no cambia: se rectifica su factura'); END;
CREATE TRIGGER coche_venta_sin_borrar BEFORE DELETE ON coche_venta
BEGIN SELECT RAISE(ABORT, 'La venta de un coche no se borra: se rectifica su factura'); END;

-- Lo que paga (o se le devuelve a) un cliente por un coche. Va por coche y cliente, no por factura: así la señal y lo
-- pagado siguen contando si la factura se rectifica y se emite otra al mismo cliente.
CREATE TABLE coche_cobro (
    id                  INTEGER PRIMARY KEY,
    coche_id            INTEGER NOT NULL REFERENCES coche(id),
    cliente_id          INTEGER NOT NULL REFERENCES cliente(id),
    tipo                TEXT NOT NULL CHECK (tipo IN ('senal', 'pago', 'devolucion')),
    forma               TEXT NOT NULL CHECK (forma IN ('efectivo', 'tarjeta', 'bizum', 'transferencia', 'financiera')),
    importe_cent        INTEGER NOT NULL CHECK (importe_cent > 0),
    -- 1: persona física que ha justificado que no tiene su domicilio fiscal en España (Ley 7/2012, art. 7.Uno.1).
    no_residente        INTEGER NOT NULL DEFAULT 0 CHECK (no_residente IN (0, 1)),
    nota                TEXT CHECK (nota IS NULL OR length(nota) <= 200),
    persona_id          INTEGER NOT NULL REFERENCES persona(id),
    momento             TEXT NOT NULL,
    CHECK (no_residente = 0 OR nota IS NOT NULL)
);
CREATE INDEX coche_cobro_coche ON coche_cobro (coche_id, cliente_id);
CREATE INDEX coche_cobro_dia ON coche_cobro (substr(momento, 1, 10));
CREATE TRIGGER coche_cobro_no_devolver_de_mas BEFORE INSERT ON coche_cobro
WHEN NEW.tipo = 'devolucion' AND NEW.importe_cent > IFNULL((
    SELECT SUM(CASE tipo WHEN 'devolucion' THEN -importe_cent ELSE importe_cent END) FROM coche_cobro
    WHERE coche_id = NEW.coche_id AND cliente_id = NEW.cliente_id), 0)
BEGIN SELECT RAISE(ABORT, 'No se devuelve más de lo cobrado'); END;
CREATE TRIGGER coche_cobro_sin_cambios BEFORE UPDATE ON coche_cobro
BEGIN SELECT RAISE(ABORT, 'Un cobro apuntado no cambia'); END;
CREATE TRIGGER coche_cobro_sin_borrar BEFORE DELETE ON coche_cobro
BEGIN SELECT RAISE(ABORT, 'Un cobro apuntado no se borra'); END;

CREATE TABLE coche_entrega (
    id                  INTEGER PRIMARY KEY,
    venta_id            INTEGER NOT NULL UNIQUE REFERENCES coche_venta(id),
    fecha               TEXT NOT NULL CHECK (fecha GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]'),
    km                  INTEGER NOT NULL CHECK (km BETWEEN 0 AND 3000000),
    -- 1: el comprador ha firmado aparte los defectos que se le han dicho (art. 115 ter.5).
    defectos_aceptados  INTEGER NOT NULL DEFAULT 0 CHECK (defectos_aceptados IN (0, 1)),
    nota                TEXT CHECK (nota IS NULL OR length(nota) <= 500),
    persona_id          INTEGER NOT NULL REFERENCES persona(id),
    momento             TEXT NOT NULL
);
CREATE TRIGGER coche_entrega_sin_cambios BEFORE UPDATE ON coche_entrega
BEGIN SELECT RAISE(ABORT, 'Una entrega apuntada no cambia'); END;
CREATE TRIGGER coche_entrega_sin_borrar BEFORE DELETE ON coche_entrega
BEGIN SELECT RAISE(ABORT, 'Una entrega apuntada no se borra'); END;

CREATE TABLE coche_garantia (
    id                  INTEGER PRIMARY KEY,
    venta_id            INTEGER NOT NULL REFERENCES coche_venta(id),
    aviso               TEXT NOT NULL CHECK (length(aviso) BETWEEN 5 AND 500),
    recibido            TEXT NOT NULL CHECK (recibido GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]'),
    devuelto            TEXT CHECK (devuelto IS NULL OR devuelto GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]'),
    solucion            TEXT CHECK (solucion IS NULL OR length(solucion) BETWEEN 5 AND 500),
    persona_id          INTEGER NOT NULL REFERENCES persona(id),
    momento             TEXT NOT NULL,
    CHECK ((devuelto IS NULL) = (solucion IS NULL)),
    CHECK (devuelto IS NULL OR devuelto >= recibido)
);
CREATE UNIQUE INDEX coche_garantia_una_abierta ON coche_garantia (venta_id) WHERE devuelto IS NULL;
CREATE TRIGGER coche_garantia_sin_borrar BEFORE DELETE ON coche_garantia
BEGIN SELECT RAISE(ABORT, 'Un aviso de garantía no se borra'); END;
CREATE TRIGGER coche_garantia_fija BEFORE UPDATE ON coche_garantia
WHEN OLD.devuelto IS NOT NULL OR NEW.venta_id IS NOT OLD.venta_id OR NEW.aviso IS NOT OLD.aviso
  OR NEW.recibido IS NOT OLD.recibido
BEGIN SELECT RAISE(ABORT, 'Un aviso de garantía solo se cierra, una vez'); END;
