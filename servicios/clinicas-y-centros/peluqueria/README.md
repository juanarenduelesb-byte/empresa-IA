# Peluquería

Programa para peluquerías y barberías. Familia: [Clínicas y centros](../README.md).

- **Estado:** núcleo común hecho con datos inventados (C1 y C2) y módulos del sector hechos (C3, 03/12/2026): fórmula de color por visita, comisiones, stock con aviso de mínimo, consentimiento de la prueba de alergia firmado en la tablet y avisos (solo se preparan). Falta la facturación (C5) y la revisión legal de las plantillas. Ver [programa](../programa/README.md).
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
