# Estética

Programa para centros de estética, uñas y medicina estética. Familia: [Clínicas y centros](../README.md).

- **Estado:** núcleo común hecho con datos inventados (C1 y C2) y módulos del sector hechos (C3, 03/12/2026): fotos antes y después (piden el consentimiento firmado), consentimientos firmados en la tablet, comisiones, stock con aviso de mínimo y avisos, también la petición de reseña (solo se preparan). Falta la facturación (C5) y la revisión legal de las plantillas. Ver [programa](../programa/README.md).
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
