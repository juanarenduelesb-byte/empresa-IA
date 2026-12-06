-- rehace-tablas (ver db.py: se aplica con las claves ajenas apagadas y se comprueban todas antes de confirmar)
-- Migración 0022: Nutrición II (D4, NU3 y NU4, 06/12/2026).
-- Próxima revisión: la profesional (o recepción) apunta cuándo le toca volver al cliente; vale la última. Un
-- aviso nuevo, «revision», la recuerda unos días antes a quien todavía no tiene cita. Como el recordatorio, es
-- parte del servicio (hipótesis para el abogado) y empieza apagado.
-- Bonos de revisiones: un servicio puede gastar sesiones del bono de otro (la consulta online gasta el bono de
-- «Revisión»), con `bono_servicio_id`.

-- aviso_config se rehace para ampliar su CHECK; aviso apunta a ella por el nombre y no cambia.
CREATE TABLE aviso_config_nueva (
    tipo            TEXT PRIMARY KEY
                    CHECK (tipo IN ('recordatorio', 'cumpleanos', 'sin_venir', 'resena', 'sin_cobrar', 'revision')),
    activo          INTEGER NOT NULL DEFAULT 0 CHECK (activo IN (0, 1)),
    dias            INTEGER CHECK (dias IS NULL OR dias BETWEEN 1 AND 730),
    texto           TEXT CHECK (texto IS NULL OR length(texto) BETWEEN 1 AND 500),
    enlace          TEXT CHECK (enlace IS NULL OR (enlace LIKE 'https://%' AND length(enlace) BETWEEN 12 AND 300)),
    por_correo      INTEGER NOT NULL DEFAULT 0 CHECK (por_correo IN (0, 1))
);
INSERT INTO aviso_config_nueva (tipo, activo, dias, texto, enlace, por_correo)
SELECT tipo, activo, dias, texto, enlace, por_correo FROM aviso_config;
-- «revision»: se prepara `dias` antes de la fecha prevista (3 por defecto).
INSERT INTO aviso_config_nueva (tipo, activo, dias) VALUES ('revision', 0, 3);
DROP TABLE aviso_config;
ALTER TABLE aviso_config_nueva RENAME TO aviso_config;

CREATE TABLE revision (
    id              INTEGER PRIMARY KEY,
    cliente_id      INTEGER NOT NULL REFERENCES cliente(id),
    persona_id      INTEGER NOT NULL REFERENCES persona(id),   -- quien la apunta
    con_persona_id  INTEGER REFERENCES persona(id),            -- con quién le toca (vacío: con quien sea)
    momento         TEXT NOT NULL,
    para_dia        TEXT CHECK (para_dia IS NULL OR para_dia GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]'),
    nota            TEXT CHECK (nota IS NULL OR length(nota) BETWEEN 1 AND 200)
    -- para_dia vacío: se quita la revisión prevista (no hace falta volver).
);
CREATE INDEX revision_cliente ON revision (cliente_id, momento);
CREATE TRIGGER revision_sin_cambios BEFORE UPDATE ON revision
BEGIN SELECT RAISE(ABORT, 'Una revisión prevista no se modifica: apunta otra'); END;
CREATE TRIGGER revision_sin_borrar BEFORE DELETE ON revision
BEGIN SELECT RAISE(ABORT, 'Las revisiones previstas no se borran'); END;

ALTER TABLE servicio ADD COLUMN bono_servicio_id INTEGER REFERENCES servicio(id);
