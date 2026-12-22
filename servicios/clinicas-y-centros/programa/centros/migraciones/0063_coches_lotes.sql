-- Migración 0063: Concesionario, lotes desde un archivo y reglas de los coches que se buscan (K4, 22/12/2026; CO2, CO3 y
-- CO6 de servicios/oficios/TERMINADO.md, en lo que no depende de salir a internet).
--
-- 1. `lote_plantilla`: qué columna del archivo de cada subasta va a cada dato. Lo asigna el dueño la primera vez y se
--    recuerda: cada subasta tiene su formato y no se ha leído ninguno, así que el programa no trae ninguna.
-- 2. `lote_busqueda`: los coches que interesan (marca, años, kilómetros, precio). Lo que no se dice no filtra.
-- Nada sale solo: ni se leen correos ni se mandan avisos (fase E, D-044).

-- 3. `lote.solo_anio`: del archivo solo vino el año de matriculación; `matriculado` es el 1 de enero y no pasa al stock.

ALTER TABLE lote ADD COLUMN solo_anio INTEGER NOT NULL DEFAULT 0 CHECK (solo_anio IN (0, 1));

CREATE TABLE lote_plantilla (
    origen              TEXT PRIMARY KEY CHECK (length(origen) BETWEEN 2 AND 80),
    columnas            TEXT NOT NULL,
    con_titulos         INTEGER NOT NULL CHECK (con_titulos IN (0, 1)),
    tributacion         TEXT NOT NULL CHECK (tributacion IN ('particular', 'rebu', 'exenta', 'franquicia', 'iva',
                                                             'fuera')),
    persona_id          INTEGER NOT NULL REFERENCES persona(id),
    momento             TEXT NOT NULL
);

CREATE TABLE lote_busqueda (
    id                  INTEGER PRIMARY KEY,
    nombre              TEXT NOT NULL UNIQUE CHECK (length(nombre) BETWEEN 2 AND 60),
    marcas              TEXT CHECK (marcas IS NULL OR length(marcas) <= 300),
    modelos             TEXT CHECK (modelos IS NULL OR length(modelos) <= 300),
    combustible         TEXT CHECK (combustible IS NULL OR combustible IN
                                    ('gasolina', 'diesel', 'hibrido', 'electrico', 'glp', 'otro')),
    cambio              TEXT CHECK (cambio IS NULL OR cambio IN ('manual', 'automatico')),
    anio_min            INTEGER CHECK (anio_min IS NULL OR anio_min BETWEEN 1900 AND 2100),
    km_max              INTEGER CHECK (km_max IS NULL OR km_max BETWEEN 0 AND 3000000),
    salida_max_cent     INTEGER CHECK (salida_max_cent IS NULL OR salida_max_cent > 0),
    -- 1: solo si el precio de salida cabe en la puja máxima.
    en_precio           INTEGER NOT NULL DEFAULT 0 CHECK (en_precio IN (0, 1)),
    activa              INTEGER NOT NULL DEFAULT 1 CHECK (activa IN (0, 1)),
    persona_id          INTEGER NOT NULL REFERENCES persona(id),
    momento             TEXT NOT NULL,
    CHECK (marcas IS NOT NULL OR modelos IS NOT NULL OR combustible IS NOT NULL OR cambio IS NOT NULL
           OR anio_min IS NOT NULL OR km_max IS NOT NULL OR salida_max_cent IS NOT NULL OR en_precio = 1)
);
