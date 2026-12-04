# Estética

Programa para centros de estética, uñas y medicina estética. Familia: [Clínicas y centros](../README.md).

- **Estado (04/12/2026):** terminado con datos inventados salvo VERI*FACTU (B4): agenda por profesional y por cabina; contraindicaciones y alergias en rojo en cada cita; aviso «Falta firmar» cuando un tratamiento pide un consentimiento que el cliente no tiene; notas de cada sesión (solo profesionales y dirección); fotos antes y después lado a lado por zona; bonos; venta de productos con stock y comisiones; consentimientos (fotodepilación, peeling, micropigmentación, fotos) firmados con el dedo en la tablet con documento imprimible con firma, fecha y hora; avisos, caja, facturación y gestión comunes (B1 a B3). Falta VERI*FACTU (PDF de la AEAT), el envío de correo de verdad, la revisión legal de las plantillas y el recorrido completo de B6. Ver la [guía de uso](GUIA.md), la [lista de terminado](../TERMINADO.md) y el [programa](../programa/README.md#estética-terminada-b4).
- **Referencia del mercado:** el competidor analizado lo vende a 1.190 € + IVA, pago único (03/12/2026). **Nuestro precio lo fija Álvaro** en `negocio/finanzas/precios/`; esta cifra es solo orientación.
- **Orden de construcción:** 2 de 8 en la familia.
- **Datos sensibles:** Media: datos de salud ligeros (contraindicaciones).
- **Nombre de la sala en el perfil:** cabina.

## Qué lleva
**Común:** Todo el [núcleo de centros](../../02-arquitectura-centros.md): agenda, clientes, avisos, bonos, caja, facturación con VERI*FACTU, consentimientos, copias y licencia.

**Propio del sector:**
- Agenda por profesional y por cabina
- Ficha con contraindicaciones, notas de cada sesión y fotos antes y después comparables
- Bonos de sesiones (por ejemplo, láser o tratamientos faciales)
- Venta de productos con stock y comisiones por persona
- Consentimientos (láser, peeling, micropigmentación) firmados en la tablet
- Petición de reseña automática después de la cita

## Nota
Segundo en hacerse: reutiliza todo lo de Peluquería y añade fotos, consentimientos y cabinas.

## Antes de venderlo
Ver los requisitos de [01-por-donde-empezar.md](../../01-por-donde-empezar.md#lo-que-no-se-puede-hacer-en-una-noche-vender).
