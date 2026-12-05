-- Lista de espera (C2, N6): quién quiere un hueco antes, para qué servicio, con quién y cuándo le viene bien.
-- Al liberarse un hueco, el programa propone a quién avisar. Nada se envía solo: el aviso es un WhatsApp que
-- abre recepción con un toque, y queda apuntado cuándo se avisó.
CREATE TABLE espera (
    id              INTEGER PRIMARY KEY,
    cliente_id      INTEGER NOT NULL REFERENCES cliente(id),
    servicio_id     INTEGER NOT NULL REFERENCES servicio(id),
    persona_id      INTEGER REFERENCES persona(id),          -- NULL: le vale cualquiera del equipo
    desde           TEXT NOT NULL,                            -- AAAA-MM-DD
    hasta           TEXT,                                     -- NULL: sin fecha límite
    franja          TEXT NOT NULL DEFAULT 'cualquiera' CHECK (franja IN ('cualquiera', 'manana', 'tarde')),
    nota            TEXT,
    estado          TEXT NOT NULL DEFAULT 'esperando' CHECK (estado IN ('esperando', 'citado', 'quitado')),
    creado_en       TEXT NOT NULL,
    creado_por      INTEGER NOT NULL REFERENCES persona(id),
    avisado_en      TEXT,
    avisos          INTEGER NOT NULL DEFAULT 0,
    cita_id         INTEGER REFERENCES cita(id),
    cerrado_en      TEXT,
    CHECK (hasta IS NULL OR hasta >= desde),
    CHECK (estado != 'citado' OR cita_id IS NOT NULL)
);
CREATE INDEX espera_estado ON espera (estado, creado_en);

-- Dental (idea 4 del informe del 04/12): cada línea del ticket puede decir qué tratamiento del plan cobra, para
-- ver en la ficha lo hecho y sin cobrar y no cobrar dos veces lo mismo.
ALTER TABLE linea_ticket ADD COLUMN plan_linea_id INTEGER REFERENCES plan_linea(id);
CREATE INDEX linea_ticket_plan ON linea_ticket (plan_linea_id) WHERE plan_linea_id IS NOT NULL;
