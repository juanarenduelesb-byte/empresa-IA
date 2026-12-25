-- Migración 0087: si se anula lo tirado de una partida, la partida vuelve a avisar por su fecha (repaso del 25/12/2026).
--
-- Antes se quedaba cerrada para siempre: la comida seguía en la cámara y nadie avisaba de que caducaba. El apunte de lo
-- tirado y su anulación siguen sin poder borrarse; solo se quita la marca de «ya no queda», y solo si está anulado.
DROP TRIGGER lote_cerrado_sin_borrar;
CREATE TRIGGER lote_cerrado_sin_borrar BEFORE DELETE ON lote_cerrado
WHEN OLD.merma_id IS NULL OR NOT EXISTS (SELECT 1 FROM merma_anulada a WHERE a.merma_id = OLD.merma_id)
BEGIN SELECT RAISE(ABORT, 'Lo apuntado en el almacén no se borra'); END;
-- Las que ya se quedaron así vuelven a avisar.
DELETE FROM lote_cerrado WHERE merma_id IN (SELECT merma_id FROM merma_anulada);
