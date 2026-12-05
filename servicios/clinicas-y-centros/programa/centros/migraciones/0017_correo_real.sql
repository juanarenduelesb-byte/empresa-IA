-- Migración 0017: envío real de correo con el servidor del propio centro (C4, N7, 05/12/2026).
-- Desactivado por defecto: el centro pone su servidor de salida (SMTP), manda un correo de prueba a su propia
-- dirección y, si llega, enciende el envío real. Cualquier cambio en el servidor lo vuelve a modo de prueba.
-- correo_config y correo se rehacen para ampliar sus CHECK (SQLite no deja cambiarlos).

CREATE TABLE correo_config_nueva (
    id              INTEGER PRIMARY KEY CHECK (id = 1),
    remitente       TEXT CHECK (remitente IS NULL OR length(remitente) BETWEEN 6 AND 120),
    modo            TEXT NOT NULL DEFAULT 'prueba' CHECK (modo IN ('prueba', 'real')),
    servidor        TEXT CHECK (servidor IS NULL OR length(servidor) BETWEEN 1 AND 253),
    puerto          INTEGER CHECK (puerto IS NULL OR puerto BETWEEN 1 AND 65535),
    seguridad       TEXT NOT NULL DEFAULT 'starttls' CHECK (seguridad IN ('ssl', 'starttls', 'ninguna')),
    usuario         TEXT CHECK (usuario IS NULL OR length(usuario) BETWEEN 1 AND 200),
    -- Sin cifrar hasta que se decida D-042 (cifrado de la base y de las copias). No sale por la API ni en la
    -- exportación; sí va dentro de las copias, que son la base entera.
    contrasena      TEXT CHECK (contrasena IS NULL OR length(contrasena) BETWEEN 1 AND 200),
    -- Último correo de prueba que salió bien con este servidor; sin él no se enciende el envío real.
    probado_en      TEXT,
    CHECK (modo = 'prueba' OR (probado_en IS NOT NULL AND servidor IS NOT NULL AND remitente IS NOT NULL))
);
INSERT INTO correo_config_nueva (id, remitente) SELECT id, remitente FROM correo_config;
DROP TABLE correo_config;
ALTER TABLE correo_config_nueva RENAME TO correo_config;

-- Cada correo: compuesto en modo de prueba («guardado»), entregado al servidor del centro («enviado») o que
-- no salió («fallido», con el motivo). No se cambia ni se borra.
CREATE TABLE correo_nuevo (
    id              INTEGER PRIMARY KEY,
    aviso_id        INTEGER REFERENCES aviso(id),
    cliente_id      INTEGER REFERENCES cliente(id),
    para            TEXT NOT NULL,
    asunto          TEXT NOT NULL,
    cuerpo          TEXT NOT NULL,
    mensaje         TEXT NOT NULL,
    modo            TEXT NOT NULL CHECK (modo IN ('prueba', 'real')),
    resultado       TEXT NOT NULL DEFAULT 'guardado' CHECK (resultado IN ('guardado', 'enviado', 'fallido')),
    error           TEXT CHECK (error IS NULL OR length(error) <= 500),
    persona_id      INTEGER REFERENCES persona(id),
    enviado_en      TEXT NOT NULL,
    CHECK ((modo = 'prueba') = (resultado = 'guardado')),
    CHECK ((resultado = 'fallido') = (error IS NOT NULL))
);
INSERT INTO correo_nuevo (id, aviso_id, cliente_id, para, asunto, cuerpo, mensaje, modo, persona_id, enviado_en)
SELECT id, aviso_id, cliente_id, para, asunto, cuerpo, mensaje, modo, persona_id, enviado_en FROM correo;
DROP TABLE correo;
ALTER TABLE correo_nuevo RENAME TO correo;
CREATE INDEX correo_fecha ON correo (enviado_en);
CREATE INDEX correo_aviso ON correo (aviso_id, resultado);
CREATE TRIGGER correo_sin_cambios BEFORE UPDATE ON correo
BEGIN SELECT RAISE(ABORT, 'Un correo enviado no se cambia'); END;
CREATE TRIGGER correo_sin_borrar BEFORE DELETE ON correo
BEGIN SELECT RAISE(ABORT, 'Un correo enviado no se borra'); END;
