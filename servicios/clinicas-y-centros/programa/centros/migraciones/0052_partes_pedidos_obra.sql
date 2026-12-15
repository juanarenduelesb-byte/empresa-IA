-- Migración 0052: Reformas, partes de trabajo diarios y pedidos a proveedores desde la obra (R4, 15/12/2026; RE3 de
-- servicios/oficios/TERMINADO.md). Perfil `reformas` del programa de centros (D-051). Se aplica a todos los centros,
-- pero solo Reformas usa estas tablas.
--
-- 1. Parte de trabajo (`obra_parte`): uno por obra y día (sin contar los anulados), con lo que se ha hecho, las
--    incidencias, las horas de cada operario (`obra_parte_horas`, en décimas de hora y, si se sabe, en qué partida del
--    presupuesto aceptado) y sus fotos (`obra_parte_foto`, guardadas por su huella como las de la ficha). Abierto se
--    cambia; al cerrarlo se compone el texto exacto con su huella y lo firma el cliente en la tablet, o se cierra sin
--    firma con el motivo. Cerrado ya no cambia (ni sus horas ni sus fotos): se anula con el motivo y se hace otro.
--    Ninguna de las páginas leídas en R4 dice si un parte firmado se puede tocar después: es decisión nuestra, para
--    que lo firmado por el cliente sea lo que queda.
-- 2. Pedido a proveedor (`obra_pedido` y `obra_pedido_linea`): de una obra, a un proveedor de la tabla `proveedor`
--    (migración 0039, la del taller), con sus líneas (qué, cuánto, en qué unidad y, si se sabe, para qué partida),
--    dónde se entrega (en la obra o en el almacén) y el texto del pedido con su huella para mandarlo (el programa no
--    lo manda). Estados: pedido → recibido (con el albarán y lo que llegó de cada línea) o pedido → anulado (con el
--    motivo). Después, la oficina apunta la factura del proveedor y el coste sin IVA de cada línea (lo usará el coste
--    real de la obra, RE4). Lo pedido, lo recibido y lo facturado no cambian ni se borran.
-- Las cantidades van en milésimas y los importes en céntimos, sin IVA, como en el presupuesto.

CREATE TABLE obra_parte (
    id                  INTEGER PRIMARY KEY,
    obra_id             INTEGER NOT NULL REFERENCES obra(id),
    fecha               TEXT NOT NULL CHECK (fecha GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]'),
    trabajo             TEXT NOT NULL CHECK (length(trabajo) BETWEEN 3 AND 2000),
    incidencias         TEXT CHECK (incidencias IS NULL OR length(incidencias) BETWEEN 1 AND 1000),
    estado              TEXT NOT NULL DEFAULT 'abierto' CHECK (estado IN ('abierto', 'cerrado', 'anulado')),
    creado_por          INTEGER NOT NULL REFERENCES persona(id),
    creado              TEXT NOT NULL,
    cerrado_por         INTEGER REFERENCES persona(id),
    cerrado_en          TEXT,
    firmante_nombre     TEXT CHECK (firmante_nombre IS NULL OR length(firmante_nombre) BETWEEN 2 AND 120),
    firmante_autorizado INTEGER NOT NULL DEFAULT 0 CHECK (firmante_autorizado IN (0, 1)),
    firma_cliente_png   BLOB,
    firma_cliente_sha256 TEXT CHECK (firma_cliente_sha256 IS NULL OR length(firma_cliente_sha256) = 64),
    sin_firma_motivo    TEXT CHECK (sin_firma_motivo IS NULL OR length(sin_firma_motivo) BETWEEN 3 AND 300),
    documento           TEXT,
    documento_sha256    TEXT CHECK (documento_sha256 IS NULL OR length(documento_sha256) = 64),
    anulado_por         INTEGER REFERENCES persona(id),
    anulado_en          TEXT,
    nota_anulacion      TEXT CHECK (nota_anulacion IS NULL OR length(nota_anulacion) BETWEEN 3 AND 300),
    -- Cerrado: quién, cuándo, el texto con su huella y, o la firma entera (imagen, huella y nombre), o el motivo.
    CHECK (estado = 'abierto' OR (cerrado_por IS NOT NULL AND cerrado_en IS NOT NULL AND documento IS NOT NULL
                                  AND documento_sha256 IS NOT NULL) OR estado = 'anulado'),
    CHECK ((firma_cliente_png IS NULL) = (firma_cliente_sha256 IS NULL)
           AND (firma_cliente_png IS NULL) = (firmante_nombre IS NULL)),
    CHECK (firma_cliente_png IS NULL OR sin_firma_motivo IS NULL),
    CHECK (estado != 'cerrado' OR firma_cliente_png IS NOT NULL OR sin_firma_motivo IS NOT NULL),
    CHECK (estado != 'anulado' OR (anulado_por IS NOT NULL AND anulado_en IS NOT NULL AND nota_anulacion IS NOT NULL))
);
CREATE UNIQUE INDEX obra_parte_uno_al_dia ON obra_parte (obra_id, fecha) WHERE estado != 'anulado';
CREATE INDEX obra_parte_fecha ON obra_parte (fecha, estado);
CREATE TRIGGER obra_parte_sin_borrar BEFORE DELETE ON obra_parte
BEGIN SELECT RAISE(ABORT, 'Los partes de trabajo no se borran: se anulan'); END;
CREATE TRIGGER obra_parte_anulado_fijo BEFORE UPDATE ON obra_parte WHEN OLD.estado = 'anulado'
BEGIN SELECT RAISE(ABORT, 'Un parte anulado no cambia'); END;
-- Un parte cerrado solo puede pasar a anulado, sin tocar nada de lo que se cerró.
CREATE TRIGGER obra_parte_cerrado_fijo BEFORE UPDATE ON obra_parte
WHEN OLD.estado = 'cerrado' AND (NEW.estado != 'anulado' OR NEW.obra_id IS NOT OLD.obra_id
     OR NEW.fecha IS NOT OLD.fecha OR NEW.trabajo IS NOT OLD.trabajo OR NEW.incidencias IS NOT OLD.incidencias
     OR NEW.creado_por IS NOT OLD.creado_por OR NEW.creado IS NOT OLD.creado OR NEW.cerrado_por IS NOT OLD.cerrado_por
     OR NEW.cerrado_en IS NOT OLD.cerrado_en OR NEW.firmante_nombre IS NOT OLD.firmante_nombre
     OR NEW.firmante_autorizado IS NOT OLD.firmante_autorizado OR NEW.firma_cliente_png IS NOT OLD.firma_cliente_png
     OR NEW.firma_cliente_sha256 IS NOT OLD.firma_cliente_sha256 OR NEW.sin_firma_motivo IS NOT OLD.sin_firma_motivo
     OR NEW.documento IS NOT OLD.documento OR NEW.documento_sha256 IS NOT OLD.documento_sha256)
BEGIN SELECT RAISE(ABORT, 'Un parte cerrado no cambia: se anula y se hace otro'); END;

CREATE TABLE obra_parte_horas (
    id              INTEGER PRIMARY KEY,
    parte_id        INTEGER NOT NULL REFERENCES obra_parte(id),
    persona_id      INTEGER REFERENCES persona(id),
    operario        TEXT NOT NULL CHECK (length(operario) BETWEEN 2 AND 120),
    horas_dec       INTEGER NOT NULL CHECK (horas_dec BETWEEN 1 AND 240),
    linea_id        INTEGER REFERENCES obra_presupuesto_linea(id),
    nota            TEXT CHECK (nota IS NULL OR length(nota) BETWEEN 1 AND 300)
);
CREATE INDEX obra_parte_horas_parte ON obra_parte_horas (parte_id);
CREATE TRIGGER obra_parte_horas_alta BEFORE INSERT ON obra_parte_horas
WHEN (SELECT estado FROM obra_parte WHERE id = NEW.parte_id) IS NOT 'abierto'
BEGIN SELECT RAISE(ABORT, 'Las horas se apuntan en un parte abierto'); END;
CREATE TRIGGER obra_parte_horas_cambio BEFORE UPDATE ON obra_parte_horas
WHEN (SELECT estado FROM obra_parte WHERE id = OLD.parte_id) IS NOT 'abierto' OR NEW.parte_id IS NOT OLD.parte_id
BEGIN SELECT RAISE(ABORT, 'Las horas de un parte cerrado no cambian'); END;
CREATE TRIGGER obra_parte_horas_baja BEFORE DELETE ON obra_parte_horas
WHEN (SELECT estado FROM obra_parte WHERE id = OLD.parte_id) IS NOT 'abierto'
BEGIN SELECT RAISE(ABORT, 'Las horas de un parte cerrado no se borran'); END;

CREATE TABLE obra_parte_foto (
    id              INTEGER PRIMARY KEY,
    parte_id        INTEGER NOT NULL REFERENCES obra_parte(id),
    sha256          TEXT NOT NULL CHECK (length(sha256) = 64),
    mime            TEXT NOT NULL CHECK (mime IN ('image/jpeg', 'image/png', 'image/webp')),
    tamano          INTEGER NOT NULL CHECK (tamano > 0),
    nota            TEXT CHECK (nota IS NULL OR length(nota) BETWEEN 1 AND 300),
    persona_id      INTEGER NOT NULL REFERENCES persona(id),
    momento         TEXT NOT NULL
);
CREATE INDEX obra_parte_foto_parte ON obra_parte_foto (parte_id, id);
CREATE TRIGGER obra_parte_foto_alta BEFORE INSERT ON obra_parte_foto
WHEN (SELECT estado FROM obra_parte WHERE id = NEW.parte_id) IS NOT 'abierto'
BEGIN SELECT RAISE(ABORT, 'Las fotos se añaden a un parte abierto'); END;
CREATE TRIGGER obra_parte_foto_sin_cambios BEFORE UPDATE ON obra_parte_foto
BEGIN SELECT RAISE(ABORT, 'Una foto del parte no cambia'); END;
CREATE TRIGGER obra_parte_foto_baja BEFORE DELETE ON obra_parte_foto
WHEN (SELECT estado FROM obra_parte WHERE id = OLD.parte_id) IS NOT 'abierto'
BEGIN SELECT RAISE(ABORT, 'Las fotos de un parte cerrado no se quitan'); END;

CREATE TABLE obra_pedido (
    id                  INTEGER PRIMARY KEY,
    obra_id             INTEGER NOT NULL REFERENCES obra(id),
    numero              TEXT NOT NULL UNIQUE CHECK (numero GLOB 'PE-[0-9][0-9][0-9][0-9]-[0-9][0-9][0-9][0-9]*'),
    proveedor_id        INTEGER NOT NULL REFERENCES proveedor(id),
    entrega             TEXT NOT NULL CHECK (entrega IN ('obra', 'almacen')),
    entrega_prevista    TEXT CHECK (entrega_prevista IS NULL
                                    OR entrega_prevista GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]'),
    nota                TEXT CHECK (nota IS NULL OR length(nota) BETWEEN 1 AND 500),
    estado              TEXT NOT NULL DEFAULT 'pedido' CHECK (estado IN ('pedido', 'recibido', 'anulado')),
    pedido_por          INTEGER NOT NULL REFERENCES persona(id),
    pedido_en           TEXT NOT NULL,
    documento           TEXT,
    documento_sha256    TEXT CHECK (documento_sha256 IS NULL OR length(documento_sha256) = 64),
    recibido_por        INTEGER REFERENCES persona(id),
    recibido_en         TEXT,
    albaran             TEXT CHECK (albaran IS NULL OR length(albaran) BETWEEN 1 AND 60),
    nota_recepcion      TEXT CHECK (nota_recepcion IS NULL OR length(nota_recepcion) BETWEEN 1 AND 300),
    factura_numero      TEXT CHECK (factura_numero IS NULL OR length(factura_numero) BETWEEN 1 AND 60),
    factura_fecha       TEXT CHECK (factura_fecha IS NULL
                                    OR factura_fecha GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]'),
    factura_por         INTEGER REFERENCES persona(id),
    factura_en          TEXT,
    anulado_por         INTEGER REFERENCES persona(id),
    anulado_en          TEXT,
    nota_anulacion      TEXT CHECK (nota_anulacion IS NULL OR length(nota_anulacion) BETWEEN 3 AND 300),
    CHECK ((documento IS NULL) = (documento_sha256 IS NULL)),
    CHECK (estado = 'pedido' OR documento IS NOT NULL),
    CHECK (estado != 'recibido' OR (recibido_por IS NOT NULL AND recibido_en IS NOT NULL AND albaran IS NOT NULL)),
    CHECK (estado != 'anulado' OR (anulado_por IS NOT NULL AND anulado_en IS NOT NULL AND nota_anulacion IS NOT NULL)),
    -- La factura del proveedor, entera y solo de lo recibido.
    CHECK ((factura_numero IS NULL) = (factura_fecha IS NULL) AND (factura_numero IS NULL) = (factura_por IS NULL)
           AND (factura_numero IS NULL) = (factura_en IS NULL)),
    CHECK (factura_numero IS NULL OR estado = 'recibido')
);
CREATE INDEX obra_pedido_obra ON obra_pedido (obra_id, id);
CREATE INDEX obra_pedido_estado ON obra_pedido (estado, pedido_en);
CREATE TRIGGER obra_pedido_sin_borrar BEFORE DELETE ON obra_pedido
BEGIN SELECT RAISE(ABORT, 'Los pedidos no se borran: se anulan'); END;
-- Lo pedido no cambia; el texto se pone una vez, al hacer el pedido.
CREATE TRIGGER obra_pedido_lo_pedido BEFORE UPDATE ON obra_pedido
WHEN NEW.obra_id IS NOT OLD.obra_id OR NEW.numero IS NOT OLD.numero OR NEW.proveedor_id IS NOT OLD.proveedor_id
  OR NEW.entrega IS NOT OLD.entrega OR NEW.entrega_prevista IS NOT OLD.entrega_prevista OR NEW.nota IS NOT OLD.nota
  OR NEW.pedido_por IS NOT OLD.pedido_por OR NEW.pedido_en IS NOT OLD.pedido_en
  OR (OLD.documento IS NOT NULL AND (NEW.documento IS NOT OLD.documento
                                     OR NEW.documento_sha256 IS NOT OLD.documento_sha256))
BEGIN SELECT RAISE(ABORT, 'Lo pedido no cambia: se anula el pedido y se hace otro'); END;
CREATE TRIGGER obra_pedido_estados BEFORE UPDATE OF estado ON obra_pedido
WHEN NEW.estado IS NOT OLD.estado AND OLD.estado != 'pedido'
BEGIN SELECT RAISE(ABORT, 'Un pedido recibido o anulado ya no cambia de estado'); END;
-- Lo recibido y la factura apuntada no cambian.
CREATE TRIGGER obra_pedido_lo_recibido BEFORE UPDATE ON obra_pedido
WHEN (OLD.recibido_en IS NOT NULL AND (NEW.recibido_por IS NOT OLD.recibido_por OR NEW.recibido_en IS NOT OLD.recibido_en
       OR NEW.albaran IS NOT OLD.albaran OR NEW.nota_recepcion IS NOT OLD.nota_recepcion))
  OR (OLD.factura_numero IS NOT NULL AND (NEW.factura_numero IS NOT OLD.factura_numero
       OR NEW.factura_fecha IS NOT OLD.factura_fecha OR NEW.factura_por IS NOT OLD.factura_por
       OR NEW.factura_en IS NOT OLD.factura_en))
BEGIN SELECT RAISE(ABORT, 'Lo recibido y la factura del proveedor no cambian'); END;

CREATE TABLE obra_pedido_linea (
    id                  INTEGER PRIMARY KEY,
    pedido_id           INTEGER NOT NULL REFERENCES obra_pedido(id),
    numero              INTEGER NOT NULL CHECK (numero >= 1),
    descripcion         TEXT NOT NULL CHECK (length(descripcion) BETWEEN 2 AND 200),
    referencia          TEXT CHECK (referencia IS NULL OR length(referencia) BETWEEN 1 AND 60),
    unidad              TEXT NOT NULL CHECK (length(unidad) BETWEEN 1 AND 12),
    cantidad_mil        INTEGER NOT NULL CHECK (cantidad_mil BETWEEN 1 AND 999999999),
    linea_id            INTEGER REFERENCES obra_presupuesto_linea(id),
    recibido_mil        INTEGER CHECK (recibido_mil IS NULL OR recibido_mil BETWEEN 0 AND 999999999),
    coste_unit_cent     INTEGER CHECK (coste_unit_cent IS NULL OR coste_unit_cent BETWEEN 0 AND 100000000),
    UNIQUE (pedido_id, numero)
);
-- Las líneas se ponen al hacer el pedido (antes de componer su texto) y después solo se apunta, una vez, lo recibido
-- y, una vez, el coste de la factura.
CREATE TRIGGER obra_pedido_linea_alta BEFORE INSERT ON obra_pedido_linea
WHEN (SELECT documento FROM obra_pedido WHERE id = NEW.pedido_id) IS NOT NULL
BEGIN SELECT RAISE(ABORT, 'Un pedido hecho no gana líneas: se hace otro'); END;
CREATE TRIGGER obra_pedido_linea_fija BEFORE UPDATE ON obra_pedido_linea
WHEN NEW.pedido_id IS NOT OLD.pedido_id OR NEW.numero IS NOT OLD.numero OR NEW.descripcion IS NOT OLD.descripcion
  OR NEW.referencia IS NOT OLD.referencia OR NEW.unidad IS NOT OLD.unidad OR NEW.cantidad_mil IS NOT OLD.cantidad_mil
  OR NEW.linea_id IS NOT OLD.linea_id
  OR (OLD.recibido_mil IS NOT NULL AND NEW.recibido_mil IS NOT OLD.recibido_mil)
  OR (OLD.coste_unit_cent IS NOT NULL AND NEW.coste_unit_cent IS NOT OLD.coste_unit_cent)
BEGIN SELECT RAISE(ABORT, 'Una línea del pedido no cambia'); END;
CREATE TRIGGER obra_pedido_linea_sin_borrar BEFORE DELETE ON obra_pedido_linea
BEGIN SELECT RAISE(ABORT, 'Las líneas de un pedido no se borran'); END;
