-- Hora a la que llega el cliente (recepción la marca con un toque). Vacío: todavía no ha llegado.
ALTER TABLE cita ADD COLUMN llego_en TEXT;
