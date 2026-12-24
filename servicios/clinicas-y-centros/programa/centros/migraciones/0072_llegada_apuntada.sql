-- Migración 0072: Alojamientos, cuándo llegaron y cuándo se apuntó (repaso del 22/12/2026; RD 933/2021, art. 6.3 b).
-- `momento` es cuándo empezó la estancia, y desde ahí cuentan las 24 horas. `apuntada`, cuándo se escribió en el
-- programa: si se apunta después, el retraso se ve. Las llegadas de antes se apuntaron en su momento: se quedan vacías.
ALTER TABLE reserva_llegada ADD COLUMN apuntada TEXT CHECK (apuntada IS NULL OR apuntada >= momento);
