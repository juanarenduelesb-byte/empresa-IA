-- Migración 0080: Hostelería, turnos y registro de jornada (25/12/2026; HO18 a HO20 de servicios/hosteleria/TERMINADO.md).
-- Estatuto de los Trabajadores, art. 34.3, 34.4 y 34.9 (servicios/hosteleria/normativa.md, apartado 3).
--
-- 1. El cuadrante se escribe y se cambia; al publicarlo queda una copia que no se toca, y es la que ve el equipo.
-- 2. Lo fichado no se cambia ni se borra: una corrección es otra fila que dice a cuál corrige, quién y por qué. Así el
--    registro se conserva entero (el art. 34.9 pide cuatro años; el programa no borra nada).
-- Horas del local, sin zona. Un turno que acaba antes de empezar termina al día siguiente.

CREATE TABLE puesto (
    id                  INTEGER PRIMARY KEY,
    nombre              TEXT NOT NULL UNIQUE COLLATE NOCASE CHECK (length(nombre) BETWEEN 2 AND 30),
    activo              INTEGER NOT NULL DEFAULT 1 CHECK (activo IN (0, 1))
);
INSERT INTO puesto (nombre) VALUES ('Cocina'), ('Sala'), ('Barra');

CREATE TABLE turno_ficha (
    persona_id          INTEGER PRIMARY KEY REFERENCES persona(id),
    puesto_id           INTEGER REFERENCES puesto(id),
    semana_min          INTEGER CHECK (semana_min IS NULL OR semana_min BETWEEN 0 AND 3600),
    menor               INTEGER NOT NULL DEFAULT 0 CHECK (menor IN (0, 1))
);

-- Los límites de la ley y, si el convenio dice otra cosa, los que ponga el dueño con su motivo.
CREATE TABLE turno_ajuste (
    id                  INTEGER PRIMARY KEY CHECK (id = 1),
    max_dia_min         INTEGER NOT NULL DEFAULT 540 CHECK (max_dia_min BETWEEN 60 AND 720),
    descanso_min        INTEGER NOT NULL DEFAULT 720 CHECK (descanso_min BETWEEN 720 AND 1440),
    convenio            TEXT CHECK (convenio IS NULL OR length(convenio) BETWEEN 5 AND 200),
    CHECK (max_dia_min <= 540 OR convenio IS NOT NULL)
);
INSERT INTO turno_ajuste (id) VALUES (1);

CREATE TABLE turno (
    id                  INTEGER PRIMARY KEY,
    persona_id          INTEGER NOT NULL REFERENCES persona(id),
    fecha               TEXT NOT NULL,
    inicio              TEXT NOT NULL CHECK (length(inicio) = 5),
    fin                 TEXT NOT NULL CHECK (length(fin) = 5 AND fin <> inicio),
    puesto_id           INTEGER NOT NULL REFERENCES puesto(id),
    nota                TEXT CHECK (nota IS NULL OR length(nota) <= 120),
    puesto_por          INTEGER NOT NULL REFERENCES persona(id),
    puesto_en           TEXT NOT NULL
);
CREATE INDEX turno_fecha ON turno (fecha, persona_id);

CREATE TABLE cuadrante_publicado (
    id                  INTEGER PRIMARY KEY,
    semana              TEXT NOT NULL,
    contenido           TEXT NOT NULL,
    -- Los avisos que tenía al publicarlo y por qué se publicó con ellos.
    avisos              TEXT NOT NULL,
    motivo              TEXT CHECK (motivo IS NULL OR length(motivo) BETWEEN 5 AND 300),
    persona_id          INTEGER NOT NULL REFERENCES persona(id),
    momento             TEXT NOT NULL,
    CHECK (avisos = '[]' OR motivo IS NOT NULL)
);
CREATE INDEX cuadrante_publicado_semana ON cuadrante_publicado (semana, id);

CREATE TABLE fichaje (
    id                  INTEGER PRIMARY KEY,
    persona_id          INTEGER NOT NULL REFERENCES persona(id),
    tipo                TEXT NOT NULL CHECK (tipo IN ('entrada', 'pausa', 'vuelta', 'salida')),
    momento             TEXT NOT NULL,
    apuntado_por        INTEGER NOT NULL REFERENCES persona(id),
    apuntado_en         TEXT NOT NULL,
    -- Una corrección: a cuál corrige (vacío si es uno que faltaba) y por qué. `quita` deja sin efecto al otro.
    corrige_id          INTEGER UNIQUE REFERENCES fichaje(id),
    quita               INTEGER NOT NULL DEFAULT 0 CHECK (quita IN (0, 1)),
    motivo              TEXT CHECK (motivo IS NULL OR length(motivo) BETWEEN 5 AND 200),
    CHECK (quita = 0 OR corrige_id IS NOT NULL),
    CHECK (corrige_id IS NULL OR motivo IS NOT NULL),
    -- Lo que no es una corrección lo apunta la propia persona y en el momento.
    CHECK (motivo IS NOT NULL OR (apuntado_por = persona_id AND apuntado_en = momento))
);
CREATE INDEX fichaje_persona ON fichaje (persona_id, momento, id);

-- La persona dice si está de acuerdo con una corrección de su registro.
CREATE TABLE fichaje_visto (
    fichaje_id          INTEGER PRIMARY KEY REFERENCES fichaje(id),
    conforme            INTEGER NOT NULL CHECK (conforme IN (0, 1)),
    nota                TEXT CHECK (nota IS NULL OR length(nota) <= 300),
    momento             TEXT NOT NULL,
    CHECK (conforme = 1 OR nota IS NOT NULL)
);
CREATE TABLE fichaje_peticion (
    id                  INTEGER PRIMARY KEY,
    persona_id          INTEGER NOT NULL REFERENCES persona(id),
    fecha               TEXT NOT NULL,
    texto               TEXT NOT NULL CHECK (length(texto) BETWEEN 5 AND 300),
    momento             TEXT NOT NULL
);
CREATE TABLE fichaje_peticion_fin (
    peticion_id         INTEGER PRIMARY KEY REFERENCES fichaje_peticion(id),
    respuesta           TEXT NOT NULL CHECK (length(respuesta) BETWEEN 3 AND 300),
    persona_id          INTEGER NOT NULL REFERENCES persona(id),
    momento             TEXT NOT NULL
);

CREATE TRIGGER cuadrante_publicado_sin_cambios BEFORE UPDATE ON cuadrante_publicado
BEGIN SELECT RAISE(ABORT, 'Un cuadrante publicado no se cambia'); END;
CREATE TRIGGER cuadrante_publicado_sin_borrar BEFORE DELETE ON cuadrante_publicado
BEGIN SELECT RAISE(ABORT, 'Un cuadrante publicado no se borra'); END;
CREATE TRIGGER fichaje_sin_cambios BEFORE UPDATE ON fichaje
BEGIN SELECT RAISE(ABORT, 'Un fichaje no se cambia'); END;
CREATE TRIGGER fichaje_sin_borrar BEFORE DELETE ON fichaje
BEGIN SELECT RAISE(ABORT, 'Un fichaje no se borra'); END;
CREATE TRIGGER fichaje_visto_sin_cambios BEFORE UPDATE ON fichaje_visto
BEGIN SELECT RAISE(ABORT, 'Una respuesta no se cambia'); END;
CREATE TRIGGER fichaje_visto_sin_borrar BEFORE DELETE ON fichaje_visto
BEGIN SELECT RAISE(ABORT, 'Una respuesta no se borra'); END;
CREATE TRIGGER fichaje_peticion_sin_cambios BEFORE UPDATE ON fichaje_peticion
BEGIN SELECT RAISE(ABORT, 'Una petición no se cambia'); END;
CREATE TRIGGER fichaje_peticion_sin_borrar BEFORE DELETE ON fichaje_peticion
BEGIN SELECT RAISE(ABORT, 'Una petición no se borra'); END;
CREATE TRIGGER fichaje_peticion_fin_sin_cambios BEFORE UPDATE ON fichaje_peticion_fin
BEGIN SELECT RAISE(ABORT, 'Una respuesta no se cambia'); END;
CREATE TRIGGER fichaje_peticion_fin_sin_borrar BEFORE DELETE ON fichaje_peticion_fin
BEGIN SELECT RAISE(ABORT, 'Una respuesta no se borra'); END;
