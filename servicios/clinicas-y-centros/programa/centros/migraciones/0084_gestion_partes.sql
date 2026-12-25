-- Migración 0084: facturar un presupuesto por partes (E1, 25/12/2026; GE11 de
-- servicios/empresas-y-autonomos/TERMINADO.md; D-062, propuesta). Solo la usa el perfil `gestion`.
--
-- `gestion_parcial` dice qué es la factura cuando no lleva el presupuesto entero: una señal ya cobrada (Ley 37/1992, art.
-- 75.Dos; RD 1619/2012, art. 2.1), una parte hecha o la final, que descuenta las anteriores. Sin fila aquí, la factura es
-- del presupuesto entero, como hasta ahora. Se escribe antes que `gestion_factura`, para que la base compruebe al
-- insertar esta que entre todas no pasan de lo aceptado y que la final lo cierra al céntimo.
CREATE TABLE gestion_parcial (
    factura_id  INTEGER PRIMARY KEY REFERENCES factura(id),
    clase       TEXT NOT NULL CHECK (clase IN ('senal', 'parte', 'final'))
);
CREATE TRIGGER gestion_parcial_sin_cambios BEFORE UPDATE ON gestion_parcial
BEGIN SELECT RAISE(ABORT, 'Una factura emitida no se cambia'); END;
CREATE TRIGGER gestion_parcial_sin_borrar BEFORE DELETE ON gestion_parcial
BEGIN SELECT RAISE(ABORT, 'Una factura emitida no se borra'); END;
CREATE TRIGGER gestion_parcial_al_emitir BEFORE INSERT ON gestion_parcial
WHEN EXISTS (SELECT 1 FROM gestion_parcial WHERE factura_id = NEW.factura_id)
     OR EXISTS (SELECT 1 FROM gestion_factura WHERE factura_id = NEW.factura_id)
BEGIN SELECT RAISE(ABORT, 'Una factura emitida no se cambia'); END;

-- Las facturas vigentes de cada presupuesto: las que no rectifican ni están rectificadas.
CREATE VIEW gestion_vigente AS
SELECT g.version_id, g.factura_id, f.total_cent, f.total_cent - g.retencion_cent AS a_cobrar_cent, p.clase
FROM gestion_factura g JOIN factura f ON f.id = g.factura_id LEFT JOIN gestion_parcial p ON p.factura_id = f.id
WHERE f.rectifica_id IS NULL AND NOT EXISTS (SELECT 1 FROM factura r WHERE r.rectifica_id = f.id);

DROP TRIGGER gestion_factura_una_vez;
CREATE TRIGGER gestion_factura_una_vez BEFORE INSERT ON gestion_factura
WHEN (SELECT rectifica_id FROM factura WHERE id = NEW.factura_id) IS NULL
     AND EXISTS (SELECT 1 FROM gestion_vigente WHERE version_id = NEW.version_id)
     AND (NOT EXISTS (SELECT 1 FROM gestion_parcial WHERE factura_id = NEW.factura_id)
          OR EXISTS (SELECT 1 FROM gestion_vigente WHERE version_id = NEW.version_id AND clase IS NULL))
BEGIN SELECT RAISE(ABORT, 'Ese presupuesto ya está facturado'); END;
CREATE TRIGGER gestion_factura_no_de_mas BEFORE INSERT ON gestion_factura
WHEN (SELECT rectifica_id FROM factura WHERE id = NEW.factura_id) IS NULL
     AND EXISTS (SELECT 1 FROM gestion_parcial WHERE factura_id = NEW.factura_id)
     AND ((SELECT total_cent FROM factura WHERE id = NEW.factura_id) <= 0
          OR (SELECT total_cent FROM factura WHERE id = NEW.factura_id)
             + (SELECT IFNULL(SUM(total_cent), 0) FROM gestion_vigente WHERE version_id = NEW.version_id)
             > (SELECT aceptado_total_cent FROM pres_version WHERE id = NEW.version_id))
BEGIN SELECT RAISE(ABORT, 'Entre todas las facturas pasan de lo que aceptó el cliente'); END;
CREATE TRIGGER gestion_factura_final_cierra BEFORE INSERT ON gestion_factura
WHEN (SELECT rectifica_id FROM factura WHERE id = NEW.factura_id) IS NULL
     AND (SELECT clase FROM gestion_parcial WHERE factura_id = NEW.factura_id) = 'final'
     AND (SELECT total_cent FROM factura WHERE id = NEW.factura_id)
         + (SELECT IFNULL(SUM(total_cent), 0) FROM gestion_vigente WHERE version_id = NEW.version_id)
         IS NOT (SELECT aceptado_total_cent FROM pres_version WHERE id = NEW.version_id)
BEGIN SELECT RAISE(ABORT, 'La factura final no cierra lo que aceptó el cliente'); END;
-- La final nombra las anteriores y las descuenta: mientras valga, no se rectifica ninguna de ellas. (Al insertar la
-- rectificativa en `gestion_factura`, la rectificada ya no es vigente: se busca la final entre las que quedan.)
CREATE TRIGGER gestion_factura_primero_la_final BEFORE INSERT ON gestion_factura
WHEN (SELECT rectifica_id FROM factura WHERE id = NEW.factura_id) IS NOT NULL
     AND EXISTS (SELECT 1 FROM gestion_vigente WHERE version_id = NEW.version_id AND clase = 'final')
BEGIN SELECT RAISE(ABORT, 'Rectifica antes la factura final, que descuenta esta'); END;

-- El cobro sigue colgando del presupuesto; el tope es lo que suman sus facturas vigentes, no la primera que salga.
DROP TRIGGER gestion_cobro_no_de_mas;
CREATE TRIGGER gestion_cobro_no_de_mas BEFORE INSERT ON gestion_cobro
WHEN NEW.tipo = 'cobro' AND NEW.importe_cent
     + (SELECT IFNULL(SUM(CASE tipo WHEN 'cobro' THEN importe_cent ELSE -importe_cent END), 0) FROM gestion_cobro
        WHERE version_id = NEW.version_id AND anulado_en IS NULL)
     > (SELECT IFNULL(SUM(a_cobrar_cent), 0) FROM gestion_vigente WHERE version_id = NEW.version_id)
BEGIN SELECT RAISE(ABORT, 'Ese cobro pasa de lo que queda por cobrar'); END;

-- De qué factura es cada cobro, cuando se sabe: el de una señal, siempre; los demás, si se apuntan desde su factura. Sin
-- fila, el dinero cuenta para lo que quede por cobrar del presupuesto. Las devoluciones también se pueden unir. Si una señal se rectifica y se vuelve a hacer, su
-- mismo cobro se une también a la nueva: vale la unión con la factura vigente.
CREATE TABLE gestion_cobro_factura (
    cobro_id    INTEGER NOT NULL REFERENCES gestion_cobro(id),
    factura_id  INTEGER NOT NULL REFERENCES gestion_factura(factura_id),
    PRIMARY KEY (cobro_id, factura_id)
);
CREATE TRIGGER gestion_cobro_factura_valida BEFORE INSERT ON gestion_cobro_factura
WHEN EXISTS (SELECT 1 FROM gestion_cobro_factura WHERE cobro_id = NEW.cobro_id AND factura_id = NEW.factura_id)
     OR EXISTS (SELECT 1 FROM gestion_cobro_factura x JOIN gestion_vigente v ON v.factura_id = x.factura_id
                WHERE x.cobro_id = NEW.cobro_id)
     OR (SELECT version_id FROM gestion_vigente WHERE factura_id = NEW.factura_id)
        IS NOT (SELECT version_id FROM gestion_cobro
                WHERE id = NEW.cobro_id AND anulado_en IS NULL)
BEGIN SELECT RAISE(ABORT, 'Ese cobro no es de esa factura'); END;
CREATE TRIGGER gestion_cobro_factura_sin_cambios BEFORE UPDATE ON gestion_cobro_factura
BEGIN SELECT RAISE(ABORT, 'Un cobro apuntado no cambia: se anula con su motivo'); END;
CREATE TRIGGER gestion_cobro_factura_sin_borrar BEFORE DELETE ON gestion_cobro_factura
BEGIN SELECT RAISE(ABORT, 'Un cobro no se borra: se anula con su motivo'); END;
