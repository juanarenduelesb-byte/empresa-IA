-- Migración 0059: Alojamientos, firma del parte en la tablet (A8, 18/12/2026; AL11 de servicios/oficios/TERMINADO.md).
-- RD 933/2021, art. 4.2, releído en el BOE el 18/12/2026 (texto consolidado, última actualización del 27/10/2021;
-- copia literal en servicios/oficios/alojamientos/normativa.md): «Los partes de entrada […] deberán ser firmados por
-- toda persona mayor de catorce años que haga uso de los mismos, conforme al sistema y modelo que se establezca. En el caso de las
-- personas menores de catorce años, sus datos serán proporcionados por la persona mayor de edad de la que vayan
-- acompañados.» Anexo I A.4.a y B.4.a: «Datos del contrato. – Número de referencia. – Fecha. – Firmas.»
--
-- Como los consentimientos de centros (0003): se guarda el texto exacto que se firmó, la imagen de la firma, sus
-- huellas SHA-256 y la fecha y hora; nada se cambia. Diferencias:
-- - El texto lleva el número de documento: va **cifrado** con la clave del centro (D-042), igual que la imagen de la
--   firma. Las huellas son del texto y de la imagen sin cifrar.
-- - `cuerpo_sha256` es la huella del parte sin la línea de la fecha de la firma: si después cambia un dato del viajero
--   (o de la reserva, o de un menor que lo acompaña), la huella del parte de hoy ya no coincide y hay que volver a
--   firmar. La firma vieja se queda, con su texto.
-- - Solo sale de aquí dentro de un bloqueo (AL12, LO 3/2018, art. 32), con su copia cifrada ya escrita.
CREATE TABLE viajero_firma (
    id                  INTEGER PRIMARY KEY,
    viajero_id          INTEGER NOT NULL REFERENCES viajero(id),
    reserva_id          INTEGER NOT NULL REFERENCES reserva(id),
    documento_cifrado   TEXT NOT NULL CHECK (documento_cifrado GLOB 'cifrado:v1:*'),
    documento_sha256    TEXT NOT NULL CHECK (length(documento_sha256) = 64 AND documento_sha256 NOT GLOB '*[^0-9a-f]*'),
    cuerpo_sha256       TEXT NOT NULL CHECK (length(cuerpo_sha256) = 64 AND cuerpo_sha256 NOT GLOB '*[^0-9a-f]*'),
    firma_cifrada       TEXT NOT NULL CHECK (firma_cifrada GLOB 'cifrado:v1:*'),
    firma_sha256        TEXT NOT NULL CHECK (length(firma_sha256) = 64 AND firma_sha256 NOT GLOB '*[^0-9a-f]*'),
    firmado_en          TEXT NOT NULL,
    persona_id          INTEGER NOT NULL REFERENCES persona(id)
);
CREATE INDEX viajero_firma_viajero ON viajero_firma (viajero_id, id);
CREATE TRIGGER viajero_firma_fija BEFORE UPDATE ON viajero_firma
BEGIN SELECT RAISE(ABORT, 'Un parte firmado no se modifica'); END;
CREATE TRIGGER viajero_firma_sin_borrar BEFORE DELETE ON viajero_firma
WHEN NOT EXISTS (SELECT 1 FROM parte_bloqueo WHERE reserva_id = OLD.reserva_id)
BEGIN SELECT RAISE(ABORT, 'Un parte firmado no se borra (RD 933/2021, art. 5.3)'); END;
CREATE TRIGGER viajero_firma_parte_bloqueado BEFORE INSERT ON viajero_firma
WHEN EXISTS (SELECT 1 FROM parte_bloqueo WHERE reserva_id = NEW.reserva_id)
     OR NOT EXISTS (SELECT 1 FROM viajero WHERE id = NEW.viajero_id AND reserva_id = NEW.reserva_id)
BEGIN SELECT RAISE(ABORT, 'Esa firma no es de un viajero de la reserva, o el parte está bloqueado'); END;
