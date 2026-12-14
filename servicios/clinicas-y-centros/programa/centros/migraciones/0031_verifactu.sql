-- Migración 0031: VERI*FACTU listo para enchufar (G3, 09/12/2026).
-- Lo que dicen el Real Decreto 1007/2023 (RRSIF) y la Orden HAC/1177/2024, leídos en el BOE el 09/12/2026: el
-- registro de facturación de alta y de anulación con sus campos (RRSIF arts. 10 y 11; anexo de la Orden, bloques 3
-- y 4), el encadenamiento (Orden art. 7), la conservación (Orden art. 8), el registro de eventos (Orden art. 9) y la
-- cola de envío a la AEAT, que está apagada (Orden art. 16). Lo que solo está en los documentos técnicos de la AEAT
-- (cómo se calcula la huella, la URL del QR, el XSD y el servicio web) no está: ver `centros/verifactu.py`.
--
-- `registro_facturacion` (0005) se rehace con los campos del Reglamento. Siempre ha estado vacía: la base solo admite
-- `verifactu_activo = 0` y `verifactu.registrar` no escribía nada con él apagado, así que no se pierde ningún dato.
DROP TRIGGER registro_facturacion_sin_cambios;
DROP TRIGGER registro_facturacion_sin_borrar;
DROP TABLE registro_facturacion;

-- Datos del sistema informático (anexo de la Orden, bloque 6 «SistemaInformatico»). El productor (nombre y NIF) y
-- el código del sistema (2 caracteres, con restricciones en un documento de la AEAT) se quedan vacíos: la sociedad
-- productora no está constituida (M-003). Sin ellos no se genera ningún registro.
-- La remisión a la AEAT está apagada y la base no deja encenderla (como `verifactu_activo` en 0005).
CREATE TABLE verifactu_sistema (
    id                      INTEGER PRIMARY KEY CHECK (id = 1),
    productor_nombre        TEXT CHECK (productor_nombre IS NULL OR length(productor_nombre) <= 120),
    productor_nif           TEXT CHECK (productor_nif IS NULL OR length(productor_nif) = 9),
    nombre_sistema          TEXT NOT NULL DEFAULT 'Varios centros' CHECK (length(nombre_sistema) <= 30),
    id_sistema              TEXT CHECK (id_sistema IS NULL OR length(id_sistema) = 2),
    numero_instalacion      TEXT NOT NULL CHECK (length(numero_instalacion) BETWEEN 1 AND 100),
    envio_activo            INTEGER NOT NULL DEFAULT 0 CHECK (envio_activo = 0),
    espera_segundos         INTEGER NOT NULL DEFAULT 60 CHECK (espera_segundos > 0)
);
-- Un número por instalación (bloque 6, «NumeroInstalacion»): distingue esta instalación de cualquier otra del centro.
INSERT INTO verifactu_sistema (id, numero_instalacion) VALUES (1, lower(hex(randomblob(16))));

-- Registros de facturación de alta y de anulación. `id` es el orden de la cadena (Orden art. 7.c: una sola cadena por
-- obligado y sistema, con altas y anulaciones, art. 7.d). Los campos del bloque van enteros en `contenido` (JSON con
-- los nombres del anexo); aparte, los que sirven para encadenar y buscar.
CREATE TABLE registro_facturacion (
    id                      INTEGER PRIMARY KEY,
    tipo                    TEXT NOT NULL CHECK (tipo IN ('alta', 'anulacion')),
    factura_id              INTEGER NOT NULL REFERENCES factura(id),
    id_emisor               TEXT NOT NULL,
    num_serie_factura       TEXT NOT NULL,
    fecha_expedicion        TEXT NOT NULL,                  -- dd-mm-yyyy, como en el anexo
    tipo_factura            TEXT,                           -- lista L2; solo en altas
    cuota_total_cent        INTEGER,                        -- solo en altas
    importe_total_cent      INTEGER,                        -- solo en altas
    primer_registro         INTEGER NOT NULL CHECK (primer_registro IN (0, 1)),
    anterior_id_emisor      TEXT,
    anterior_num_serie      TEXT,
    anterior_fecha          TEXT,
    anterior_huella         TEXT CHECK (anterior_huella IS NULL OR length(anterior_huella) <= 64),
    generado_en             TEXT NOT NULL,                  -- ISO 8601 con huso horario
    tipo_huella             TEXT NOT NULL CHECK (tipo_huella = '01'),   -- lista L12: SHA-256
    huella                  TEXT NOT NULL,
    firma                   TEXT,                           -- XAdES (Orden art. 14): hueco, documento de la AEAT
    contenido               TEXT NOT NULL,
    CHECK (primer_registro = 1 OR (anterior_id_emisor IS NOT NULL AND anterior_num_serie IS NOT NULL
                                   AND anterior_fecha IS NOT NULL AND anterior_huella IS NOT NULL)),
    CHECK (tipo = 'anulacion' OR (tipo_factura IS NOT NULL AND cuota_total_cent IS NOT NULL
                                  AND importe_total_cent IS NOT NULL))
);
CREATE UNIQUE INDEX registro_facturacion_un_primero ON registro_facturacion (primer_registro) WHERE primer_registro = 1;
CREATE INDEX registro_facturacion_factura ON registro_facturacion (factura_id);
CREATE TRIGGER registro_facturacion_sin_cambios BEFORE UPDATE ON registro_facturacion
BEGIN SELECT RAISE(ABORT, 'El registro de facturación no se modifica: se corrige con otro registro posterior'); END;
CREATE TRIGGER registro_facturacion_sin_borrar BEFORE DELETE ON registro_facturacion
BEGIN SELECT RAISE(ABORT, 'El registro de facturación no se borra'); END;

-- Registros de evento (Orden art. 9): su propia cadena, con los tipos de la lista L2E.
CREATE TABLE registro_evento (
    id                      INTEGER PRIMARY KEY,
    tipo_evento             TEXT NOT NULL CHECK (tipo_evento IN ('01', '02', '03', '04', '05', '06', '07', '08',
                                                                 '09', '10', '90')),
    primer_evento           INTEGER NOT NULL CHECK (primer_evento IN (0, 1)),
    anterior_tipo           TEXT,
    anterior_generado_en    TEXT,
    anterior_huella         TEXT CHECK (anterior_huella IS NULL OR length(anterior_huella) <= 64),
    generado_en             TEXT NOT NULL,
    tipo_huella             TEXT NOT NULL CHECK (tipo_huella = '01'),
    huella                  TEXT NOT NULL,
    firma                   TEXT,
    contenido               TEXT NOT NULL,
    CHECK (primer_evento = 1 OR (anterior_tipo IS NOT NULL AND anterior_generado_en IS NOT NULL
                                 AND anterior_huella IS NOT NULL))
);
CREATE UNIQUE INDEX registro_evento_un_primero ON registro_evento (primer_evento) WHERE primer_evento = 1;
CREATE TRIGGER registro_evento_sin_cambios BEFORE UPDATE ON registro_evento
BEGIN SELECT RAISE(ABORT, 'El registro de evento no se modifica'); END;
CREATE TRIGGER registro_evento_sin_borrar BEFORE DELETE ON registro_evento
BEGIN SELECT RAISE(ABORT, 'El registro de evento no se borra'); END;

-- Cola de remisión a la AEAT (Orden art. 16). Cada registro entra pendiente; con el envío apagado no sale nada.
CREATE TABLE cola_envio_aeat (
    registro_id             INTEGER PRIMARY KEY REFERENCES registro_facturacion(id),
    estado                  TEXT NOT NULL DEFAULT 'pendiente' CHECK (estado IN ('pendiente', 'aceptado',
                                                                                'rechazado')),
    intentos                INTEGER NOT NULL DEFAULT 0,
    ultimo_intento          TEXT,
    error                   TEXT
);
CREATE TRIGGER cola_envio_aeat_sin_borrar BEFORE DELETE ON cola_envio_aeat
BEGIN SELECT RAISE(ABORT, 'Un registro no sale de la cola sin remitirse'); END;
