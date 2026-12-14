-- Migración 0035: Taller, presupuesto previo escrito, renuncia y resguardo de depósito (T4, 12/12/2026; TA6 y TA7
-- de TERMINADO.md). Real Decreto 1457/1986, art. 14 (texto consolidado del BOE, última modificación 20/06/2020,
-- leído el 12/12/2026). Se aplica a todos los centros, pero solo el taller usa estas tablas.
--
-- - Trabajos de la orden: además de mano de obra, piezas («elementos a sustituir», art. 14.2.d) con su cantidad y
--   precio por unidad. Como el resto del trabajo, una vez apuntados no cambian: se rechazan y se apunta otro.
-- - Presupuesto (art. 14.1 y 14.2): copia de lo que dice el documento (NIF y domicilio del taller, nombre y
--   domicilio del cliente, marca, modelo, matrícula y kilómetros, líneas con su precio, fecha prevista de entrega
--   desde la aceptación y validez de al menos doce días hábiles), el texto exacto, su huella y la firma del taller.
--   Presentado, nada de eso cambia; solo se decide (aceptado, rechazado o sustituido por otro) y la decisión no se
--   deshace. Aceptado, guarda la fecha y la firma de quien acepta (art. 14.2.h y 14.5).
-- - Renuncia al presupuesto (art. 14.5, «de forma fehaciente»): documento firmado por el cliente. No cambia ni se
--   borra.
-- - Resguardo de depósito (art. 14.7 y 14.7.1): documento firmado por el taller, para presupuesto o para
--   reparación. No cambia ni se borra.
-- Lo que pide el art. 14.5 antes de trabajar y el 14.7 antes de entregar lo comprueba `presupuesto_taller.py`; los
-- pasos de estado de la orden que lo usan llegan con T5.

ALTER TABLE orden_trabajo ADD COLUMN tipo TEXT NOT NULL DEFAULT 'mano_obra'
    CHECK (tipo IN ('mano_obra', 'pieza'));
ALTER TABLE orden_trabajo ADD COLUMN cantidad INTEGER NOT NULL DEFAULT 1 CHECK (cantidad BETWEEN 1 AND 999);
ALTER TABLE orden_trabajo ADD COLUMN precio_unit_cent INTEGER CHECK (precio_unit_cent IS NULL OR precio_unit_cent >= 0);
ALTER TABLE orden_trabajo ADD COLUMN producto_id INTEGER REFERENCES producto(id);
CREATE TRIGGER orden_trabajo_pieza_sin_cambios BEFORE UPDATE OF tipo, cantidad, precio_unit_cent, producto_id
    ON orden_trabajo
WHEN NEW.tipo IS NOT OLD.tipo OR NEW.cantidad IS NOT OLD.cantidad OR NEW.precio_unit_cent IS NOT OLD.precio_unit_cent
     OR NEW.producto_id IS NOT OLD.producto_id
BEGIN SELECT RAISE(ABORT, 'Un trabajo apuntado no cambia: recházalo y apunta otro'); END;

CREATE TABLE orden_presupuesto (
    id                      INTEGER PRIMARY KEY,
    orden_id                INTEGER NOT NULL REFERENCES orden(id),
    numero                  TEXT NOT NULL UNIQUE CHECK (numero GLOB 'PT-[0-9][0-9][0-9][0-9]-[0-9]*'),
    taller_nombre           TEXT NOT NULL,
    taller_nif              TEXT NOT NULL CHECK (length(taller_nif) BETWEEN 1 AND 20),
    taller_domicilio        TEXT NOT NULL CHECK (length(taller_domicilio) BETWEEN 1 AND 300),
    cliente_nombre          TEXT NOT NULL CHECK (length(cliente_nombre) BETWEEN 1 AND 200),
    cliente_domicilio       TEXT NOT NULL CHECK (length(cliente_domicilio) BETWEEN 5 AND 300),
    marca                   TEXT NOT NULL,
    modelo                  TEXT NOT NULL,
    matricula               TEXT NOT NULL,
    km                      INTEGER NOT NULL CHECK (km BETWEEN 0 AND 3000000),
    total_cent              INTEGER NOT NULL CHECK (total_cent >= 0),
    tipo_iva_bp             INTEGER NOT NULL,
    entrega_dias_habiles    INTEGER NOT NULL CHECK (entrega_dias_habiles BETWEEN 0 AND 120),
    validez_dias_habiles    INTEGER NOT NULL CHECK (validez_dias_habiles BETWEEN 12 AND 120),  -- art. 14.1
    presentado_en           TEXT NOT NULL,
    valido_hasta            TEXT NOT NULL CHECK (valido_hasta GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]'),
    documento               TEXT NOT NULL,
    documento_sha256        TEXT NOT NULL CHECK (length(documento_sha256) = 64),
    firma_taller_png        BLOB NOT NULL,
    firma_taller_sha256     TEXT NOT NULL CHECK (length(firma_taller_sha256) = 64),
    persona_id              INTEGER NOT NULL REFERENCES persona(id),
    estado                  TEXT NOT NULL DEFAULT 'presentado'
                            CHECK (estado IN ('presentado', 'aceptado', 'rechazado', 'sustituido')),
    decidido_en             TEXT,
    decidido_por            INTEGER REFERENCES persona(id),
    nota_decision           TEXT CHECK (nota_decision IS NULL OR length(nota_decision) BETWEEN 1 AND 300),
    firmante_nombre         TEXT CHECK (firmante_nombre IS NULL OR length(firmante_nombre) BETWEEN 2 AND 120),
    firmante_autorizado     INTEGER CHECK (firmante_autorizado IS NULL OR firmante_autorizado IN (0, 1)),
    entrega_prevista        TEXT CHECK (entrega_prevista IS NULL
                                        OR entrega_prevista GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]'),
    aceptacion_documento    TEXT,
    aceptacion_sha256       TEXT CHECK (aceptacion_sha256 IS NULL OR length(aceptacion_sha256) = 64),
    firma_cliente_png       BLOB,
    firma_cliente_sha256    TEXT CHECK (firma_cliente_sha256 IS NULL OR length(firma_cliente_sha256) = 64),
    CHECK (valido_hasta >= substr(presentado_en, 1, 10)),
    CHECK ((estado = 'presentado') = (decidido_en IS NULL) AND (decidido_en IS NULL) = (decidido_por IS NULL)),
    -- Aceptado = con la fecha y la firma de quien acepta (art. 14.2.h y 14.5), y solo entonces.
    CHECK ((estado = 'aceptado') = (firma_cliente_png IS NOT NULL)),
    CHECK ((firma_cliente_png IS NULL) = (firma_cliente_sha256 IS NULL)
           AND (firma_cliente_png IS NULL) = (aceptacion_documento IS NULL)
           AND (aceptacion_documento IS NULL) = (aceptacion_sha256 IS NULL)
           AND (aceptacion_documento IS NULL) = (firmante_nombre IS NULL)
           AND (firmante_nombre IS NULL) = (firmante_autorizado IS NULL)
           AND (firmante_nombre IS NULL) = (entrega_prevista IS NULL)),
    CHECK (estado != 'aceptado' OR substr(decidido_en, 1, 10) <= valido_hasta)
);
CREATE INDEX orden_presupuesto_orden ON orden_presupuesto (orden_id, id);
CREATE UNIQUE INDEX orden_presupuesto_uno_abierto ON orden_presupuesto (orden_id)
    WHERE estado IN ('presentado', 'aceptado');
CREATE TRIGGER orden_presupuesto_sin_borrar BEFORE DELETE ON orden_presupuesto
BEGIN SELECT RAISE(ABORT, 'Los presupuestos no se borran'); END;
CREATE TRIGGER orden_presupuesto_presentado BEFORE UPDATE ON orden_presupuesto
WHEN OLD.estado != 'presentado'
     OR NEW.orden_id IS NOT OLD.orden_id OR NEW.numero IS NOT OLD.numero
     OR NEW.taller_nombre IS NOT OLD.taller_nombre OR NEW.taller_nif IS NOT OLD.taller_nif
     OR NEW.taller_domicilio IS NOT OLD.taller_domicilio OR NEW.cliente_nombre IS NOT OLD.cliente_nombre
     OR NEW.cliente_domicilio IS NOT OLD.cliente_domicilio OR NEW.marca IS NOT OLD.marca
     OR NEW.modelo IS NOT OLD.modelo OR NEW.matricula IS NOT OLD.matricula OR NEW.km IS NOT OLD.km
     OR NEW.total_cent IS NOT OLD.total_cent OR NEW.tipo_iva_bp IS NOT OLD.tipo_iva_bp
     OR NEW.entrega_dias_habiles IS NOT OLD.entrega_dias_habiles
     OR NEW.validez_dias_habiles IS NOT OLD.validez_dias_habiles OR NEW.presentado_en IS NOT OLD.presentado_en
     OR NEW.valido_hasta IS NOT OLD.valido_hasta OR NEW.documento IS NOT OLD.documento
     OR NEW.documento_sha256 IS NOT OLD.documento_sha256 OR NEW.firma_taller_png IS NOT OLD.firma_taller_png
     OR NEW.firma_taller_sha256 IS NOT OLD.firma_taller_sha256 OR NEW.persona_id IS NOT OLD.persona_id
BEGIN SELECT RAISE(ABORT, 'Un presupuesto presentado no cambia: solo se acepta, se rechaza o se sustituye'); END;

-- Líneas del presupuesto: copia de los trabajos al presentarlo. No cambian ni se borran. El documento firmado
-- las lleva todas: `verificar` vuelve a componerlo con ellas y compara la huella (una línea añadida después se ve).
CREATE TABLE orden_presupuesto_linea (
    id                  INTEGER PRIMARY KEY,
    presupuesto_id      INTEGER NOT NULL REFERENCES orden_presupuesto(id),
    trabajo_id          INTEGER NOT NULL REFERENCES orden_trabajo(id),
    tipo                TEXT NOT NULL CHECK (tipo IN ('mano_obra', 'pieza')),
    descripcion         TEXT NOT NULL,
    cantidad            INTEGER NOT NULL,
    mano_obra_decimas   INTEGER,
    precio_unit_cent    INTEGER,
    precio_cent         INTEGER NOT NULL CHECK (precio_cent >= 0),
    orden               INTEGER NOT NULL,
    UNIQUE (presupuesto_id, trabajo_id)
);
CREATE TRIGGER orden_presupuesto_linea_sin_cambios BEFORE UPDATE ON orden_presupuesto_linea
BEGIN SELECT RAISE(ABORT, 'Las líneas de un presupuesto presentado no cambian'); END;
CREATE TRIGGER orden_presupuesto_linea_sin_borrar BEFORE DELETE ON orden_presupuesto_linea
BEGIN SELECT RAISE(ABORT, 'Las líneas de un presupuesto presentado no se borran'); END;
CREATE TRIGGER orden_presupuesto_linea_presentado BEFORE INSERT ON orden_presupuesto_linea
WHEN (SELECT estado FROM orden_presupuesto WHERE id = NEW.presupuesto_id) != 'presentado'
BEGIN SELECT RAISE(ABORT, 'Las líneas se apuntan al presentar el presupuesto'); END;

-- Renuncia expresa del cliente al presupuesto previo (art. 14.5). Una por orden.
CREATE TABLE orden_renuncia (
    orden_id            INTEGER PRIMARY KEY REFERENCES orden(id),
    encargo             TEXT NOT NULL CHECK (length(encargo) BETWEEN 5 AND 1000),
    firmante_nombre     TEXT NOT NULL CHECK (length(firmante_nombre) BETWEEN 2 AND 120),
    firmante_autorizado INTEGER NOT NULL CHECK (firmante_autorizado IN (0, 1)),
    documento           TEXT NOT NULL,
    documento_sha256    TEXT NOT NULL CHECK (length(documento_sha256) = 64),
    firma_png           BLOB NOT NULL,
    firma_sha256        TEXT NOT NULL CHECK (length(firma_sha256) = 64),
    firmado_en          TEXT NOT NULL,
    persona_id          INTEGER NOT NULL REFERENCES persona(id)
);
CREATE TRIGGER orden_renuncia_sin_cambios BEFORE UPDATE ON orden_renuncia
BEGIN SELECT RAISE(ABORT, 'La renuncia firmada no cambia'); END;
CREATE TRIGGER orden_renuncia_sin_borrar BEFORE DELETE ON orden_renuncia
BEGIN SELECT RAISE(ABORT, 'La renuncia firmada no se borra'); END;

-- Resguardo de depósito (art. 14.7 y 14.7.1), firmado por el taller. Puede haber varios (el coche queda para el
-- presupuesto y después para la reparación); vale el último.
CREATE TABLE orden_resguardo (
    id                  INTEGER PRIMARY KEY,
    orden_id            INTEGER NOT NULL REFERENCES orden(id),
    numero              TEXT NOT NULL UNIQUE CHECK (numero GLOB 'RD-[0-9][0-9][0-9][0-9]-[0-9]*'),
    finalidad           TEXT NOT NULL CHECK (finalidad IN ('presupuesto', 'reparacion')),
    entrega_prevista    TEXT NOT NULL CHECK (entrega_prevista GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]*'),
    documento           TEXT NOT NULL,
    documento_sha256    TEXT NOT NULL CHECK (length(documento_sha256) = 64),
    firma_taller_png    BLOB NOT NULL,
    firma_taller_sha256 TEXT NOT NULL CHECK (length(firma_taller_sha256) = 64),
    emitido_en          TEXT NOT NULL,
    persona_id          INTEGER NOT NULL REFERENCES persona(id)
);
CREATE INDEX orden_resguardo_orden ON orden_resguardo (orden_id, id);
CREATE TRIGGER orden_resguardo_sin_cambios BEFORE UPDATE ON orden_resguardo
BEGIN SELECT RAISE(ABORT, 'Un resguardo emitido no cambia'); END;
CREATE TRIGGER orden_resguardo_sin_borrar BEFORE DELETE ON orden_resguardo
BEGIN SELECT RAISE(ABORT, 'Un resguardo emitido no se borra'); END;
