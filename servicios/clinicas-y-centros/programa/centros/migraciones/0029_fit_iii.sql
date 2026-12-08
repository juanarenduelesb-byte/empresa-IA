-- Migración 0029: Fit III (F3, 08/12/2026). Recibos devueltos, tarifas especiales, bonos de clases y entrenamientos
-- personales en la agenda del entrenador (FT4). En los demás sectores las columnas nuevas se quedan vacías.

-- Recibo devuelto por el banco del socio: cuándo se apuntó, quién, el motivo (código de devolución SEPA) y una nota.
-- La deuda se cobra en recepción (efectivo, tarjeta, bizum o transferencia): no es una venta nueva, la factura ya
-- existe (la de la serie C del mes), así que no se hace otro ticket; el cobro entra en la caja de ese día.
ALTER TABLE recibo ADD COLUMN devuelto_en TEXT;
ALTER TABLE recibo ADD COLUMN devuelto_por INTEGER REFERENCES persona(id);
ALTER TABLE recibo ADD COLUMN motivo_devolucion TEXT;
ALTER TABLE recibo ADD COLUMN nota_devolucion TEXT;
ALTER TABLE recibo ADD COLUMN deuda_cobrada_en TEXT;
ALTER TABLE recibo ADD COLUMN deuda_cobrada_por INTEGER REFERENCES persona(id);
ALTER TABLE recibo ADD COLUMN deuda_forma TEXT
    CHECK (deuda_forma IS NULL OR deuda_forma IN ('efectivo', 'tarjeta', 'bizum', 'transferencia'));
CREATE INDEX recibo_devuelto ON recibo (estado, deuda_cobrada_en);

-- Nunca un recibo devuelto sin motivo ni una deuda cobrada de un recibo que no está devuelto (aunque falle el
-- programa).
CREATE TRIGGER recibo_devuelto_con_motivo BEFORE UPDATE OF estado ON recibo
WHEN NEW.estado = 'devuelto' AND (NEW.motivo_devolucion IS NULL OR NEW.devuelto_en IS NULL)
BEGIN SELECT RAISE(ABORT, 'Un recibo devuelto lleva motivo y fecha'); END;
CREATE TRIGGER recibo_deuda_solo_devuelto BEFORE UPDATE OF deuda_cobrada_en ON recibo
WHEN NEW.deuda_cobrada_en IS NOT NULL AND NEW.estado != 'devuelto'
BEGIN SELECT RAISE(ABORT, 'Solo se cobra en recepción un recibo devuelto'); END;

-- Tarifa especial: la cuota de un socio con un importe distinto del de su tarifa (familiar, estudiante, pactado).
-- Solo dirección, y siempre con el motivo.
ALTER TABLE cuota ADD COLUMN motivo_especial TEXT;

-- Servicios que solo se venden en la caja y no se dan como cita (la «Clase suelta» de un gimnasio: se cobra suelta
-- o en bono, y el bono se gasta al pasar lista en la clase).
ALTER TABLE servicio ADD COLUMN solo_caja INTEGER NOT NULL DEFAULT 0 CHECK (solo_caja IN (0, 1));

-- La sesión de bono que gastó una reserva al pasar lista («Vino»). Si se quita la marca, la sesión vuelve al bono.
ALTER TABLE reserva_clase ADD COLUMN bono_uso_id INTEGER REFERENCES bono_uso(id);
CREATE UNIQUE INDEX reserva_bono_uso ON reserva_clase (bono_uso_id) WHERE bono_uso_id IS NOT NULL;
