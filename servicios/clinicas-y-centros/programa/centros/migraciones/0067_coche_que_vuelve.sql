-- rehace-tablas (ver db.py: se aplica con las claves ajenas apagadas y se comprueban todas antes de confirmar)
-- Migración 0067: Concesionario, el coche que vuelve a la casa (repaso de K1 a K4, 22/12/2026).
-- La 0060 no dejaba repetir una matrícula ni un bastidor nunca. Pero un coche vendido vuelve: el cliente lo entrega a
-- cambio de otro (canal «cambio») y es otra compra, con su IVA, su año para vender y su apunte en el libro del REBU. Y
-- uno dado de baja por error no se podía volver a dar de alta bien. Ahora no se repiten entre los que están en casa.

CREATE TABLE coche_nueva (
    id                  INTEGER PRIMARY KEY,
    referencia          TEXT NOT NULL UNIQUE,
    matricula           TEXT CHECK (matricula IS NULL OR length(matricula) BETWEEN 1 AND 12),
    bastidor            TEXT CHECK (bastidor IS NULL OR length(bastidor) BETWEEN 1 AND 20),
    marca               TEXT NOT NULL CHECK (length(marca) BETWEEN 1 AND 40),
    modelo              TEXT NOT NULL CHECK (length(modelo) BETWEEN 1 AND 60),
    version             TEXT CHECK (version IS NULL OR length(version) <= 60),
    combustible         TEXT CHECK (combustible IS NULL OR combustible IN
                                    ('gasolina', 'diesel', 'hibrido', 'electrico', 'glp', 'otro')),
    cambio              TEXT CHECK (cambio IS NULL OR cambio IN ('manual', 'automatico')),
    matriculado         TEXT CHECK (matriculado IS NULL
                                    OR matriculado GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]'),
    km                  INTEGER CHECK (km IS NULL OR km BETWEEN 0 AND 3000000),
    color               TEXT CHECK (color IS NULL OR length(color) <= 40),
    notas               TEXT CHECK (notas IS NULL OR length(notas) <= 1000),
    defectos            TEXT CHECK (defectos IS NULL OR length(defectos) <= 2000),
    -- 1: la casa lo ha usado (cortesía, empresa); art. 136.Uno.1.º b)
    uso_propio          INTEGER NOT NULL DEFAULT 0 CHECK (uso_propio IN (0, 1)),
    estado              TEXT NOT NULL DEFAULT 'en_camino'
                        CHECK (estado IN ('en_camino', 'preparacion', 'a_la_venta', 'reservado', 'vendido', 'baja')),
    baja_motivo         TEXT CHECK (baja_motivo IS NULL OR length(baja_motivo) BETWEEN 5 AND 300),
    creado_por          INTEGER NOT NULL REFERENCES persona(id),
    creado              TEXT NOT NULL,
    CHECK (matricula IS NOT NULL OR bastidor IS NOT NULL),
    CHECK ((estado = 'baja') = (baja_motivo IS NOT NULL))
);
INSERT INTO coche_nueva (id, referencia, matricula, bastidor, marca, modelo, version, combustible, cambio, matriculado,
    km, color, notas,
    defectos, uso_propio, estado, baja_motivo, creado_por, creado)
    SELECT id, referencia, matricula, bastidor, marca, modelo, version, combustible, cambio, matriculado, km, color, notas,
    defectos, uso_propio, estado, baja_motivo, creado_por, creado FROM coche;
DROP TABLE coche;
ALTER TABLE coche_nueva RENAME TO coche;
CREATE UNIQUE INDEX coche_matricula_en_casa ON coche (matricula) WHERE estado NOT IN ('vendido', 'baja');
CREATE UNIQUE INDEX coche_bastidor_en_casa ON coche (bastidor) WHERE estado NOT IN ('vendido', 'baja');
CREATE INDEX coche_matricula ON coche (matricula);
CREATE INDEX coche_bastidor ON coche (bastidor);
CREATE INDEX coche_estado ON coche (estado);
CREATE TRIGGER coche_sin_borrar BEFORE DELETE ON coche
BEGIN SELECT RAISE(ABORT, 'Un coche no se borra: se da de baja'); END;
