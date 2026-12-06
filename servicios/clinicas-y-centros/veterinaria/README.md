# Veterinaria

Programa para clínicas veterinarias. Familia: [Clínicas y centros](../README.md).

- **Estado:** completo salvo VERI*FACTU (común) y las revisiones de abogado, veterinario y asesor fiscal (07/12/2026): animales con peso e historia, cita de un animal y cartilla con aviso por WhatsApp (V1, ver el [README del programa](../programa/README.md#veterinaria-i-v1-0612)); quirófano que no se reserva dos veces, autorización de cirugía y anestesia firmada en la tablet para cada intervención y caja con pienso y antiparasitarios con stock (V2, [README del programa](../programa/README.md#veterinaria-ii-v2-0612)); demo completa y [guía](GUIA.md) (V3). Falta el recorrido de auditoría de un día entero (D6). Estado detallado en [TERMINADO.md](../TERMINADO.md#veterinaria).
- **Referencia del mercado:** el competidor analizado lo vende a 1.490 € + IVA, pago único (03/12/2026). **Nuestro precio lo fija Álvaro** en `negocio/finanzas/precios/`; esta cifra es solo orientación.
- **Orden de construcción:** 8 de 8 en la familia.
- **Datos sensibles:** Media: datos del dueño; los del animal no son datos personales.
- **Nombre de la sala en el perfil:** consulta o quirófano.

## Qué lleva
**Común:** Todo el [núcleo de centros](../../02-arquitectura-centros.md): agenda, clientes, avisos, bonos, caja, facturación con VERI*FACTU, consentimientos, copias y licencia.

**Propio del sector:**
- Cliente con varios animales: especie, raza, chip, peso e historia
- Cartilla de vacunas y desparasitaciones con aviso al dueño cuando toca
- Agenda por veterinario y por quirófano
- Autorización de cirugía y anestesia firmada en la tablet
- Venta de pienso y antiparasitarios con stock
- Facturación con IVA (la veterinaria no está exenta)

## Nota
Cambia el modelo de datos (el cliente tiene animales). Se hace después de los sanitarios.

## Antes de venderlo
Ver los requisitos de [01-por-donde-empezar.md](../../01-por-donde-empezar.md#lo-que-no-se-puede-hacer-en-una-noche-vender).
