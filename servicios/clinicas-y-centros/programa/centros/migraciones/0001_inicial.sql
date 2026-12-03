-- Migración 0001: tablas del núcleo de centros (C1, 03/12/2026).
-- Un archivo SQLite = un centro (programa instalado en su ordenador, D-041).
-- Importes en céntimos (enteros) y fechas en texto ISO local 'AAAA-MM-DDTHH:MM'.

CREATE TABLE centro (
    id              INTEGER PRIMARY KEY CHECK (id = 1),
    nombre          TEXT NOT NULL,
    sector          TEXT NOT NULL,
    nif             TEXT,
    direccion       TEXT,
    telefono        TEXT,
    creado          TEXT NOT NULL
);

-- Tramos de apertura por día de la semana (0 = lunes). Puede haber varios por día (mañana y tarde).
CREATE TABLE horario (
    id              INTEGER PRIMARY KEY,
    dia_semana      INTEGER NOT NULL CHECK (dia_semana BETWEEN 0 AND 6),
    abre            TEXT NOT NULL,
    cierra          TEXT NOT NULL,
    CHECK (abre < cierra)
);

CREATE TABLE persona (
    id                      INTEGER PRIMARY KEY,
    nombre                  TEXT NOT NULL,
    rol                     TEXT NOT NULL CHECK (rol IN ('admin', 'profesional', 'recepcion')),
    pin_hash                TEXT NOT NULL,
    comision_servicios_bp   INTEGER NOT NULL DEFAULT 0 CHECK (comision_servicios_bp BETWEEN 0 AND 10000),
    comision_productos_bp   INTEGER NOT NULL DEFAULT 0 CHECK (comision_productos_bp BETWEEN 0 AND 10000),
    tiene_agenda            INTEGER NOT NULL DEFAULT 1 CHECK (tiene_agenda IN (0, 1)),
    activa                  INTEGER NOT NULL DEFAULT 1 CHECK (activa IN (0, 1))
);

CREATE TABLE sala (
    id              INTEGER PRIMARY KEY,
    nombre          TEXT NOT NULL UNIQUE,
    activa          INTEGER NOT NULL DEFAULT 1 CHECK (activa IN (0, 1))
);

CREATE TABLE servicio (
    id              INTEGER PRIMARY KEY,
    nombre          TEXT NOT NULL UNIQUE,
    duracion_min    INTEGER NOT NULL CHECK (duracion_min > 0),
    precio_cent     INTEGER NOT NULL CHECK (precio_cent >= 0),
    necesita_sala   INTEGER NOT NULL DEFAULT 1 CHECK (necesita_sala IN (0, 1)),
    precio_ejemplo  INTEGER NOT NULL DEFAULT 0 CHECK (precio_ejemplo IN (0, 1)),
    activo          INTEGER NOT NULL DEFAULT 1 CHECK (activo IN (0, 1))
);

CREATE TABLE producto (
    id              INTEGER PRIMARY KEY,
    nombre          TEXT NOT NULL UNIQUE,
    precio_cent     INTEGER NOT NULL CHECK (precio_cent >= 0),
    stock           INTEGER NOT NULL DEFAULT 0 CHECK (stock >= 0),
    stock_minimo    INTEGER NOT NULL DEFAULT 0 CHECK (stock_minimo >= 0),
    activo          INTEGER NOT NULL DEFAULT 1 CHECK (activo IN (0, 1))
);

CREATE TABLE cliente (
    id                      INTEGER PRIMARY KEY,
    nombre                  TEXT NOT NULL,
    apellidos               TEXT,
    telefono                TEXT,
    email                   TEXT,
    fecha_nacimiento        TEXT,
    acepta_comunicaciones   INTEGER NOT NULL DEFAULT 0 CHECK (acepta_comunicaciones IN (0, 1)),
    avisos                  TEXT,
    notas                   TEXT,
    ficha                   TEXT NOT NULL DEFAULT '{}',
    creado                  TEXT NOT NULL
);

CREATE TABLE cita (
    id              INTEGER PRIMARY KEY,
    cliente_id      INTEGER NOT NULL REFERENCES cliente(id),
    persona_id      INTEGER NOT NULL REFERENCES persona(id),
    sala_id         INTEGER REFERENCES sala(id),
    servicio_id     INTEGER NOT NULL REFERENCES servicio(id),
    inicio          TEXT NOT NULL,
    fin             TEXT NOT NULL,
    estado          TEXT NOT NULL DEFAULT 'pendiente'
                    CHECK (estado IN ('pendiente', 'hecha', 'anulada', 'no_vino')),
    notas           TEXT,
    CHECK (inicio < fin)
);
CREATE INDEX cita_persona_inicio ON cita (persona_id, inicio);
CREATE INDEX cita_sala_inicio ON cita (sala_id, inicio);

CREATE TABLE bono (
    id              INTEGER PRIMARY KEY,
    cliente_id      INTEGER NOT NULL REFERENCES cliente(id),
    servicio_id     INTEGER NOT NULL REFERENCES servicio(id),
    sesiones_total  INTEGER NOT NULL CHECK (sesiones_total > 0),
    sesiones_usadas INTEGER NOT NULL DEFAULT 0,
    precio_cent     INTEGER NOT NULL CHECK (precio_cent >= 0),
    vendido         TEXT NOT NULL,
    caduca          TEXT,
    CHECK (sesiones_usadas BETWEEN 0 AND sesiones_total)
);

-- Cada sesión descontada, con la cita a la que corresponde (una cita no descuenta dos veces).
CREATE TABLE bono_uso (
    id              INTEGER PRIMARY KEY,
    bono_id         INTEGER NOT NULL REFERENCES bono(id),
    cita_id         INTEGER NOT NULL UNIQUE REFERENCES cita(id),
    fecha           TEXT NOT NULL
);

CREATE TABLE ticket (
    id              INTEGER PRIMARY KEY,
    numero          TEXT NOT NULL UNIQUE,
    fecha           TEXT NOT NULL,
    cliente_id      INTEGER REFERENCES cliente(id),
    cobrado_por     INTEGER NOT NULL REFERENCES persona(id),
    total_cent      INTEGER NOT NULL CHECK (total_cent >= 0),
    anulado         INTEGER NOT NULL DEFAULT 0 CHECK (anulado IN (0, 1))
);

CREATE TABLE linea_ticket (
    id              INTEGER PRIMARY KEY,
    ticket_id       INTEGER NOT NULL REFERENCES ticket(id),
    tipo            TEXT NOT NULL CHECK (tipo IN ('servicio', 'producto', 'bono')),
    ref_id          INTEGER NOT NULL,
    descripcion     TEXT NOT NULL,
    cantidad        INTEGER NOT NULL CHECK (cantidad > 0),
    precio_unit_cent INTEGER NOT NULL CHECK (precio_unit_cent >= 0),
    total_cent      INTEGER NOT NULL CHECK (total_cent >= 0),
    persona_id      INTEGER REFERENCES persona(id),
    cita_id         INTEGER REFERENCES cita(id),
    bono_id         INTEGER REFERENCES bono(id)
);

CREATE TABLE cobro (
    id              INTEGER PRIMARY KEY,
    ticket_id       INTEGER NOT NULL REFERENCES ticket(id),
    forma           TEXT NOT NULL CHECK (forma IN ('efectivo', 'tarjeta', 'bizum', 'transferencia')),
    importe_cent    INTEGER NOT NULL CHECK (importe_cent > 0)
);

CREATE TABLE cierre_caja (
    id                      INTEGER PRIMARY KEY,
    fecha                   TEXT NOT NULL UNIQUE,
    tickets                 INTEGER NOT NULL,
    total_cent              INTEGER NOT NULL,
    por_forma               TEXT NOT NULL,
    fondo_inicial_cent      INTEGER NOT NULL,
    efectivo_esperado_cent  INTEGER NOT NULL,
    efectivo_contado_cent   INTEGER NOT NULL,
    diferencia_cent         INTEGER NOT NULL,
    cerrado_por             INTEGER NOT NULL REFERENCES persona(id),
    cerrado_en              TEXT NOT NULL
);
