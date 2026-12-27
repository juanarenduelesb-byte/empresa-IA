-- Repaso del 26/12/2026: con cinco años de citas, abrir «Hoy» tardaba más de un segundo y, mientras, nadie podía cobrar
-- ni dar una cita (la base atiende de uno en uno). Buscar las citas de un cliente recorría todas las del centro.
CREATE INDEX cita_cliente_inicio ON cita (cliente_id, inicio);
CREATE INDEX cita_animal_inicio ON cita (animal_id, inicio) WHERE animal_id IS NOT NULL;
CREATE INDEX linea_ticket_ticket ON linea_ticket (ticket_id);
CREATE INDEX linea_ticket_cita ON linea_ticket (cita_id) WHERE cita_id IS NOT NULL;
CREATE INDEX cobro_ticket ON cobro (ticket_id);
CREATE INDEX linea_factura_factura ON linea_factura (factura_id);
CREATE INDEX ticket_cliente ON ticket (cliente_id) WHERE cliente_id IS NOT NULL;
CREATE INDEX factura_cliente ON factura (cliente_id) WHERE cliente_id IS NOT NULL;
CREATE INDEX bono_cliente ON bono (cliente_id);
