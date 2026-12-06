-- Migración 0019: notas de sesión confidenciales de psicología (D1, PS1, 06/12/2026).
-- Solo las lee quien las escribe: ni dirección ni recepción, tampoco por la API ni en exportar. El texto se
-- guarda cifrado con una clave de cada profesional (`confidencial.py`); en la base no hay nada en claro.
-- Como el resto de notas, no se cambian ni se borran: una corrección es otra nota que apunta a la anterior.

-- Clave de cada profesional para sus notas, envuelta (cifrada) con una clave derivada de la del centro y de su
-- número de persona: copiarla a otra fila no sirve para leer nada.
CREATE TABLE clave_notas (
    persona_id      INTEGER PRIMARY KEY REFERENCES persona(id),
    envuelta        TEXT NOT NULL,
    creada          TEXT NOT NULL
);
CREATE TRIGGER clave_notas_sin_cambios BEFORE UPDATE ON clave_notas
BEGIN SELECT RAISE(ABORT, 'La clave de las notas de un profesional no se cambia'); END;
CREATE TRIGGER clave_notas_sin_borrar BEFORE DELETE ON clave_notas
BEGIN SELECT RAISE(ABORT, 'La clave de las notas de un profesional no se borra'); END;

CREATE TABLE nota_confidencial (
    id              INTEGER PRIMARY KEY,
    cliente_id      INTEGER NOT NULL REFERENCES cliente(id),
    persona_id      INTEGER NOT NULL REFERENCES persona(id),
    cita_id         INTEGER REFERENCES cita(id),
    momento         TEXT NOT NULL,
    contenido       BLOB NOT NULL,
    corrige_id      INTEGER REFERENCES nota_confidencial(id)
);
CREATE INDEX nota_confidencial_cliente ON nota_confidencial (cliente_id, persona_id, momento);
CREATE TRIGGER nota_confidencial_sin_cambios BEFORE UPDATE ON nota_confidencial
BEGIN SELECT RAISE(ABORT, 'Las notas confidenciales no se modifican: escribe una corrección'); END;
CREATE TRIGGER nota_confidencial_sin_borrar BEFORE DELETE ON nota_confidencial
BEGIN SELECT RAISE(ABORT, 'Las notas confidenciales no se borran'); END;
