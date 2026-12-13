-- Migración 0038: Taller, tablero del mecánico (T7, 13/12/2026; TA15 de TERMINADO.md).
-- Se aplica a todos los centros, pero solo el taller usa esta tabla y estas columnas: en los demás se quedan vacías.
--
-- - Tiempos (`trabajo_tiempo`): cada vez que un mecánico (o el jefe de taller) empieza un trabajo de mano de obra se
--   abre un tramo con la hora; al parar se cierra con la hora, quién lo para y por qué. Una persona tiene como mucho
--   un tramo abierto (empezar otro trabajo para el que tenía en marcha). Un tramo cerrado no cambia ni se borra: lo
--   único que se hace con un tramo es cerrarlo una vez. Si alguien se olvidó de parar, el jefe de taller lo cierra
--   con la hora buena y una nota (lo comprueba `mecanico_taller.py`).
-- - Trabajo terminado (`orden_trabajo.terminado_en` y `terminado_por`): se apunta una vez y no se deshace; solo en un
--   trabajo de mano de obra que no esté rechazado. Que no quede ningún tramo abierto lo hace `mecanico_taller.py`.
-- - Las horas previstas son las de cada trabajo (`mano_obra_decimas`, migración 0032): no se guarda nada más; las
--   reales y la diferencia se calculan de los tramos.

CREATE TABLE trabajo_tiempo (
    id              INTEGER PRIMARY KEY,
    trabajo_id      INTEGER NOT NULL REFERENCES orden_trabajo(id),
    persona_id      INTEGER NOT NULL REFERENCES persona(id),
    inicio          TEXT NOT NULL,
    fin             TEXT,
    parado_por      INTEGER REFERENCES persona(id),
    motivo          TEXT CHECK (motivo IS NULL OR motivo IN ('pausa', 'otro_trabajo', 'terminado', 'estado',
                                                                'corregido')),
    nota            TEXT CHECK (nota IS NULL OR length(nota) BETWEEN 1 AND 300),
    CHECK (fin IS NULL OR fin >= inicio),
    CHECK ((fin IS NULL) = (parado_por IS NULL) AND (fin IS NULL) = (motivo IS NULL)),
    CHECK (motivo IS NOT 'corregido' OR nota IS NOT NULL)
);
CREATE UNIQUE INDEX trabajo_tiempo_uno_en_marcha ON trabajo_tiempo (persona_id) WHERE fin IS NULL;
CREATE INDEX trabajo_tiempo_trabajo ON trabajo_tiempo (trabajo_id, id);
CREATE INDEX trabajo_tiempo_inicio ON trabajo_tiempo (inicio);
CREATE TRIGGER trabajo_tiempo_solo_cerrar BEFORE UPDATE ON trabajo_tiempo
WHEN OLD.fin IS NOT NULL OR NEW.id IS NOT OLD.id OR NEW.trabajo_id IS NOT OLD.trabajo_id
     OR NEW.persona_id IS NOT OLD.persona_id OR NEW.inicio IS NOT OLD.inicio OR NEW.fin IS NULL
BEGIN SELECT RAISE(ABORT, 'Un tiempo apuntado no cambia: solo se cierra una vez'); END;
CREATE TRIGGER trabajo_tiempo_sin_borrar BEFORE DELETE ON trabajo_tiempo
BEGIN SELECT RAISE(ABORT, 'Los tiempos de los trabajos no se borran'); END;
CREATE TRIGGER trabajo_tiempo_mano_obra BEFORE INSERT ON trabajo_tiempo
WHEN (SELECT tipo FROM orden_trabajo WHERE id = NEW.trabajo_id) IS NOT 'mano_obra'
     OR (SELECT estado FROM orden_trabajo WHERE id = NEW.trabajo_id) = 'rechazado'
     OR (SELECT terminado_en FROM orden_trabajo WHERE id = NEW.trabajo_id) IS NOT NULL
BEGIN SELECT RAISE(ABORT, 'Solo se cuenta el tiempo de mano de obra sin terminar ni rechazar'); END;

ALTER TABLE orden_trabajo ADD COLUMN terminado_en TEXT;
ALTER TABLE orden_trabajo ADD COLUMN terminado_por INTEGER REFERENCES persona(id);
CREATE TRIGGER orden_trabajo_terminado BEFORE UPDATE OF terminado_en, terminado_por ON orden_trabajo
WHEN (OLD.terminado_en IS NOT NULL AND (NEW.terminado_en IS NOT OLD.terminado_en
                                         OR NEW.terminado_por IS NOT OLD.terminado_por))
     OR (NEW.terminado_en IS NULL) != (NEW.terminado_por IS NULL)
     OR (NEW.terminado_en IS NOT NULL AND (NEW.tipo != 'mano_obra' OR NEW.estado = 'rechazado'))
BEGIN SELECT RAISE(ABORT, 'Un trabajo terminado no se deshace; solo termina la mano de obra sin rechazar'); END;
