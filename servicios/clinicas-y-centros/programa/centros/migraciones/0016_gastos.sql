-- Migración 0016: gastos del centro (C3, 05/12/2026, N15).
-- Cada gasto es una factura o recibo de un proveedor, con su categoría, IVA soportado y, si se quiere, el
-- documento adjunto (guardado por su huella en la carpeta de archivos, como las fotos de las fichas).
-- Un gasto no se cambia: se corrige (se apunta otro y el primero queda borrado con motivo) o se borra con motivo.
-- Lo borrado no se pierde: sigue en la base, fuera de las cuentas.

CREATE TABLE gasto (
    id                  INTEGER PRIMARY KEY,
    fecha               TEXT NOT NULL CHECK (fecha GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]'),
    categoria           TEXT NOT NULL,
    proveedor           TEXT NOT NULL CHECK (length(proveedor) BETWEEN 1 AND 120),
    concepto            TEXT CHECK (concepto IS NULL OR length(concepto) <= 200),
    numero_factura      TEXT CHECK (numero_factura IS NULL OR length(numero_factura) <= 40),
    base_cent           INTEGER NOT NULL CHECK (base_cent >= 0),
    tipo_iva_bp         INTEGER NOT NULL CHECK (tipo_iva_bp BETWEEN 0 AND 10000),
    cuota_cent          INTEGER NOT NULL CHECK (cuota_cent >= 0),
    total_cent          INTEGER NOT NULL CHECK (total_cent > 0),
    forma_pago          TEXT CHECK (forma_pago IS NULL OR forma_pago IN
                            ('efectivo', 'tarjeta', 'transferencia', 'domiciliacion', 'bizum')),
    adjunto_sha256      TEXT,
    adjunto_mime        TEXT,
    adjunto_tamano      INTEGER,
    apuntado_por        INTEGER NOT NULL REFERENCES persona(id),
    apuntado_en         TEXT NOT NULL,
    corrige_id          INTEGER REFERENCES gasto(id),
    borrado_en          TEXT,
    borrado_por         INTEGER REFERENCES persona(id),
    motivo_borrado      TEXT,
    CHECK (base_cent + cuota_cent = total_cent),
    CHECK ((borrado_en IS NULL) = (motivo_borrado IS NULL))
);
CREATE INDEX gasto_fecha ON gasto (fecha);

-- Solo se puede marcar como borrado (una vez); lo demás no cambia.
CREATE TRIGGER gasto_sin_cambios BEFORE UPDATE ON gasto
WHEN OLD.borrado_en IS NOT NULL
  OR NEW.fecha IS NOT OLD.fecha OR NEW.categoria IS NOT OLD.categoria OR NEW.proveedor IS NOT OLD.proveedor
  OR NEW.concepto IS NOT OLD.concepto OR NEW.numero_factura IS NOT OLD.numero_factura
  OR NEW.base_cent IS NOT OLD.base_cent OR NEW.tipo_iva_bp IS NOT OLD.tipo_iva_bp
  OR NEW.cuota_cent IS NOT OLD.cuota_cent OR NEW.total_cent IS NOT OLD.total_cent
  OR NEW.adjunto_sha256 IS NOT OLD.adjunto_sha256
BEGIN SELECT RAISE(ABORT, 'Un gasto apuntado no se cambia: se corrige o se borra con motivo'); END;
CREATE TRIGGER gasto_sin_borrar BEFORE DELETE ON gasto
BEGIN SELECT RAISE(ABORT, 'Un gasto no se borra de la base: se marca como borrado con motivo'); END;
