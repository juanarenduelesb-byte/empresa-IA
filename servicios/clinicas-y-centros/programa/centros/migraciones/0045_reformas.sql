-- rehace-tablas (ver db.py: se aplica con las claves ajenas apagadas y se comprueban todas antes de confirmar)
-- Migración 0045: Reformas I, base (R1, 14/12/2026; RE8 y RE10 de servicios/oficios/TERMINADO.md). Perfil
-- `reformas` del programa de centros (D-051). Se aplica a todos los centros, pero solo Reformas usa estas tablas.
--
-- 1. Banco de precios propio (RE8): partidas con código, unidad, descripción y precio sin IVA en céntimos, y su
--    descompuesto (mano de obra, material, maquinaria y subcontrata), que suma el precio. El descompuesto puede
--    faltar (todo o nada): entonces R3 no puede comprobar el 40 % de materiales del art. 91.Uno.2.10.º c) de la
--    Ley 37/1992 y lo dirá. Las partidas no se borran (se dan de baja), salvo al deshacer la importación que las
--    trajo si nadie las ha usado. El presupuesto (R2) copia el precio y el descompuesto: cambiar el banco no
--    cambia un presupuesto hecho.
-- 2. Obras (RE10): cliente, dirección, tipo (lo pide el 91.Uno.2.10.º a), estado y fechas (inicio, fin previsto
--    y fin real) y cuándo terminó la construcción o rehabilitación de la vivienda (91.Uno.2.10.º b), como año o
--    como fecha). No se borran: se anulan. Cada cambio de estado queda en `obra_estado` (quién, cuándo, de qué a
--    qué), que no se cambia ni se borra, y la obra solo cambia de estado si antes se ha apuntado ahí.
-- 3. Importar partidas: importacion e importacion_alta se rehacen para ampliar sus CHECK (como en la 0033).

CREATE TABLE partida (
    id                  INTEGER PRIMARY KEY,
    codigo              TEXT NOT NULL UNIQUE CHECK (length(codigo) BETWEEN 1 AND 20 AND codigo NOT GLOB '*[ ]*'),
    capitulo            TEXT CHECK (capitulo IS NULL OR length(capitulo) BETWEEN 1 AND 60),
    descripcion         TEXT NOT NULL CHECK (length(descripcion) BETWEEN 1 AND 500),
    unidad              TEXT NOT NULL CHECK (length(unidad) BETWEEN 1 AND 10),
    precio_cent         INTEGER NOT NULL CHECK (precio_cent BETWEEN 0 AND 100000000),
    mano_obra_cent      INTEGER CHECK (mano_obra_cent IS NULL OR mano_obra_cent >= 0),
    material_cent       INTEGER CHECK (material_cent IS NULL OR material_cent >= 0),
    maquinaria_cent     INTEGER CHECK (maquinaria_cent IS NULL OR maquinaria_cent >= 0),
    subcontrata_cent    INTEGER CHECK (subcontrata_cent IS NULL OR subcontrata_cent >= 0),
    precio_ejemplo      INTEGER NOT NULL DEFAULT 0 CHECK (precio_ejemplo IN (0, 1)),
    activa              INTEGER NOT NULL DEFAULT 1 CHECK (activa IN (0, 1)),
    creado              TEXT NOT NULL,
    cambiado            TEXT,
    -- El descompuesto va entero o no va, y si va suma el precio (céntimo a céntimo).
    CHECK ((mano_obra_cent IS NULL) = (material_cent IS NULL) AND (material_cent IS NULL) = (maquinaria_cent IS NULL)
           AND (maquinaria_cent IS NULL) = (subcontrata_cent IS NULL)),
    CHECK (mano_obra_cent IS NULL
           OR mano_obra_cent + material_cent + maquinaria_cent + subcontrata_cent = precio_cent)
);
CREATE INDEX partida_capitulo ON partida (capitulo, codigo);
CREATE TRIGGER partida_sin_borrar BEFORE DELETE ON partida
WHEN NOT EXISTS (SELECT 1 FROM importacion_alta ia JOIN importacion i ON i.id = ia.importacion_id
                 WHERE ia.tabla = 'partida' AND ia.ref_id = OLD.id AND i.deshecha_en IS NULL)
BEGIN SELECT RAISE(ABORT, 'Las partidas del banco de precios no se borran: se dan de baja'); END;

CREATE TABLE obra (
    id                  INTEGER PRIMARY KEY,
    numero              TEXT NOT NULL UNIQUE CHECK (numero GLOB 'OB-[0-9][0-9][0-9][0-9]-[0-9]*'),
    cliente_id          INTEGER NOT NULL REFERENCES cliente(id),
    nombre              TEXT NOT NULL CHECK (length(nombre) BETWEEN 1 AND 120),
    direccion           TEXT NOT NULL CHECK (length(direccion) BETWEEN 1 AND 200),
    codigo_postal       TEXT CHECK (codigo_postal IS NULL OR (length(codigo_postal) = 5
                                                              AND codigo_postal NOT GLOB '*[^0-9]*')),
    municipio           TEXT CHECK (municipio IS NULL OR length(municipio) BETWEEN 1 AND 80),
    tipo                TEXT NOT NULL CHECK (tipo IN ('vivienda_particular', 'comunidad', 'vivienda_alquilada',
                                                      'local', 'otra_constructora')),
    -- Cuándo terminó la construcción o la última rehabilitación de la vivienda (91.Uno.2.10.º b): año o fecha.
    vivienda_terminada  TEXT CHECK (vivienda_terminada IS NULL
                                    OR vivienda_terminada GLOB '[12][0-9][0-9][0-9]'
                                    OR vivienda_terminada GLOB '[12][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]'),
    estado              TEXT NOT NULL DEFAULT 'presupuesto'
                        CHECK (estado IN ('presupuesto', 'aceptada', 'en_obra', 'parada', 'terminada', 'cerrada',
                                          'anulada')),
    inicio              TEXT CHECK (inicio IS NULL OR inicio GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]'),
    fin_previsto        TEXT CHECK (fin_previsto IS NULL
                                    OR fin_previsto GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]'),
    fin_real            TEXT CHECK (fin_real IS NULL OR fin_real GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]'),
    jefe_id             INTEGER REFERENCES persona(id),
    notas               TEXT CHECK (notas IS NULL OR length(notas) BETWEEN 1 AND 1000),
    persona_id          INTEGER NOT NULL REFERENCES persona(id),
    creado              TEXT NOT NULL,
    CHECK (fin_previsto IS NULL OR inicio IS NULL OR fin_previsto >= inicio),
    CHECK (fin_real IS NULL OR (inicio IS NOT NULL AND fin_real >= inicio)),
    -- Una vivienda lleva cuándo se terminó (o se deja en blanco si no se sabe); un local u obra para otra
    -- constructora no lo necesita para el 10 % y no lo lleva.
    CHECK (vivienda_terminada IS NULL OR tipo IN ('vivienda_particular', 'comunidad', 'vivienda_alquilada'))
);
CREATE INDEX obra_cliente ON obra (cliente_id);
CREATE INDEX obra_estado_actual ON obra (estado);
CREATE TRIGGER obra_sin_borrar BEFORE DELETE ON obra
BEGIN SELECT RAISE(ABORT, 'Las obras no se borran: se anulan'); END;
CREATE TRIGGER obra_mismo_cliente BEFORE UPDATE OF cliente_id, numero ON obra
WHEN NEW.cliente_id != OLD.cliente_id OR NEW.numero != OLD.numero
BEGIN SELECT RAISE(ABORT, 'Una obra no cambia de número ni de cliente: anúlala y abre otra'); END;

-- Estados de la obra: presupuesto → aceptada → en_obra ⇄ parada → terminada → cerrada; anulada desde cualquiera
-- que no esté cerrada. Los pasos permitidos los dice `obras.PASOS`; aquí, que cada cambio quede apuntado.
CREATE TABLE obra_estado (
    id              INTEGER PRIMARY KEY,
    obra_id         INTEGER NOT NULL REFERENCES obra(id),
    desde           TEXT NOT NULL,
    hasta           TEXT NOT NULL CHECK (hasta IN ('aceptada', 'en_obra', 'parada', 'terminada', 'cerrada',
                                                   'anulada', 'presupuesto')),
    persona_id      INTEGER NOT NULL REFERENCES persona(id),
    momento         TEXT NOT NULL,
    nota            TEXT CHECK (nota IS NULL OR length(nota) BETWEEN 1 AND 300),
    CHECK (desde != hasta)
);
CREATE INDEX obra_estado_obra ON obra_estado (obra_id, id);
CREATE TRIGGER obra_estado_sin_cambios BEFORE UPDATE ON obra_estado
BEGIN SELECT RAISE(ABORT, 'La historia de estados de la obra no se cambia'); END;
CREATE TRIGGER obra_estado_sin_borrar BEFORE DELETE ON obra_estado
BEGIN SELECT RAISE(ABORT, 'La historia de estados de la obra no se borra'); END;
CREATE TRIGGER obra_cambio_estado BEFORE UPDATE OF estado ON obra
WHEN NEW.estado != OLD.estado AND NOT EXISTS (
    SELECT 1 FROM obra_estado WHERE id = (SELECT MAX(id) FROM obra_estado WHERE obra_id = NEW.id)
    AND desde = OLD.estado AND hasta = NEW.estado)
BEGIN SELECT RAISE(ABORT, 'Una obra cambia de estado apuntándolo antes en su historia'); END;
CREATE TRIGGER obra_cerrada BEFORE UPDATE OF estado ON obra
WHEN OLD.estado IN ('cerrada', 'anulada') AND NEW.estado != OLD.estado
BEGIN SELECT RAISE(ABORT, 'Una obra cerrada o anulada ya no cambia de estado'); END;

-- Importar partidas: se amplían los CHECK de importacion e importacion_alta (como en la 0033). Los disparadores de
-- vehículos de la 0033 nombran estas tablas: con legacy_alter_table, SQLite no los comprueba al renombrar (en ese
-- momento la tabla vieja ya no está) y siguen apuntando a `importacion` por su nombre, que vuelve a existir.
PRAGMA legacy_alter_table = ON;
CREATE TABLE importacion_nueva (
    id              INTEGER PRIMARY KEY,
    tipo            TEXT NOT NULL
                    CHECK (tipo IN ('clientes', 'servicios', 'productos', 'bonos', 'citas', 'ventas', 'vehiculos',
                                    'partidas')),
    archivo         TEXT NOT NULL,
    hoja            TEXT,
    persona_id      INTEGER NOT NULL REFERENCES persona(id),
    momento         TEXT NOT NULL,
    filas           INTEGER NOT NULL,
    creadas         INTEGER NOT NULL,
    repetidas       INTEGER NOT NULL,
    errores         INTEGER NOT NULL,
    deshecha_en     TEXT,
    deshecha_por    INTEGER REFERENCES persona(id),
    quitadas        INTEGER,
    se_quedan       INTEGER
);
INSERT INTO importacion_nueva SELECT id, tipo, archivo, hoja, persona_id, momento, filas, creadas, repetidas, errores,
    deshecha_en, deshecha_por, quitadas, se_quedan FROM importacion;
DROP TABLE importacion;
ALTER TABLE importacion_nueva RENAME TO importacion;

CREATE TABLE importacion_alta_nueva (
    importacion_id  INTEGER NOT NULL REFERENCES importacion(id),
    tabla           TEXT NOT NULL
                    CHECK (tabla IN ('cliente', 'servicio', 'producto', 'bono', 'cita', 'venta_importada', 'vehiculo',
                                     'partida')),
    ref_id          INTEGER NOT NULL,
    PRIMARY KEY (importacion_id, tabla, ref_id)
);
INSERT INTO importacion_alta_nueva SELECT importacion_id, tabla, ref_id FROM importacion_alta;
DROP TABLE importacion_alta;
ALTER TABLE importacion_alta_nueva RENAME TO importacion_alta;
PRAGMA legacy_alter_table = OFF;
