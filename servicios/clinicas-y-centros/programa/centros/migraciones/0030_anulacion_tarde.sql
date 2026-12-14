-- Migración 0030: Fit perfecto (G1, 09/12/2026). Anulaciones de última hora.
-- Una reserva con plaza que el socio o el centro anula a menos de una hora de la clase queda marcada, para que el
-- centro lo vea en la clase y en la ficha del socio junto a las faltas. Se guarda al anular (no se deduce
-- después) porque solo cuenta quien tenía plaza: salir de la lista de espera no es una anulación de última hora.
-- El programa no cobra ni castiga nada por ello: lo decide cada centro en sus normas.
ALTER TABLE reserva_clase ADD COLUMN tarde INTEGER CHECK (tarde IS NULL OR tarde = 1);
