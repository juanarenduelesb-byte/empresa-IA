-- Migración 0041: Taller, la garantía y la estancia con lo que dice el RD 1457/1986 (T10, 13/12/2026; TA13 y TA16 de
-- TERMINADO.md). Arts. 15 y 16 leídos del BOE el 13/12/2026 (texto consolidado, última modificación 20/06/2020);
-- copia literal en `servicios/oficios/taller/normativa.md`. Se aplica a todos los centros; solo el taller la usa.
--
-- - Art. 16.2: «La garantía que otorgue el taller al respecto caducará a los tres meses o 2.000 kilómetros
--   recorridos. La garantía relativa a la reparación de vehículos industriales caducará a los quince días o 2.000
--   kilómetros recorridos.» y el 16.1: «quedarán garantizadas, al menos». El taller puede dar más, nunca menos: la
--   base no deja apuntar menos de 3 meses ni de 2.000 km, y una garantía dada no puede quedar por debajo de la ley.
--   Lo que estuviera apuntado por debajo (T9 no tenía mínimo) se borra y pasa a valer la ley, que es más.
-- - Art. 16.2: «salvo que las piezas incluidas en la reparación tengan un plazo de garantía superior, en cuyo caso y
--   para éstas regirá el de mayor duración». `pieza_garantia` apunta el plazo de la pieza (el de su fabricante o
--   proveedor) antes de entregar; no cambia ni se borra.
-- - El RD no dice qué es un «vehículo industrial»: lo marca el taller en la ficha del coche (`vehiculo.industrial`).
-- - Art. 15.2: estancia solo tras «el plazo de tres días hábiles» y «cuando el vehículo se encuentre en locales bajo
--   custodia del taller». El taller puede esperar más días, no menos; cada aviso dice si el coche está bajo su
--   custodia (`orden_aviso.bajo_custodia`, sí por defecto).

ALTER TABLE vehiculo ADD COLUMN industrial INTEGER NOT NULL DEFAULT 0 CHECK (industrial IN (0, 1));

ALTER TABLE orden_garantia ADD COLUMN dias INTEGER CHECK (dias IS NULL OR dias BETWEEN 1 AND 3660);
ALTER TABLE orden_garantia ADD COLUMN base TEXT CHECK (base IS NULL OR base IN ('ley', 'taller'));
ALTER TABLE orden_garantia ADD COLUMN industrial INTEGER CHECK (industrial IS NULL OR industrial IN (0, 1));
-- Desde T10 toda garantía nueva dice de dónde sale y no baja de la ley. La comprobación de días es gruesa (tres meses
-- son 89 días como poco); el día exacto lo calcula el programa.
CREATE TRIGGER orden_garantia_minimo_ley BEFORE INSERT ON orden_garantia
WHEN NEW.base IS NULL OR NEW.industrial IS NULL
     OR (NEW.hasta_dia IS NOT NULL
         AND NEW.hasta_dia < date(NEW.desde, CASE WHEN NEW.industrial = 1 THEN '+15 days' ELSE '+89 days' END))
     OR (NEW.hasta_km IS NOT NULL AND (NEW.km_desde IS NULL OR NEW.hasta_km < NEW.km_desde + 2000))
BEGIN SELECT RAISE(ABORT, 'La garantía no baja de la ley: tres meses o 2.000 km, quince días en industriales (RD 1457/1986, art. 16.2)'); END;

UPDATE centro SET garantia_meses = NULL WHERE garantia_meses < 3;
UPDATE centro SET garantia_km = NULL WHERE garantia_km < 2000;
UPDATE centro SET estancia_dias_habiles = NULL WHERE estancia_dias_habiles < 3;
CREATE TRIGGER centro_garantia_estancia_minimo BEFORE UPDATE OF garantia_meses, garantia_km, estancia_dias_habiles
    ON centro
WHEN (NEW.garantia_meses IS NOT NULL AND NEW.garantia_meses < 3)
     OR (NEW.garantia_km IS NOT NULL AND NEW.garantia_km < 2000)
     OR (NEW.estancia_dias_habiles IS NOT NULL AND NEW.estancia_dias_habiles < 3)
BEGIN SELECT RAISE(ABORT, 'Menos que la ley no: garantía de 3 meses o 2.000 km (art. 16.2) y 3 días hábiles antes de la estancia (art. 15.2)'); END;

CREATE TABLE pieza_garantia (
    trabajo_id          INTEGER PRIMARY KEY REFERENCES orden_trabajo(id),
    meses               INTEGER CHECK (meses IS NULL OR meses BETWEEN 1 AND 240),
    km                  INTEGER CHECK (km IS NULL OR km BETWEEN 1 AND 2000000),
    nota                TEXT CHECK (nota IS NULL OR length(nota) BETWEEN 1 AND 300),
    persona_id          INTEGER NOT NULL REFERENCES persona(id),
    creado              TEXT NOT NULL,
    CHECK (meses IS NOT NULL OR km IS NOT NULL)
);
CREATE TRIGGER pieza_garantia_de_pieza BEFORE INSERT ON pieza_garantia
WHEN NOT EXISTS (SELECT 1 FROM orden_trabajo WHERE id = NEW.trabajo_id AND tipo = 'pieza' AND estado = 'aceptado')
     OR EXISTS (SELECT 1 FROM orden_entrega e JOIN orden_trabajo t ON t.orden_id = e.orden_id
                WHERE t.id = NEW.trabajo_id)
BEGIN SELECT RAISE(ABORT, 'El plazo de garantía de una pieza se apunta en una pieza aceptada y antes de entregar el coche'); END;
CREATE TRIGGER pieza_garantia_sin_cambios BEFORE UPDATE ON pieza_garantia
BEGIN SELECT RAISE(ABORT, 'El plazo de garantía de una pieza no cambia'); END;
CREATE TRIGGER pieza_garantia_sin_borrar BEFORE DELETE ON pieza_garantia
BEGIN SELECT RAISE(ABORT, 'El plazo de garantía de una pieza no se borra'); END;

ALTER TABLE orden_aviso ADD COLUMN bajo_custodia INTEGER NOT NULL DEFAULT 1 CHECK (bajo_custodia IN (0, 1));
