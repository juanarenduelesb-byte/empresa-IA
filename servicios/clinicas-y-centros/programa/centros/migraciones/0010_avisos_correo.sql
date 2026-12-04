-- Migración 0010: avisos completos y correo en modo de prueba (B3, 04/12/2026).
-- Aviso nuevo de visitas sin cobrar, enlace para la reseña en Google, recordatorio por correo y bandeja de
-- correo en modo de prueba: el programa compone el correo entero, lo guarda y no sale del ordenador.

-- aviso_config y aviso se rehacen para ampliar sus CHECK (SQLite no deja cambiarlos). Primero las tablas
-- nuevas, después se borran las viejas (aviso antes que aviso_config, que es a la que apunta) y se renombran:
-- al renombrar, SQLite cambia también la clave ajena de aviso.
CREATE TABLE aviso_config_nueva (
    tipo            TEXT PRIMARY KEY
                    CHECK (tipo IN ('recordatorio', 'cumpleanos', 'sin_venir', 'resena', 'sin_cobrar')),
    activo          INTEGER NOT NULL DEFAULT 0 CHECK (activo IN (0, 1)),
    dias            INTEGER CHECK (dias IS NULL OR dias BETWEEN 1 AND 730),
    texto           TEXT CHECK (texto IS NULL OR length(texto) BETWEEN 1 AND 500),
    -- Enlace de la ficha del centro en Google para dejar la reseña (solo en «resena»).
    enlace          TEXT CHECK (enlace IS NULL OR (enlace LIKE 'https://%' AND length(enlace) BETWEEN 12 AND 300)),
    -- Mandarlo también por correo a quien tiene correo (hoy, en modo de prueba: se guarda y no sale).
    por_correo      INTEGER NOT NULL DEFAULT 0 CHECK (por_correo IN (0, 1))
);
INSERT INTO aviso_config_nueva (tipo, activo, dias, texto) SELECT tipo, activo, dias, texto FROM aviso_config;
INSERT INTO aviso_config_nueva (tipo, activo, dias) VALUES ('sin_cobrar', 0, 7);

CREATE TABLE aviso_nuevo (
    id              INTEGER PRIMARY KEY,
    tipo            TEXT NOT NULL REFERENCES aviso_config_nueva(tipo),
    clave           TEXT NOT NULL UNIQUE,
    cliente_id      INTEGER NOT NULL REFERENCES cliente(id),
    cita_id         INTEGER REFERENCES cita(id),
    para_dia        TEXT NOT NULL,
    canal           TEXT NOT NULL CHECK (canal IN ('telefono', 'email')),
    destino         TEXT NOT NULL,
    texto           TEXT NOT NULL,
    estado          TEXT NOT NULL DEFAULT 'preparado'
                    CHECK (estado IN ('preparado', 'hecho_a_mano', 'descartado', 'enviado')),
    generado_en     TEXT NOT NULL,
    resuelto_en     TEXT
);
INSERT INTO aviso_nuevo (id, tipo, clave, cliente_id, cita_id, para_dia, canal, destino, texto, estado, generado_en)
SELECT id, tipo, clave, cliente_id, cita_id, para_dia, canal, destino, texto, estado, generado_en FROM aviso;
DROP TABLE aviso;
DROP TABLE aviso_config;
ALTER TABLE aviso_config_nueva RENAME TO aviso_config;
ALTER TABLE aviso_nuevo RENAME TO aviso;
CREATE INDEX aviso_dia ON aviso (para_dia, estado);

-- Correo del centro. Solo existe el modo de prueba: el envío de verdad (servidor de correo del centro con
-- su cuenta) está por decidir y no se hace nada fuera del ordenador.
CREATE TABLE correo_config (
    id              INTEGER PRIMARY KEY CHECK (id = 1),
    remitente       TEXT CHECK (remitente IS NULL OR length(remitente) BETWEEN 6 AND 120),
    modo            TEXT NOT NULL DEFAULT 'prueba' CHECK (modo = 'prueba')
);
INSERT INTO correo_config (id) VALUES (1);

-- Cada correo compuesto: el mensaje entero (cabeceras y cuerpo) tal como saldría. No se cambia ni se borra.
CREATE TABLE correo (
    id              INTEGER PRIMARY KEY,
    aviso_id        INTEGER REFERENCES aviso(id),
    cliente_id      INTEGER REFERENCES cliente(id),
    para            TEXT NOT NULL,
    asunto          TEXT NOT NULL,
    cuerpo          TEXT NOT NULL,
    mensaje         TEXT NOT NULL,
    modo            TEXT NOT NULL CHECK (modo = 'prueba'),
    persona_id      INTEGER REFERENCES persona(id),
    enviado_en      TEXT NOT NULL
);
CREATE INDEX correo_fecha ON correo (enviado_en);
CREATE TRIGGER correo_sin_cambios BEFORE UPDATE ON correo
BEGIN SELECT RAISE(ABORT, 'Un correo enviado no se cambia'); END;
CREATE TRIGGER correo_sin_borrar BEFORE DELETE ON correo
BEGIN SELECT RAISE(ABORT, 'Un correo enviado no se borra'); END;
