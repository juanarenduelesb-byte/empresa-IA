-- Migración 0004: módulos de Dental (C4, 03/12/2026).
-- Exención de IVA por servicio, odontograma FDI por pieza y cara, y plan de tratamiento por fases que pasa a
-- presupuesto. Todo con datos inventados en pruebas.

-- Exención de IVA por servicio (la marca el centro; el perfil trae una propuesta). La línea del ticket guarda
-- la marca que tenía el servicio al cobrar, para que un cambio posterior no reescriba lo cobrado (C5 factura).
ALTER TABLE servicio ADD COLUMN exento_iva INTEGER NOT NULL DEFAULT 0 CHECK (exento_iva IN (0, 1));
ALTER TABLE linea_ticket ADD COLUMN exento_iva INTEGER NOT NULL DEFAULT 0 CHECK (exento_iva IN (0, 1));

-- Odontograma: cada anotación es una fila nueva (historial completo); el estado actual de una pieza o cara es
-- la última anotación. `cara` vacía = la pieza entera. No se cambian ni se borran: se corrige con otra fila.
CREATE TABLE odontograma (
    id              INTEGER PRIMARY KEY,
    cliente_id      INTEGER NOT NULL REFERENCES cliente(id),
    pieza           INTEGER NOT NULL CHECK (
                        (pieza / 10 BETWEEN 1 AND 4 AND pieza % 10 BETWEEN 1 AND 8) OR
                        (pieza / 10 BETWEEN 5 AND 8 AND pieza % 10 BETWEEN 1 AND 5)),
    cara            TEXT NOT NULL DEFAULT '' CHECK (cara IN ('', 'O', 'M', 'D', 'V', 'L')),
    estado          TEXT NOT NULL,
    nota            TEXT,
    plan_linea_id   INTEGER,
    persona_id      INTEGER NOT NULL REFERENCES persona(id),
    momento         TEXT NOT NULL
);
CREATE INDEX odontograma_cliente ON odontograma (cliente_id, pieza, cara, id);
CREATE TRIGGER odontograma_sin_cambios BEFORE UPDATE ON odontograma
BEGIN SELECT RAISE(ABORT, 'Una anotación del odontograma no se modifica: se añade otra'); END;
CREATE TRIGGER odontograma_sin_borrar BEFORE DELETE ON odontograma
BEGIN SELECT RAISE(ABORT, 'Una anotación del odontograma no se borra: se añade otra'); END;

-- Plan de tratamiento. Estados: borrador (se editan las líneas) → presupuestado (número y precios fijos) →
-- aceptado (todo o en parte) o rechazado → terminado cuando todo lo aceptado está hecho.
CREATE TABLE plan_tratamiento (
    id                  INTEGER PRIMARY KEY,
    cliente_id          INTEGER NOT NULL REFERENCES cliente(id),
    titulo              TEXT NOT NULL,
    estado              TEXT NOT NULL DEFAULT 'borrador'
                        CHECK (estado IN ('borrador', 'presupuestado', 'aceptado', 'rechazado', 'terminado')),
    creado_por          INTEGER NOT NULL REFERENCES persona(id),
    creado              TEXT NOT NULL,
    presupuesto_numero  TEXT UNIQUE,
    presupuestado_en    TEXT,
    valido_hasta        TEXT,
    total_cent          INTEGER CHECK (total_cent IS NULL OR total_cent >= 0),
    decidido_en         TEXT,
    decidido_por        INTEGER REFERENCES persona(id),
    CHECK (estado = 'borrador' OR (presupuesto_numero IS NOT NULL AND total_cent IS NOT NULL))
);
CREATE INDEX plan_cliente ON plan_tratamiento (cliente_id, id);

-- Líneas del plan. Estados: propuesta → aceptada / no_aceptada (al decidir) → hecha (solo si aceptada).
-- «Pendiente» es lo aceptado que aún no está hecho.
CREATE TABLE plan_linea (
    id              INTEGER PRIMARY KEY,
    plan_id         INTEGER NOT NULL REFERENCES plan_tratamiento(id),
    fase            INTEGER NOT NULL CHECK (fase BETWEEN 1 AND 20),
    servicio_id     INTEGER NOT NULL REFERENCES servicio(id),
    descripcion     TEXT NOT NULL,
    pieza           INTEGER,
    cara            TEXT NOT NULL DEFAULT '' CHECK (cara IN ('', 'O', 'M', 'D', 'V', 'L')),
    precio_cent     INTEGER NOT NULL CHECK (precio_cent >= 0),
    exento_iva      INTEGER NOT NULL CHECK (exento_iva IN (0, 1)),
    estado          TEXT NOT NULL DEFAULT 'propuesta'
                    CHECK (estado IN ('propuesta', 'aceptada', 'no_aceptada', 'hecha')),
    hecha_en        TEXT,
    hecha_por       INTEGER REFERENCES persona(id),
    cita_id         INTEGER REFERENCES cita(id),
    CHECK (estado != 'hecha' OR hecha_en IS NOT NULL)
);
CREATE INDEX plan_linea_plan ON plan_linea (plan_id, fase, id);

-- Presentado el presupuesto, lo presupuestado no cambia: ni precio, ni servicio, ni pieza, ni se borran líneas.
CREATE TRIGGER plan_linea_fija BEFORE UPDATE OF plan_id, fase, servicio_id, descripcion, pieza, cara, precio_cent,
    exento_iva ON plan_linea
WHEN (SELECT estado FROM plan_tratamiento WHERE id = OLD.plan_id) != 'borrador'
BEGIN SELECT RAISE(ABORT, 'Un presupuesto presentado no se cambia: haz un plan nuevo'); END;
CREATE TRIGGER plan_linea_sin_borrar BEFORE DELETE ON plan_linea
WHEN (SELECT estado FROM plan_tratamiento WHERE id = OLD.plan_id) != 'borrador'
BEGIN SELECT RAISE(ABORT, 'Un presupuesto presentado no se cambia: haz un plan nuevo'); END;
CREATE TRIGGER plan_linea_alta_fija BEFORE INSERT ON plan_linea
WHEN (SELECT estado FROM plan_tratamiento WHERE id = NEW.plan_id) != 'borrador'
BEGIN SELECT RAISE(ABORT, 'Un presupuesto presentado no se cambia: haz un plan nuevo'); END;
