-- rehace-tablas (ver db.py: se aplica con las claves ajenas apagadas y se comprueban todas antes de confirmar)
-- Migración 0044: Taller, avisos y cobro de la factura (T13, 14/12/2026; TA4 de TERMINADO.md).
-- Se aplica a todos los centros, pero solo el taller usa lo nuevo: en los demás se queda vacío y apagado.
--
-- - Cuatro avisos más (`aviso_config`), como los de `avisos.py`: se preparan y recepción los manda a mano. **No salen
--   solos**: estos cuatro no pueden ir «también por correo» automático (lo impide la base); por correo se mandan uno a
--   uno, con un toque. Empiezan apagados.
--     · `itv`: la próxima ITV apuntada en la ficha del coche, `dias` antes (30, el plazo de la ficha). Comercial.
--     · `revision_coche`: la próxima revisión apuntada en la ficha del coche, `dias` antes (30). Comercial.
--     · `coche_listo`: al pasar la orden a «listo». Parte del servicio.
--     · `factura_sin_cobrar`: la factura del taller sin cobrar del todo, `dias` después (7) y otra vez cada `dias`.
--       Parte del servicio.
--   Qué es comercial y qué parte del servicio es una hipótesis para el abogado, como en centros.
-- - El aviso apunta, si es del taller, a su orden, su coche o su factura (columnas nuevas, vacías en los demás).
-- - Cobro de la factura del taller (`factura_cobro`): la factura sale de la orden, no de un ticket, y hasta hoy su
--   cobro se apuntaba aparte. Cada cobro es una fila que no cambia ni se borra; se puede cobrar en varias veces y
--   nunca más de lo que falta. Una factura rectificada (o una rectificativa) no se cobra. El dinero entra en la caja de
--   ese día (`caja.resumen_dia`), como los recibos devueltos de Fit.

CREATE TABLE aviso_config_nueva (
    tipo            TEXT PRIMARY KEY
                    CHECK (tipo IN ('recordatorio', 'cumpleanos', 'sin_venir', 'resena', 'sin_cobrar', 'revision',
                                    'itv', 'revision_coche', 'coche_listo', 'factura_sin_cobrar')),
    activo          INTEGER NOT NULL DEFAULT 0 CHECK (activo IN (0, 1)),
    dias            INTEGER CHECK (dias IS NULL OR dias BETWEEN 1 AND 730),
    texto           TEXT CHECK (texto IS NULL OR length(texto) BETWEEN 1 AND 500),
    enlace          TEXT CHECK (enlace IS NULL OR (enlace LIKE 'https://%' AND length(enlace) BETWEEN 12 AND 300)),
    por_correo      INTEGER NOT NULL DEFAULT 0 CHECK (por_correo IN (0, 1)),
    -- T13: los avisos del taller no salen solos por correo.
    CHECK (NOT (tipo IN ('itv', 'revision_coche', 'coche_listo', 'factura_sin_cobrar') AND por_correo = 1))
);
INSERT INTO aviso_config_nueva (tipo, activo, dias, texto, enlace, por_correo)
SELECT tipo, activo, dias, texto, enlace, por_correo FROM aviso_config;
INSERT INTO aviso_config_nueva (tipo, activo, dias) VALUES
    ('itv', 0, 30), ('revision_coche', 0, 30), ('coche_listo', 0, NULL), ('factura_sin_cobrar', 0, 7);
DROP TABLE aviso_config;
ALTER TABLE aviso_config_nueva RENAME TO aviso_config;

ALTER TABLE aviso ADD COLUMN orden_id INTEGER REFERENCES orden(id);
ALTER TABLE aviso ADD COLUMN vehiculo_id INTEGER REFERENCES vehiculo(id);
ALTER TABLE aviso ADD COLUMN factura_id INTEGER REFERENCES factura(id);

CREATE TABLE factura_cobro (
    id              INTEGER PRIMARY KEY,
    factura_id      INTEGER NOT NULL REFERENCES orden_factura(factura_id),
    forma           TEXT NOT NULL CHECK (forma IN ('efectivo', 'tarjeta', 'bizum', 'transferencia')),
    importe_cent    INTEGER NOT NULL CHECK (importe_cent > 0),
    persona_id      INTEGER NOT NULL REFERENCES persona(id),
    momento         TEXT NOT NULL,
    nota            TEXT CHECK (nota IS NULL OR length(nota) BETWEEN 1 AND 200)
);
CREATE INDEX factura_cobro_factura ON factura_cobro (factura_id);
CREATE INDEX factura_cobro_dia ON factura_cobro (substr(momento, 1, 10));
CREATE TRIGGER factura_cobro_vigente BEFORE INSERT ON factura_cobro
WHEN EXISTS (SELECT 1 FROM factura WHERE rectifica_id = NEW.factura_id)
BEGIN SELECT RAISE(ABORT, 'Una factura rectificada no se cobra: se cobra la nueva'); END;
CREATE TRIGGER factura_cobro_no_pasa BEFORE INSERT ON factura_cobro
WHEN NEW.importe_cent + IFNULL((SELECT SUM(importe_cent) FROM factura_cobro WHERE factura_id = NEW.factura_id), 0)
     > (SELECT total_cent FROM factura WHERE id = NEW.factura_id)
BEGIN SELECT RAISE(ABORT, 'No se cobra más de lo que falta por cobrar de la factura'); END;
CREATE TRIGGER factura_cobro_sin_cambios BEFORE UPDATE ON factura_cobro
BEGIN SELECT RAISE(ABORT, 'Un cobro apuntado no cambia'); END;
CREATE TRIGGER factura_cobro_sin_borrar BEFORE DELETE ON factura_cobro
BEGIN SELECT RAISE(ABORT, 'Un cobro apuntado no se borra'); END;
