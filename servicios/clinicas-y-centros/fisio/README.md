# Fisio

Programa para clínicas de fisioterapia y osteopatía. Familia: [Clínicas y centros](../README.md).

- **Estado:** idea analizada. No hay código todavía.
- **Referencia del mercado:** el competidor analizado lo vende a 1.290 € + IVA, pago único (03/12/2026). **Nuestro precio lo fija Álvaro** en `negocio/finanzas/precios/`; esta cifra es solo orientación.
- **Orden de construcción:** 4 de 8 en la familia.
- **Datos sensibles:** Alta: datos de salud.
- **Nombre de la sala en el perfil:** box.

## Qué lleva
**Común:** Todo el [núcleo de centros](../../02-arquitectura-centros.md): agenda, clientes, avisos, bonos, caja, facturación con VERI*FACTU, consentimientos, copias y licencia.

**Propio del sector:**
- Historia clínica con valoración inicial y escala de dolor (EVA de 0 a 10) con su evolución en gráfica
- Planes de ejercicios con imágenes, en PDF o por WhatsApp
- Bonos de sesiones
- Consentimientos, también de punción seca
- Facturación exenta
- Agenda por fisio y por box

## Nota
Después de Dental: reutiliza historia clínica y consentimientos.

## Antes de venderlo
Ver los requisitos de [01-por-donde-empezar.md](../../01-por-donde-empezar.md#lo-que-no-se-puede-hacer-en-una-noche-vender).
