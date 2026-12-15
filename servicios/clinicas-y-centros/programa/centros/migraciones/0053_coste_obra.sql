-- rehace-tablas (ver db.py: se aplica con las claves ajenas apagadas y se comprueban todas antes de confirmar)
-- Migración 0053: Reformas, coste real de la obra frente a lo presupuestado y avisos de cobro de las certificaciones
-- (R5, 15/12/2026; RE4, RE5 y RE14 en parte de servicios/oficios/TERMINADO.md). Perfil `reformas` del programa de
-- centros (D-051). Se aplica a todos los centros, pero solo Reformas usa lo nuevo.
--
-- 1. Coste por hora (`obra_coste_hora`): lo que le cuesta a la empresa una hora de trabajo (sueldo y Seguridad Social,
--    lo pone el dueño), general o de una persona del equipo, desde un día. No cambia ni se borra: si cambia, se apunta
--    otro desde otro día, y cada hora de un parte cuesta lo que valía el día del parte. Así el coste de lo ya hecho no
--    cambia cuando sube el sueldo.
-- 2. Gastos de la obra (`obra_gasto`): las facturas de subcontratas, maquinaria (alquiler) y otros gastos (y material
--    comprado sin pedido), con su proveedor, número, fecha e importe sin IVA y, si se sabe, la partida. No cambia ni se
--    borra: se anula con el motivo. El material de los pedidos (migración 0052) ya tiene su coste.
-- 3. Umbral del aviso de desvío (`centro.desvio_puntos`): cuántos puntos puede ir el coste por delante del avance de
--    la obra antes de avisar (10 si no se pone; es una hipótesis nuestra, no sale de ninguna fuente).
-- 4. Aviso `obra_sin_cobrar` (`aviso_config`, como `factura_sin_cobrar` del taller, migración 0044): la factura de una
--    certificación con algo pendiente, a los `dias` (15) de su fecha y otra vez cada `dias`. Se prepara y la oficina lo
--    manda a mano: no puede ir «también por correo» automático (lo impide la base). Empieza apagado.

CREATE TABLE obra_coste_hora (
    id              INTEGER PRIMARY KEY,
    persona_id      INTEGER REFERENCES persona(id),
    desde           TEXT NOT NULL CHECK (desde GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]'),
    coste_hora_cent INTEGER NOT NULL CHECK (coste_hora_cent BETWEEN 1 AND 100000),
    apuntado_por    INTEGER NOT NULL REFERENCES persona(id),
    momento         TEXT NOT NULL
);
CREATE UNIQUE INDEX obra_coste_hora_uno ON obra_coste_hora (IFNULL(persona_id, 0), desde);
CREATE TRIGGER obra_coste_hora_sin_cambios BEFORE UPDATE ON obra_coste_hora
BEGIN SELECT RAISE(ABORT, 'Un coste por hora apuntado no cambia: se apunta otro desde otro día'); END;
CREATE TRIGGER obra_coste_hora_sin_borrar BEFORE DELETE ON obra_coste_hora
BEGIN SELECT RAISE(ABORT, 'Un coste por hora apuntado no se borra'); END;

CREATE TABLE obra_gasto (
    id                  INTEGER PRIMARY KEY,
    obra_id             INTEGER NOT NULL REFERENCES obra(id),
    tipo                TEXT NOT NULL CHECK (tipo IN ('subcontrata', 'maquinaria', 'material', 'otro')),
    proveedor_id        INTEGER REFERENCES proveedor(id),
    proveedor_nombre    TEXT NOT NULL CHECK (length(proveedor_nombre) BETWEEN 2 AND 120),
    concepto            TEXT NOT NULL CHECK (length(concepto) BETWEEN 2 AND 200),
    factura_numero      TEXT NOT NULL CHECK (length(factura_numero) BETWEEN 1 AND 60),
    factura_fecha       TEXT NOT NULL CHECK (factura_fecha GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]'),
    importe_cent        INTEGER NOT NULL CHECK (importe_cent BETWEEN 1 AND 10000000000),
    linea_id            INTEGER REFERENCES obra_presupuesto_linea(id),
    persona_id          INTEGER NOT NULL REFERENCES persona(id),
    momento             TEXT NOT NULL,
    anulado_por         INTEGER REFERENCES persona(id),
    anulado_en          TEXT,
    nota_anulacion      TEXT CHECK (nota_anulacion IS NULL OR length(nota_anulacion) BETWEEN 3 AND 300),
    CHECK ((anulado_por IS NULL) = (anulado_en IS NULL) AND (anulado_por IS NULL) = (nota_anulacion IS NULL))
);
CREATE INDEX obra_gasto_obra ON obra_gasto (obra_id, factura_fecha);
CREATE TRIGGER obra_gasto_sin_borrar BEFORE DELETE ON obra_gasto
BEGIN SELECT RAISE(ABORT, 'Los gastos de la obra no se borran: se anulan'); END;
-- Solo se puede anular, una vez, sin tocar lo apuntado.
CREATE TRIGGER obra_gasto_fijo BEFORE UPDATE ON obra_gasto
WHEN OLD.anulado_por IS NOT NULL OR NEW.anulado_por IS NULL
  OR NEW.obra_id IS NOT OLD.obra_id OR NEW.tipo IS NOT OLD.tipo OR NEW.proveedor_id IS NOT OLD.proveedor_id
  OR NEW.proveedor_nombre IS NOT OLD.proveedor_nombre OR NEW.concepto IS NOT OLD.concepto
  OR NEW.factura_numero IS NOT OLD.factura_numero OR NEW.factura_fecha IS NOT OLD.factura_fecha
  OR NEW.importe_cent IS NOT OLD.importe_cent OR NEW.linea_id IS NOT OLD.linea_id
  OR NEW.persona_id IS NOT OLD.persona_id OR NEW.momento IS NOT OLD.momento
BEGIN SELECT RAISE(ABORT, 'Un gasto apuntado no cambia: se anula con el motivo y se apunta otro'); END;

ALTER TABLE centro ADD COLUMN desvio_puntos INTEGER CHECK (desvio_puntos IS NULL OR desvio_puntos BETWEEN 1 AND 100);

CREATE TABLE aviso_config_nueva (
    tipo            TEXT PRIMARY KEY
                    CHECK (tipo IN ('recordatorio', 'cumpleanos', 'sin_venir', 'resena', 'sin_cobrar', 'revision',
                                    'itv', 'revision_coche', 'coche_listo', 'factura_sin_cobrar', 'obra_sin_cobrar')),
    activo          INTEGER NOT NULL DEFAULT 0 CHECK (activo IN (0, 1)),
    dias            INTEGER CHECK (dias IS NULL OR dias BETWEEN 1 AND 730),
    texto           TEXT CHECK (texto IS NULL OR length(texto) BETWEEN 1 AND 500),
    enlace          TEXT CHECK (enlace IS NULL OR (enlace LIKE 'https://%' AND length(enlace) BETWEEN 12 AND 300)),
    por_correo      INTEGER NOT NULL DEFAULT 0 CHECK (por_correo IN (0, 1)),
    -- T13 y R5: los avisos del taller y de las obras no salen solos por correo.
    CHECK (NOT (tipo IN ('itv', 'revision_coche', 'coche_listo', 'factura_sin_cobrar', 'obra_sin_cobrar')
                AND por_correo = 1))
);
INSERT INTO aviso_config_nueva (tipo, activo, dias, texto, enlace, por_correo)
SELECT tipo, activo, dias, texto, enlace, por_correo FROM aviso_config;
INSERT INTO aviso_config_nueva (tipo, activo, dias) VALUES ('obra_sin_cobrar', 0, 15);
DROP TABLE aviso_config;
ALTER TABLE aviso_config_nueva RENAME TO aviso_config;
