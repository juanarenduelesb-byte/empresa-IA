-- Cita confirmada por el cliente (por teléfono o en persona; nada se envía solo). Vacío: sin confirmar.
-- Como «llego_en», es una marca sobre una cita pendiente: el estado guardado sigue siendo 'pendiente'.
ALTER TABLE cita ADD COLUMN confirmada_en TEXT;
