-- Migración 0079: Hostelería, compras y almacén (25/12/2026; HO8, HO9, HO11 y la recepción de HO17 de
-- servicios/hosteleria/TERMINADO.md). Reglamento (CE) 852/2004, art. 5; RD 1021/2022, art. 4.1; Reglamento (CE) 178/2002,
-- art. 18.2 (saber quién suministró cada alimento). Extractos en servicios/hosteleria/normativa.md.
--
-- Lo apuntado al recibir, contar o tirar no se cambia ni se borra: se corrige con una nota, otro recuento o anulando.
-- Cantidades en décimas de la unidad del ingrediente (g, ml o ud); temperaturas en décimas de grado; dinero en céntimos.

-- Cómo se guarda: decide el límite de temperatura al recibirlo. Vacío quiere decir «nadie lo ha dicho», no «da igual».
ALTER TABLE ingrediente ADD COLUMN conservacion TEXT
    CHECK (conservacion IS NULL OR conservacion IN ('ambiente', 'pescado', 'picada', 'preparados', 'congelado', 'frio'));
-- Solo para «frio»: lo que dice la etiqueta o el plan del local.
ALTER TABLE ingrediente ADD COLUMN frio_max_d INTEGER CHECK (frio_max_d IS NULL OR frio_max_d BETWEEN -1000 AND 3000);
ALTER TABLE ingrediente ADD COLUMN minimo_d INTEGER CHECK (minimo_d IS NULL OR minimo_d BETWEEN 0 AND 100000000);

CREATE TABLE proveedor_contacto (
    id                  INTEGER PRIMARY KEY,
    nombre              TEXT NOT NULL UNIQUE COLLATE NOCASE CHECK (length(nombre) BETWEEN 2 AND 80),
    telefono            TEXT CHECK (telefono IS NULL OR length(telefono) BETWEEN 9 AND 20),
    nota                TEXT CHECK (nota IS NULL OR length(nota) <= 200)
);

CREATE TABLE compra_pedido (
    id                  INTEGER PRIMARY KEY,
    proveedor           TEXT NOT NULL CHECK (length(proveedor) BETWEEN 2 AND 80),
    para_dia            TEXT,
    nota                TEXT CHECK (nota IS NULL OR length(nota) <= 300),
    -- preparado (se puede cambiar) → pedido (una persona dice que ya lo ha mandado) → recibido o anulado.
    estado              TEXT NOT NULL DEFAULT 'preparado' CHECK (estado IN ('preparado', 'pedido', 'recibido', 'anulado')),
    creado_por          INTEGER NOT NULL REFERENCES persona(id),
    creado_en           TEXT NOT NULL,
    pedido_por          INTEGER REFERENCES persona(id),
    pedido_en           TEXT,
    cerrado_por         INTEGER REFERENCES persona(id),
    cerrado_en          TEXT
);
CREATE TABLE compra_pedido_linea (
    id                  INTEGER PRIMARY KEY,
    pedido_id           INTEGER NOT NULL REFERENCES compra_pedido(id),
    ingrediente_id      INTEGER NOT NULL REFERENCES ingrediente(id),
    envases             INTEGER NOT NULL CHECK (envases BETWEEN 1 AND 10000),
    -- El envase y su precio de ese día: si luego cambian, el pedido se sigue entendiendo.
    formato             TEXT NOT NULL,
    cantidad_d          INTEGER NOT NULL CHECK (cantidad_d BETWEEN 1 AND 100000000),
    precio_cent         INTEGER NOT NULL CHECK (precio_cent BETWEEN 0 AND 10000000),
    UNIQUE (pedido_id, ingrediente_id)
);

CREATE TABLE mercancia (
    id                  INTEGER PRIMARY KEY,
    pedido_id           INTEGER REFERENCES compra_pedido(id),
    proveedor           TEXT NOT NULL CHECK (length(proveedor) BETWEEN 2 AND 80),
    albaran             TEXT CHECK (albaran IS NULL OR length(albaran) <= 40),
    persona_id          INTEGER NOT NULL REFERENCES persona(id),
    momento             TEXT NOT NULL
);
CREATE INDEX mercancia_momento ON mercancia (momento);
CREATE TABLE mercancia_linea (
    id                  INTEGER PRIMARY KEY,
    mercancia_id        INTEGER NOT NULL REFERENCES mercancia(id),
    ingrediente_id      INTEGER NOT NULL REFERENCES ingrediente(id),
    cantidad_d          INTEGER NOT NULL CHECK (cantidad_d BETWEEN 1 AND 100000000),
    temp_d              INTEGER CHECK (temp_d IS NULL OR temp_d BETWEEN -1000 AND 3000),
    -- El límite que tenía ese día.
    min_d               INTEGER,
    max_d               INTEGER,
    fuera               INTEGER NOT NULL DEFAULT 0 CHECK (fuera IN (0, 1)),
    lote                TEXT CHECK (lote IS NULL OR length(lote) BETWEEN 1 AND 40),
    fecha_limite        TEXT,
    fecha_tipo          TEXT CHECK (fecha_tipo IS NULL OR fecha_tipo IN ('caducidad', 'preferente')),
    -- Otra marca u otro producto en lugar del de siempre: hay que mirar su etiqueta.
    sustituto           TEXT CHECK (sustituto IS NULL OR length(sustituto) BETWEEN 2 AND 80),
    aceptado            INTEGER NOT NULL CHECK (aceptado IN (0, 1)),
    motivo              TEXT CHECK (motivo IS NULL OR length(motivo) BETWEEN 3 AND 200),
    CHECK ((fecha_limite IS NULL) = (fecha_tipo IS NULL)),
    CHECK ((aceptado = 1 AND fuera = 0) OR motivo IS NOT NULL)
);
CREATE INDEX mercancia_linea_de ON mercancia_linea (mercancia_id);
CREATE INDEX mercancia_linea_ingrediente ON mercancia_linea (ingrediente_id, id);
CREATE TABLE mercancia_nota (
    id                  INTEGER PRIMARY KEY,
    mercancia_id        INTEGER NOT NULL REFERENCES mercancia(id),
    texto               TEXT NOT NULL CHECK (length(texto) BETWEEN 3 AND 300),
    persona_id          INTEGER NOT NULL REFERENCES persona(id),
    momento             TEXT NOT NULL
);

CREATE TABLE merma (
    id                  INTEGER PRIMARY KEY,
    ingrediente_id      INTEGER REFERENCES ingrediente(id),
    plato_id            INTEGER REFERENCES plato(id),
    cantidad_d          INTEGER NOT NULL CHECK (cantidad_d BETWEEN 1 AND 100000000),
    motivo              TEXT NOT NULL CHECK (motivo IN ('caducado', 'estropeado', 'caido', 'cocina', 'devuelto', 'otro')),
    nota                TEXT CHECK (nota IS NULL OR length(nota) <= 200),
    -- Lo que costó, con los precios de ese día. Vacío si faltaba alguno.
    coste_cent          INTEGER,
    persona_id          INTEGER NOT NULL REFERENCES persona(id),
    momento             TEXT NOT NULL,
    CHECK ((ingrediente_id IS NULL) <> (plato_id IS NULL)),
    CHECK (motivo <> 'otro' OR nota IS NOT NULL)
);
CREATE INDEX merma_momento ON merma (momento);
CREATE TABLE merma_anulada (
    merma_id            INTEGER PRIMARY KEY REFERENCES merma(id),
    motivo              TEXT NOT NULL CHECK (length(motivo) BETWEEN 3 AND 200),
    persona_id          INTEGER NOT NULL REFERENCES persona(id),
    momento             TEXT NOT NULL
);

-- Una partida que ya no está (se gastó o se tiró): deja de avisar por su fecha.
CREATE TABLE lote_cerrado (
    linea_id            INTEGER PRIMARY KEY REFERENCES mercancia_linea(id),
    como                TEXT NOT NULL CHECK (como IN ('gastado', 'tirado')),
    merma_id            INTEGER REFERENCES merma(id),
    persona_id          INTEGER NOT NULL REFERENCES persona(id),
    momento             TEXT NOT NULL,
    CHECK ((como = 'tirado') = (merma_id IS NOT NULL))
);

CREATE TABLE recuento (
    id                  INTEGER PRIMARY KEY,
    nota                TEXT CHECK (nota IS NULL OR length(nota) <= 200),
    persona_id          INTEGER NOT NULL REFERENCES persona(id),
    momento             TEXT NOT NULL
);

-- El almacén es la suma de esto. Un recuento apunta la diferencia entre lo contado y lo que tenía que haber.
CREATE TABLE almacen_movimiento (
    id                  INTEGER PRIMARY KEY,
    ingrediente_id      INTEGER NOT NULL REFERENCES ingrediente(id),
    tipo                TEXT NOT NULL CHECK (tipo IN ('recepcion', 'merma', 'recuento', 'venta')),
    cantidad_d          INTEGER NOT NULL,
    momento             TEXT NOT NULL,
    mercancia_linea_id  INTEGER REFERENCES mercancia_linea(id),
    merma_id            INTEGER REFERENCES merma(id),
    recuento_id         INTEGER REFERENCES recuento(id),
    contado_d           INTEGER CHECK (contado_d IS NULL OR contado_d >= 0),
    -- Lo que decía el programa al contar. Vacío en el primer recuento: antes no se sabía.
    teorico_d           INTEGER,
    coste_cent          INTEGER,
    CHECK ((tipo = 'recuento') = (contado_d IS NOT NULL AND recuento_id IS NOT NULL)),
    CHECK ((tipo = 'recepcion') = (mercancia_linea_id IS NOT NULL)),
    CHECK ((tipo = 'merma') = (merma_id IS NOT NULL))
);
CREATE INDEX almacen_movimiento_de ON almacen_movimiento (ingrediente_id, id);
CREATE UNIQUE INDEX almacen_un_recuento ON almacen_movimiento (recuento_id, ingrediente_id) WHERE recuento_id IS NOT NULL;

CREATE TRIGGER mercancia_sin_cambios BEFORE UPDATE ON mercancia
BEGIN SELECT RAISE(ABORT, 'Lo apuntado en el almacén no se cambia: se corrige con otro apunte'); END;
CREATE TRIGGER mercancia_sin_borrar BEFORE DELETE ON mercancia
BEGIN SELECT RAISE(ABORT, 'Lo apuntado en el almacén no se borra'); END;
CREATE TRIGGER mercancia_linea_sin_cambios BEFORE UPDATE ON mercancia_linea
BEGIN SELECT RAISE(ABORT, 'Lo apuntado en el almacén no se cambia: se corrige con otro apunte'); END;
CREATE TRIGGER mercancia_linea_sin_borrar BEFORE DELETE ON mercancia_linea
BEGIN SELECT RAISE(ABORT, 'Lo apuntado en el almacén no se borra'); END;
CREATE TRIGGER mercancia_nota_sin_cambios BEFORE UPDATE ON mercancia_nota
BEGIN SELECT RAISE(ABORT, 'Lo apuntado en el almacén no se cambia: se corrige con otro apunte'); END;
CREATE TRIGGER mercancia_nota_sin_borrar BEFORE DELETE ON mercancia_nota
BEGIN SELECT RAISE(ABORT, 'Lo apuntado en el almacén no se borra'); END;
CREATE TRIGGER merma_sin_cambios BEFORE UPDATE ON merma
BEGIN SELECT RAISE(ABORT, 'Lo apuntado en el almacén no se cambia: se corrige con otro apunte'); END;
CREATE TRIGGER merma_sin_borrar BEFORE DELETE ON merma
BEGIN SELECT RAISE(ABORT, 'Lo apuntado en el almacén no se borra'); END;
CREATE TRIGGER merma_anulada_sin_cambios BEFORE UPDATE ON merma_anulada
BEGIN SELECT RAISE(ABORT, 'Lo apuntado en el almacén no se cambia: se corrige con otro apunte'); END;
CREATE TRIGGER merma_anulada_sin_borrar BEFORE DELETE ON merma_anulada
BEGIN SELECT RAISE(ABORT, 'Lo apuntado en el almacén no se borra'); END;
CREATE TRIGGER lote_cerrado_sin_cambios BEFORE UPDATE ON lote_cerrado
BEGIN SELECT RAISE(ABORT, 'Lo apuntado en el almacén no se cambia: se corrige con otro apunte'); END;
CREATE TRIGGER lote_cerrado_sin_borrar BEFORE DELETE ON lote_cerrado
BEGIN SELECT RAISE(ABORT, 'Lo apuntado en el almacén no se borra'); END;
CREATE TRIGGER recuento_sin_cambios BEFORE UPDATE ON recuento
BEGIN SELECT RAISE(ABORT, 'Lo apuntado en el almacén no se cambia: se corrige con otro apunte'); END;
CREATE TRIGGER recuento_sin_borrar BEFORE DELETE ON recuento
BEGIN SELECT RAISE(ABORT, 'Lo apuntado en el almacén no se borra'); END;
CREATE TRIGGER almacen_movimiento_sin_cambios BEFORE UPDATE ON almacen_movimiento
BEGIN SELECT RAISE(ABORT, 'Lo apuntado en el almacén no se cambia: se corrige con otro apunte'); END;
CREATE TRIGGER almacen_movimiento_sin_borrar BEFORE DELETE ON almacen_movimiento
BEGIN SELECT RAISE(ABORT, 'Lo apuntado en el almacén no se borra'); END;
-- Un pedido mandado ya no cambia de líneas: el proveedor tiene el suyo.
CREATE TRIGGER compra_pedido_linea_fija BEFORE DELETE ON compra_pedido_linea
WHEN (SELECT estado FROM compra_pedido WHERE id = OLD.pedido_id) <> 'preparado'
BEGIN SELECT RAISE(ABORT, 'Ese pedido ya está mandado'); END;
CREATE TRIGGER compra_pedido_linea_cambio BEFORE UPDATE ON compra_pedido_linea
BEGIN SELECT RAISE(ABORT, 'Las líneas de un pedido se quitan y se ponen, no se cambian'); END;
CREATE TRIGGER compra_pedido_linea_nueva BEFORE INSERT ON compra_pedido_linea
WHEN (SELECT estado FROM compra_pedido WHERE id = NEW.pedido_id) <> 'preparado'
BEGIN SELECT RAISE(ABORT, 'Ese pedido ya está mandado'); END;
