-- Migración 0083: el recepcionista por escrito (C1, 25/12/2026; lista RC1 a RC5). Todo con reglas, sin IA.
-- Es un complemento: sin la fila de ajustes no está puesto y el programa es el de siempre.
CREATE TABLE recepcionista_ajuste (
    id                  INTEGER PRIMARY KEY CHECK (id = 1),
    puesto_en           TEXT NOT NULL,
    horas_antes         INTEGER NOT NULL DEFAULT 2 CHECK (horas_antes BETWEEN 0 AND 168),     -- para dar una cita
    dias_max            INTEGER NOT NULL DEFAULT 60 CHECK (dias_max BETWEEN 1 AND 180),
    horas_cambio        INTEGER NOT NULL DEFAULT 24 CHECK (horas_cambio BETWEEN 0 AND 168),   -- para cambiar o anular
    dias_guardar        INTEGER NOT NULL DEFAULT 90 CHECK (dias_guardar BETWEEN 7 AND 365)
);
-- Los servicios que NO da el asistente: esos los da una persona.
CREATE TABLE recepcionista_sin_servicio (
    servicio_id         INTEGER PRIMARY KEY REFERENCES servicio(id)
);

CREATE TABLE recepcionista_conversacion (
    id                  INTEGER PRIMARY KEY,
    canal               TEXT NOT NULL CHECK (canal IN ('prueba')),   -- otro canal de verdad pide una decisión (D-044)
    telefono            TEXT CHECK (telefono IS NULL OR length(telefono) BETWEEN 9 AND 16),
    empezada_en         TEXT NOT NULL,
    ultimo_en           TEXT NOT NULL,
    estado              TEXT NOT NULL DEFAULT 'abierta' CHECK (estado IN ('abierta', 'persona', 'terminada')),
    paso                TEXT NOT NULL DEFAULT 'inicio' CHECK (length(paso) <= 20),
    datos               TEXT NOT NULL DEFAULT '{}'
);
CREATE INDEX recepcionista_conversacion_ultimo ON recepcionista_conversacion (ultimo_en);

-- Lo que se dijo no se cambia. Se borra entero cuando pasan los días de guardar.
CREATE TABLE recepcionista_mensaje (
    id                  INTEGER PRIMARY KEY,
    conversacion_id     INTEGER NOT NULL REFERENCES recepcionista_conversacion(id),
    quien               TEXT NOT NULL CHECK (quien IN ('cliente', 'asistente')),
    texto               TEXT NOT NULL CHECK (length(texto) BETWEEN 1 AND 2000),
    ofrece              TEXT,       -- las horas o servicios entre los que daba a elegir (JSON)
    momento             TEXT NOT NULL
);
CREATE INDEX recepcionista_mensaje_de ON recepcionista_mensaje (conversacion_id, id);
CREATE TRIGGER recepcionista_mensaje_sin_cambios BEFORE UPDATE ON recepcionista_mensaje
BEGIN SELECT RAISE(ABORT, 'Lo que se dijo en una conversación no se cambia'); END;

-- Lo que una persona tiene que hacer.
CREATE TABLE recepcionista_recado (
    id                  INTEGER PRIMARY KEY,
    conversacion_id     INTEGER REFERENCES recepcionista_conversacion(id) ON DELETE SET NULL,
    motivo              TEXT NOT NULL CHECK (motivo IN ('urgencia', 'salud', 'seguridad', 'queja', 'persona', 'coche',
                                                        'cita', 'no_entiende', 'recado')),
    urgente             INTEGER NOT NULL DEFAULT 0 CHECK (urgente IN (0, 1)),
    -- Solo si se ha comprobado quién es. Si no, es lo que dijo.
    cliente_id          INTEGER REFERENCES cliente(id),
    nombre              TEXT CHECK (nombre IS NULL OR length(nombre) BETWEEN 1 AND 80),
    telefono            TEXT CHECK (telefono IS NULL OR length(telefono) BETWEEN 9 AND 16),
    texto               TEXT NOT NULL CHECK (length(texto) BETWEEN 1 AND 2000),
    creado_en           TEXT NOT NULL,
    atendido_en         TEXT,
    atendido_por        INTEGER REFERENCES persona(id),
    nota                TEXT CHECK (nota IS NULL OR length(nota) BETWEEN 1 AND 300),
    CHECK ((atendido_en IS NULL) = (atendido_por IS NULL))
);
CREATE INDEX recepcionista_recado_pendiente ON recepcionista_recado (atendido_en, id);

-- Lo que ha hecho en la agenda, para que se pueda revisar. No se cambia ni se borra: no lleva datos personales.
CREATE TABLE recepcionista_accion (
    id                  INTEGER PRIMARY KEY,
    conversacion_id     INTEGER REFERENCES recepcionista_conversacion(id) ON DELETE SET NULL,
    que                 TEXT NOT NULL CHECK (que IN ('dada', 'cambiada', 'anulada')),
    cita_id             INTEGER NOT NULL REFERENCES cita(id),
    antes               TEXT,       -- la hora de antes, si la cambió
    despues             TEXT,       -- la hora que quedó; vacía si la anuló
    comprobado          TEXT NOT NULL CHECK (comprobado IN ('telefono', 'datos', 'nuevo')),
    cliente_nuevo       INTEGER NOT NULL DEFAULT 0 CHECK (cliente_nuevo IN (0, 1)),
    momento             TEXT NOT NULL
);
CREATE INDEX recepcionista_accion_cita ON recepcionista_accion (cita_id);
CREATE TRIGGER recepcionista_accion_sin_borrar BEFORE DELETE ON recepcionista_accion
BEGIN SELECT RAISE(ABORT, 'Lo que hizo el recepcionista no se borra'); END;
CREATE TRIGGER recepcionista_accion_sin_cambios BEFORE UPDATE OF que, cita_id, antes, despues, comprobado,
    cliente_nuevo, momento ON recepcionista_accion
BEGIN SELECT RAISE(ABORT, 'Lo que hizo el recepcionista no se cambia'); END;
