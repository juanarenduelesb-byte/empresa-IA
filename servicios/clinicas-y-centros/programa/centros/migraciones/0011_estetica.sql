-- Migración 0011: Estética terminada (B4, 04/12/2026).
-- Servicios que piden un consentimiento firmado (la cita avisa si falta) y notas de cada sesión.

-- Nombre del consentimiento que pide el servicio («Fotodepilación», «Peeling»…). Si el cliente no lo tiene
-- firmado y sin retirar, la cita lo dice en la agenda y en «Hoy». No bloquea: avisa.
ALTER TABLE servicio ADD COLUMN consentimiento TEXT
    CHECK (consentimiento IS NULL OR length(consentimiento) BETWEEN 1 AND 120);

-- Centros de estética que ya existían: la fotodepilación de ejemplo pide su consentimiento.
UPDATE servicio SET consentimiento = 'Fotodepilación'
 WHERE nombre = 'Sesión de fotodepilación' AND (SELECT sector FROM centro) = 'estetica';

-- Notas de cada sesión: qué se hizo, en qué zona, con qué ajustes y cómo respondió la piel. Las escribe y
-- las lee el equipo que atiende (dirección y profesionales; recepción no). No se cambian ni se borran: una
-- corrección es otra nota que apunta a la que corrige.
CREATE TABLE nota_sesion (
    id              INTEGER PRIMARY KEY,
    cliente_id      INTEGER NOT NULL REFERENCES cliente(id),
    cita_id         INTEGER REFERENCES cita(id),
    persona_id      INTEGER NOT NULL REFERENCES persona(id),
    momento         TEXT NOT NULL,
    zona            TEXT CHECK (zona IS NULL OR length(zona) BETWEEN 1 AND 60),
    ajustes         TEXT CHECK (ajustes IS NULL OR length(ajustes) BETWEEN 1 AND 300),
    texto           TEXT NOT NULL CHECK (length(texto) BETWEEN 1 AND 2000),
    corrige_id      INTEGER REFERENCES nota_sesion(id)
);
CREATE INDEX nota_sesion_cliente ON nota_sesion (cliente_id, momento);
CREATE TRIGGER nota_sesion_sin_cambios BEFORE UPDATE ON nota_sesion
BEGIN SELECT RAISE(ABORT, 'Las notas de sesión no se modifican: escribe otra que la corrija'); END;
CREATE TRIGGER nota_sesion_sin_borrar BEFORE DELETE ON nota_sesion
BEGIN SELECT RAISE(ABORT, 'Las notas de sesión no se borran'); END;
