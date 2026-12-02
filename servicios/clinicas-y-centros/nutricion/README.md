# Nutrición

Programa para dietistas-nutricionistas. Familia: [Clínicas y centros](../README.md).

- **Estado:** idea analizada. No hay código todavía.
- **Referencia del mercado:** el competidor analizado lo vende a 890 € + IVA, pago único (03/12/2026). **Nuestro precio lo fija Álvaro** en `negocio/finanzas/precios/`; esta cifra es solo orientación.
- **Orden de construcción:** 5 de 8 en la familia.
- **Datos sensibles:** Alta: datos de salud.
- **Nombre de la sala en el perfil:** consulta.

## Qué lleva
**Común:** Todo el [núcleo de centros](../../02-arquitectura-centros.md): agenda, clientes, avisos, bonos, caja, facturación con VERI*FACTU, consentimientos, copias y licencia.

**Propio del sector:**
- Mediciones (peso, grasa, músculo, perímetros) con gráfica e IMC
- Planes de dieta y menús en PDF o por WhatsApp
- Consulta online por videollamada
- Bonos de revisiones
- Facturación exenta cuando corresponda

## Nota
Sencillo una vez hecho el núcleo de salud.

## Antes de venderlo
Ver los requisitos de [01-por-donde-empezar.md](../../01-por-donde-empezar.md#lo-que-no-se-puede-hacer-en-una-noche-vender).
