-- Migración 0081: Hostelería, reservas, sala y grupos (25/12/2026; HO21 a HO23 de servicios/hosteleria/TERMINADO.md).
-- RD 1086/2020, art. 30.8.e (comida testigo en encargos de más de 40 personas). Alergias: servicios/hosteleria/normativa.md.
--
-- La alergia que avisa una mesa es un dato de salud de alguien (RGPD, art. 9): se guarda solo cuál de las 14 es, sin texto
-- libre ni de quién, y se borra con el nombre y el teléfono a los días que diga el local después del servicio.

CREATE TABLE sala_ajuste (
    id                  INTEGER PRIMARY KEY CHECK (id = 1),
    borrar_dias         INTEGER NOT NULL DEFAULT 7 CHECK (borrar_dias BETWEEN 1 AND 90)
);
INSERT INTO sala_ajuste (id) VALUES (1);

CREATE TABLE sala_servicio (
    id                  INTEGER PRIMARY KEY,
    nombre              TEXT NOT NULL UNIQUE COLLATE NOCASE CHECK (length(nombre) BETWEEN 2 AND 30),
    desde               TEXT NOT NULL CHECK (length(desde) = 5),
    hasta               TEXT NOT NULL CHECK (length(hasta) = 5 AND hasta > desde),
    -- Cuánto se queda una mesa: a partir de ahí se puede volver a dar.
    estancia_min        INTEGER NOT NULL DEFAULT 120 CHECK (estancia_min BETWEEN 30 AND 360),
    dias                TEXT NOT NULL DEFAULT '0123456' CHECK (length(dias) BETWEEN 1 AND 7),
    activo              INTEGER NOT NULL DEFAULT 1 CHECK (activo IN (0, 1))
);
INSERT INTO sala_servicio (nombre, desde, hasta) VALUES ('Comida', '13:00', '15:30'), ('Cena', '20:30', '23:00');

CREATE TABLE sala_zona (
    id                  INTEGER PRIMARY KEY,
    nombre              TEXT NOT NULL UNIQUE COLLATE NOCASE CHECK (length(nombre) BETWEEN 2 AND 30),
    activo              INTEGER NOT NULL DEFAULT 1 CHECK (activo IN (0, 1))
);
CREATE TABLE sala_mesa (
    id                  INTEGER PRIMARY KEY,
    zona_id             INTEGER NOT NULL REFERENCES sala_zona(id),
    nombre              TEXT NOT NULL UNIQUE COLLATE NOCASE CHECK (length(nombre) BETWEEN 1 AND 12),
    plazas              INTEGER NOT NULL CHECK (plazas BETWEEN 1 AND 30),
    activo              INTEGER NOT NULL DEFAULT 1 CHECK (activo IN (0, 1))
);
-- Las mesas que se pueden juntar, de dos en dos y siempre con la de número más bajo delante.
CREATE TABLE sala_junta (
    mesa_a              INTEGER NOT NULL REFERENCES sala_mesa(id),
    mesa_b              INTEGER NOT NULL REFERENCES sala_mesa(id),
    PRIMARY KEY (mesa_a, mesa_b),
    CHECK (mesa_a < mesa_b)
);

CREATE TABLE menu_cerrado (
    id                  INTEGER PRIMARY KEY,
    nombre              TEXT NOT NULL UNIQUE COLLATE NOCASE CHECK (length(nombre) BETWEEN 2 AND 60),
    precio_cent         INTEGER NOT NULL CHECK (precio_cent BETWEEN 0 AND 1000000),
    activo              INTEGER NOT NULL DEFAULT 1 CHECK (activo IN (0, 1))
);
CREATE TABLE menu_cerrado_plato (
    menu_id             INTEGER NOT NULL REFERENCES menu_cerrado(id),
    plato_id            INTEGER NOT NULL REFERENCES plato(id),
    PRIMARY KEY (menu_id, plato_id)
);

CREATE TABLE sala_reserva (
    id                  INTEGER PRIMARY KEY,
    fecha               TEXT NOT NULL,
    servicio_id         INTEGER NOT NULL REFERENCES sala_servicio(id),
    hora                TEXT NOT NULL CHECK (length(hora) = 5),
    personas            INTEGER NOT NULL CHECK (personas BETWEEN 1 AND 500),
    -- Vacío cuando ya se han borrado los datos.
    nombre              TEXT CHECK (nombre IS NULL OR length(nombre) BETWEEN 1 AND 80),
    telefono            TEXT CHECK (telefono IS NULL OR length(telefono) BETWEEN 9 AND 20),
    nota                TEXT CHECK (nota IS NULL OR length(nota) <= 200),
    zona_id             INTEGER REFERENCES sala_zona(id),
    origen              TEXT NOT NULL CHECK (origen IN ('telefono', 'local')),
    estado              TEXT NOT NULL CHECK (estado IN ('espera', 'reservada', 'confirmada', 'sentada', 'terminada',
                                                        'no_vino', 'anulada')),
    avisada_en          TEXT,
    borrada_en          TEXT,
    -- Grupo con menú cerrado (HO23). La señal se cobra en el TPV: aquí solo se apunta.
    menu_id             INTEGER REFERENCES menu_cerrado(id),
    menu_precio_cent    INTEGER,
    encargo             INTEGER NOT NULL DEFAULT 0 CHECK (encargo IN (0, 1)),
    senal_cent          INTEGER NOT NULL DEFAULT 0 CHECK (senal_cent BETWEEN 0 AND 100000000),
    senal_en            TEXT,
    creada_por          INTEGER NOT NULL REFERENCES persona(id),
    creada_en           TEXT NOT NULL,
    CHECK ((menu_id IS NULL) = (menu_precio_cent IS NULL)),
    CHECK (borrada_en IS NULL OR (nombre IS NULL AND telefono IS NULL AND nota IS NULL))
);
CREATE INDEX sala_reserva_dia ON sala_reserva (fecha, servicio_id);
CREATE TABLE sala_reserva_mesa (
    reserva_id          INTEGER NOT NULL REFERENCES sala_reserva(id),
    mesa_id             INTEGER NOT NULL REFERENCES sala_mesa(id),
    PRIMARY KEY (reserva_id, mesa_id)
);
CREATE TABLE sala_reserva_alergia (
    reserva_id          INTEGER NOT NULL REFERENCES sala_reserva(id),
    codigo              INTEGER NOT NULL CHECK (codigo BETWEEN 1 AND 14),
    PRIMARY KEY (reserva_id, codigo)
);
-- Qué se hizo con cada reserva y quién, sin repetir los datos del cliente.
CREATE TABLE sala_reserva_paso (
    id                  INTEGER PRIMARY KEY,
    reserva_id          INTEGER NOT NULL REFERENCES sala_reserva(id),
    que                 TEXT NOT NULL,
    persona_id          INTEGER REFERENCES persona(id),
    momento             TEXT NOT NULL
);
CREATE INDEX sala_reserva_paso_de ON sala_reserva_paso (reserva_id);

-- Para qué encargo se guardó cada comida testigo.
ALTER TABLE comida_testigo ADD COLUMN reserva_id INTEGER REFERENCES sala_reserva(id);
