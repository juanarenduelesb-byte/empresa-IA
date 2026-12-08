# Psicología

Programa para psicólogos y centros de psicología. Familia: [Clínicas y centros](../README.md).

- **Estado (06/12/2026):** completo salvo VERI*FACTU (común) y la revisión legal. Hecho D1 (perfil, agenda de sesiones de 50 minutos y notas confidenciales cifradas, PS1) y D2 (videollamada, tareas, bonos, consentimientos de menores y de terapia online, demo completa). Guía de uso en [GUIA.md](GUIA.md); estado detallado en [TERMINADO.md](../TERMINADO.md#psicología).
- **Referencia del mercado:** el competidor analizado lo vende a 990 € + IVA, pago único (03/12/2026). **Nuestro precio lo fija Álvaro** en `negocio/finanzas/precios/`; esta cifra es solo orientación.
- **Orden de construcción:** 6 de 8 en la familia.
- **Datos sensibles:** Muy alta: salud mental y menores.
- **Nombre de la sala en el perfil:** sala.

## Qué lleva
**Común:** Todo el [núcleo de centros](../../02-arquitectura-centros.md): agenda, clientes, avisos, bonos, caja, facturación con VERI*FACTU, consentimientos, copias y licencia.

**Propio del sector:**
- Notas de sesión que solo ve quien las escribe (cifradas aparte)
- Sesión online por videollamada con un clic (enlace a un servicio externo)
- Tareas para el paciente en PDF o por WhatsApp
- Consentimientos de menores (con los dos progenitores) y de terapia online
- Bonos y facturación exenta

## Nota
La más delicada por la confidencialidad. Necesita revisión legal antes de venderla.

## Antes de venderlo
Ver los requisitos de [01-por-donde-empezar.md](../../01-por-donde-empezar.md#lo-que-no-se-puede-hacer-en-una-noche-vender).
