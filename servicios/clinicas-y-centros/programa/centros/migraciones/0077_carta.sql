-- Migración 0077: Hostelería, carta con alérgenos y coste por plato (24/12/2026; HO1 a HO7 de
-- servicios/hosteleria/TERMINADO.md). Normas en servicios/hosteleria/normativa.md.
--
-- 1. `ingrediente`: con sus alérgenos del anexo II del Reglamento (UE) 1169/2011. Sin revisar mientras nadie diga cuáles
--    lleva: `revisado_en` vacío. Cambiar de proveedor lo devuelve a «sin revisar».
-- 2. `plato`: receta con ingredientes y elaboraciones (un plato que va dentro de otro). Hereda los alérgenos.
-- 3. `carta_version`: cada cambio que se ve en la carta deja una versión entera, con quién, cuándo y qué. No se cambian.
-- Cantidades en décimas de la unidad (g, ml o ud); dinero en céntimos.

CREATE TABLE ingrediente (
    id                  INTEGER PRIMARY KEY,
    nombre              TEXT NOT NULL UNIQUE COLLATE NOCASE CHECK (length(nombre) BETWEEN 2 AND 80),
    unidad              TEXT NOT NULL CHECK (unidad IN ('g', 'ml', 'ud')),
    activo              INTEGER NOT NULL DEFAULT 1 CHECK (activo IN (0, 1)),
    revisado_por        INTEGER REFERENCES persona(id),
    revisado_en         TEXT,
    creado_por          INTEGER NOT NULL REFERENCES persona(id),
    creado_en           TEXT NOT NULL,
    CHECK ((revisado_por IS NULL) = (revisado_en IS NULL))
);

CREATE TABLE ingrediente_alergeno (
    ingrediente_id      INTEGER NOT NULL REFERENCES ingrediente(id),
    codigo              INTEGER NOT NULL CHECK (codigo BETWEEN 1 AND 14),
    tipo                TEXT NOT NULL CHECK (tipo IN ('contiene', 'puede')),
    detalle             TEXT CHECK (detalle IS NULL OR length(detalle) <= 200),
    PRIMARY KEY (ingrediente_id, codigo)
);

-- Lo que se ha pagado cada vez: el último precio es el del coste.
CREATE TABLE ingrediente_precio (
    id                  INTEGER PRIMARY KEY,
    ingrediente_id      INTEGER NOT NULL REFERENCES ingrediente(id),
    proveedor           TEXT NOT NULL CHECK (length(proveedor) BETWEEN 2 AND 80),
    formato             TEXT NOT NULL CHECK (length(formato) BETWEEN 1 AND 60),
    cantidad_d          INTEGER NOT NULL CHECK (cantidad_d BETWEEN 1 AND 100000000),
    precio_cent         INTEGER NOT NULL CHECK (precio_cent BETWEEN 0 AND 10000000),
    fecha               TEXT NOT NULL,
    persona_id          INTEGER NOT NULL REFERENCES persona(id),
    momento             TEXT NOT NULL
);
CREATE INDEX ingrediente_precio_de ON ingrediente_precio (ingrediente_id, fecha, id);
CREATE TRIGGER ingrediente_precio_sin_cambios BEFORE UPDATE ON ingrediente_precio
BEGIN SELECT RAISE(ABORT, 'Un precio apuntado no cambia: se apunta otro'); END;
CREATE TRIGGER ingrediente_precio_sin_borrar BEFORE DELETE ON ingrediente_precio
BEGIN SELECT RAISE(ABORT, 'Un precio apuntado no se borra: se apunta otro'); END;

CREATE TABLE plato (
    id                  INTEGER PRIMARY KEY,
    nombre              TEXT NOT NULL UNIQUE COLLATE NOCASE CHECK (length(nombre) BETWEEN 2 AND 80),
    tipo                TEXT NOT NULL CHECK (tipo IN ('plato', 'elaboracion')),
    categoria           TEXT CHECK (categoria IS NULL OR length(categoria) BETWEEN 2 AND 40),
    descripcion         TEXT CHECK (descripcion IS NULL OR length(descripcion) <= 300),
    -- Plato: raciones que salen. Elaboración: cantidad que sale, en décimas de su unidad.
    rinde_d             INTEGER NOT NULL CHECK (rinde_d BETWEEN 1 AND 100000000),
    unidad              TEXT NOT NULL CHECK (unidad IN ('racion', 'g', 'ml', 'ud')),
    precio_cent         INTEGER CHECK (precio_cent IS NULL OR precio_cent BETWEEN 0 AND 1000000),
    en_carta            INTEGER NOT NULL DEFAULT 0 CHECK (en_carta IN (0, 1)),
    activo              INTEGER NOT NULL DEFAULT 1 CHECK (activo IN (0, 1)),
    CHECK ((tipo = 'plato') = (unidad = 'racion')),
    CHECK (en_carta = 0 OR (tipo = 'plato' AND activo = 1 AND categoria IS NOT NULL AND precio_cent IS NOT NULL))
);

CREATE TABLE plato_linea (
    id                  INTEGER PRIMARY KEY,
    plato_id            INTEGER NOT NULL REFERENCES plato(id),
    ingrediente_id      INTEGER REFERENCES ingrediente(id),
    elaboracion_id      INTEGER REFERENCES plato(id),
    cantidad_d          INTEGER NOT NULL CHECK (cantidad_d BETWEEN 1 AND 100000000),
    -- Lo que se tira al limpiarlo, en puntos básicos: 200 g limpios con un 20 % de merma son 250 g comprados.
    merma_bp            INTEGER NOT NULL DEFAULT 0 CHECK (merma_bp BETWEEN 0 AND 9000),
    CHECK ((ingrediente_id IS NULL) <> (elaboracion_id IS NULL)),
    CHECK (elaboracion_id IS NULL OR elaboracion_id <> plato_id)
);
CREATE INDEX plato_linea_de ON plato_linea (plato_id);

-- «Puede contener» que añade cocina, con su motivo. Es información voluntaria: va aparte de los 14.
CREATE TABLE plato_puede (
    plato_id            INTEGER NOT NULL REFERENCES plato(id),
    codigo              INTEGER NOT NULL CHECK (codigo BETWEEN 1 AND 14),
    motivo              TEXT NOT NULL CHECK (length(motivo) BETWEEN 5 AND 200),
    PRIMARY KEY (plato_id, codigo)
);

CREATE TABLE carta_ajuste (
    id                  INTEGER PRIMARY KEY CHECK (id = 1),
    -- IVA que llevan los precios de la carta: lo pone el dueño (el programa no lo propone).
    iva_bp              INTEGER CHECK (iva_bp IS NULL OR iva_bp BETWEEN 0 AND 3000),
    margen_min_bp       INTEGER CHECK (margen_min_bp IS NULL OR margen_min_bp BETWEEN 0 AND 9900)
);
INSERT INTO carta_ajuste (id) VALUES (1);

CREATE TABLE carta_version (
    numero              INTEGER PRIMARY KEY,
    persona_id          INTEGER NOT NULL REFERENCES persona(id),
    momento             TEXT NOT NULL,
    que                 TEXT NOT NULL,
    contenido           TEXT NOT NULL,
    huella              TEXT NOT NULL CHECK (length(huella) = 64)
);
CREATE TRIGGER carta_version_sin_cambios BEFORE UPDATE ON carta_version
BEGIN SELECT RAISE(ABORT, 'Una versión de la carta no cambia'); END;
CREATE TRIGGER carta_version_sin_borrar BEFORE DELETE ON carta_version
BEGIN SELECT RAISE(ABORT, 'Una versión de la carta no se borra'); END;
