# Fit

Programa para gimnasios y estudios de pilates y yoga. Familia: [Clínicas y centros](../README.md).

- **Estado (10/12/2026):** terminado salvo la remesa validada con el XSD oficial (FT3) y VERI*FACTU (FT5), que esperan documentos de fuera ([cierre](../CIERRE.md)). Fit I (08/12): horario de clases, reservas, lista de espera, pase de lista y página de reservas de los socios ([TERMINADO.md](../TERMINADO.md), FT1 y FT2). Fit II (08/12): tarifas, cuotas mensuales con factura (serie C), mandatos SEPA y remesa pain.008.001.02 que se descarga (FT3 ◐: falta validarla con el XSD oficial). Fit III (08/12): recibos devueltos con su cobro en recepción, tarifas especiales, bonos de clases y entrenamientos personales en la agenda del entrenador (FT4). Auditoría G1 (09/12): recorrido completo sin fallos y regla de lista de espera y anulaciones de última hora ajustada a como lo hacen los programas de gimnasios. Guía: [GUIA.md](GUIA.md). Falta para venderlo: validar la remesa con el XSD oficial (FT3 ◐) y VERI*FACTU (FT5).
- **Referencia del mercado:** el competidor analizado lo vende a 1.190 € + IVA, pago único (03/12/2026). **Nuestro precio lo fija Álvaro** en `negocio/finanzas/precios/`; esta cifra es solo orientación.
- **Orden de construcción:** 7 de 8 en la familia.
- **Datos sensibles:** Baja o media.
- **Nombre de la sala en el perfil:** sala.

## Qué lleva
**Común:** Todo el [núcleo de centros](../../02-arquitectura-centros.md): agenda, clientes, avisos, bonos, caja, facturación con VERI*FACTU, consentimientos, copias y licencia.

**Propio del sector:**
- Horario de clases con plazas, reservas, lista de espera y asistencia
- Reserva online para socios
- Cuotas mensuales con factura y remesa SEPA (fichero para el banco)
- Recibos devueltos y su seguimiento
- Tarifas y entrenamientos personales

## Nota
Distinto del resto (clases y cuotas en vez de citas). Último de la familia.

## Antes de venderlo
Ver los requisitos de [01-por-donde-empezar.md](../../01-por-donde-empezar.md#lo-que-no-se-puede-hacer-en-una-noche-vender).
