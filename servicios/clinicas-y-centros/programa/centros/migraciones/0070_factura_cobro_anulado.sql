-- Migración 0070: Taller, anular un cobro de una factura apuntado por error (repaso del 22/12/2026). Lo mismo que hizo
-- la 0054 en Reformas: hasta hoy, 1.000 € en vez de 100 €, o tarjeta en vez de efectivo, no tenía arreglo, y la caja
-- del día quedaba mal. El cobro no se borra: se anula con quién, cuándo y el motivo, y deja de contar en la factura y en
-- la caja de su día. Con la caja de ese día cerrada, no. La anulación tampoco cambia ni se borra.
CREATE TABLE factura_cobro_anulado (
    cobro_id    INTEGER PRIMARY KEY REFERENCES factura_cobro(id),
    persona_id  INTEGER NOT NULL REFERENCES persona(id),
    momento     TEXT NOT NULL,
    motivo      TEXT NOT NULL CHECK (length(motivo) BETWEEN 5 AND 300)
);
CREATE TRIGGER factura_cobro_anulado_caja_abierta BEFORE INSERT ON factura_cobro_anulado
WHEN EXISTS (SELECT 1 FROM cierre_caja WHERE fecha = (SELECT substr(momento, 1, 10) FROM factura_cobro
                                                       WHERE id = NEW.cobro_id))
BEGIN SELECT RAISE(ABORT, 'La caja del día de ese cobro ya está cerrada: no se anula'); END;
CREATE TRIGGER factura_cobro_anulado_sin_cambios BEFORE UPDATE ON factura_cobro_anulado
BEGIN SELECT RAISE(ABORT, 'Una anulación de cobro no cambia'); END;
CREATE TRIGGER factura_cobro_anulado_sin_borrar BEFORE DELETE ON factura_cobro_anulado
BEGIN SELECT RAISE(ABORT, 'Una anulación de cobro no se borra'); END;

DROP TRIGGER factura_cobro_no_pasa;
CREATE TRIGGER factura_cobro_no_pasa BEFORE INSERT ON factura_cobro
WHEN NEW.importe_cent + IFNULL((SELECT SUM(c.importe_cent) FROM factura_cobro c WHERE c.factura_id = NEW.factura_id
                                AND c.id NOT IN (SELECT cobro_id FROM factura_cobro_anulado)), 0)
     > (SELECT total_cent FROM factura WHERE id = NEW.factura_id)
BEGIN SELECT RAISE(ABORT, 'No se cobra más de lo que falta por cobrar de la factura'); END;
