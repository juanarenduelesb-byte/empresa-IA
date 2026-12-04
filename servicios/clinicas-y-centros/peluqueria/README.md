# Peluquería

Programa para peluquerías y barberías. Familia: [Clínicas y centros](../README.md).

- **Estado (04/12/2026):** terminado con datos inventados salvo VERI*FACTU (B3): agenda con recordatorio la víspera (WhatsApp con un toque y correo en modo de prueba), felicitaciones, reseña con enlace de Google, clientes sin venir y visitas sin cobrar, cada uno con su interruptor; fórmula de color con historial comparable; comisiones por persona y periodo con liquidación; stock con aviso de mínimo; caja y facturación (B1); gestión desde la pantalla (B2). Falta VERI*FACTU (PDF de la AEAT), el envío de correo de verdad, la revisión legal de las plantillas y el recorrido completo de B6. Ver la [guía de uso](GUIA.md), la [lista de terminado](../TERMINADO.md) y el [programa](../programa/README.md).
- **Referencia del mercado:** el competidor analizado lo vende a 790 € + IVA, pago único (03/12/2026). **Nuestro precio lo fija Álvaro** en `negocio/finanzas/precios/`; esta cifra es solo orientación.
- **Orden de construcción:** 1 de 8 en la familia.
- **Datos sensibles:** Baja: sin datos de salud (salvo alergias a tintes).
- **Nombre de la sala en el perfil:** puesto.

## Qué lleva
**Común:** Todo el [núcleo de centros](../../02-arquitectura-centros.md): agenda, clientes, avisos, bonos, caja, facturación con VERI*FACTU, consentimientos, copias y licencia.

**Propio del sector:**
- Caja rápida táctil: servicios y productos con un toque
- Ficha técnica con la fórmula de color de cada visita (marca, tono, oxidante, tiempo)
- Comisiones por persona sobre servicios y venta de producto
- Stock de producto con aviso de mínimo
- Felicitación de cumpleaños y aviso a quien lleva tiempo sin venir
- Prueba de alergia al tinte registrada con fecha

## Nota
**Primero en hacerse.** Es el más sencillo y sirve para probar el núcleo sin datos de salud.

## Antes de venderlo
Ver los requisitos de [01-por-donde-empezar.md](../../01-por-donde-empezar.md#lo-que-no-se-puede-hacer-en-una-noche-vender).
