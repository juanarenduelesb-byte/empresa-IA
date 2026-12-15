-- Migración 0054: Reformas, anular un cobro de una certificación apuntado por error (repaso del 15/12/2026).
--
-- Un cobro de la factura de una certificación (migración 0049) no cambia ni se borra. Pero si la oficina se equivoca
-- (1.000 € en vez de 100 €, o en la factura de otra obra), hasta hoy no había forma de corregirlo: la factura quedaba
-- cobrada, la caja del día sumaba ese dinero y la certificación ya no se podía rectificar (tiene cobros). Como con los
-- tickets de la caja (`caja.anular`): el cobro no se borra, se **anula** con quién, cuándo y el motivo, y deja de
-- contar en lo cobrado de la factura y en la caja de su día. No se anula con la caja de ese día cerrada (el cierre ya
-- contó ese dinero), ni dos veces. La anulación tampoco cambia ni se borra.
--
-- El disparador que no deja cobrar más de lo que falta (`obra_cobro_no_pasa`) se rehace para que no cuente los
-- cobros anulados: si no, tras anular un cobro de más no se podría apuntar el bueno.

CREATE TABLE obra_cobro_anulado (
    cobro_id    INTEGER PRIMARY KEY REFERENCES obra_cobro(id),
    persona_id  INTEGER NOT NULL REFERENCES persona(id),
    momento     TEXT NOT NULL,
    motivo      TEXT NOT NULL CHECK (length(motivo) BETWEEN 5 AND 300)
);
CREATE TRIGGER obra_cobro_anulado_caja_abierta BEFORE INSERT ON obra_cobro_anulado
WHEN EXISTS (SELECT 1 FROM cierre_caja WHERE fecha = (SELECT substr(momento, 1, 10) FROM obra_cobro
                                                       WHERE id = NEW.cobro_id))
BEGIN SELECT RAISE(ABORT, 'La caja del día de ese cobro ya está cerrada: no se anula'); END;
CREATE TRIGGER obra_cobro_anulado_sin_cambios BEFORE UPDATE ON obra_cobro_anulado
BEGIN SELECT RAISE(ABORT, 'Una anulación de cobro no cambia'); END;
CREATE TRIGGER obra_cobro_anulado_sin_borrar BEFORE DELETE ON obra_cobro_anulado
BEGIN SELECT RAISE(ABORT, 'Una anulación de cobro no se borra'); END;

DROP TRIGGER obra_cobro_no_pasa;
CREATE TRIGGER obra_cobro_no_pasa BEFORE INSERT ON obra_cobro
WHEN NEW.importe_cent + IFNULL((SELECT SUM(c.importe_cent) FROM obra_cobro c WHERE c.factura_id = NEW.factura_id
                                AND c.id NOT IN (SELECT cobro_id FROM obra_cobro_anulado)), 0)
     > (SELECT total_cent FROM factura WHERE id = NEW.factura_id)
BEGIN SELECT RAISE(ABORT, 'No se cobra más de lo que falta por cobrar de la factura'); END;
