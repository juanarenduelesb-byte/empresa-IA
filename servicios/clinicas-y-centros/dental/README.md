# Dental

Programa para clínicas dentales. Familia: [Clínicas y centros](../README.md).

- **Estado:** núcleo común hecho con datos inventados (C1 y C2), módulos del sector (C4, 03/12/2026) y **Dental terminado en pantalla** (B5, 04/12/2026): odontograma dibujado por pieza y cara con historial, plan que se llena desde el odontograma y pasa a presupuesto con un clic, presupuesto imprimible con firma de aceptación en la tablet, lo hecho y lo pendiente en la ficha, fotos clínicas y radiografías como imagen, consentimientos por tratamiento y facturación exenta (B1). DE1 a DE5 y DE7 en ✔ en la [lista de terminado](../TERMINADO.md); DE6 a medias (VERI*FACTU, gastos e impuestos). Falta la financiación en cuotas y la revisión legal y clínica. Cómo se usa: [guía](GUIA.md). Ver [programa](../programa/README.md#módulos-de-dental-c4).
- **Referencia del mercado:** el competidor analizado lo vende a 1.690 € + IVA, pago único (03/12/2026). **Nuestro precio lo fija Álvaro** en `negocio/finanzas/precios/`; esta cifra es solo orientación.
- **Orden de construcción:** 3 de 8 en la familia.
- **Datos sensibles:** Alta: datos de salud.
- **Nombre de la sala en el perfil:** gabinete.

## Qué lleva
**Común:** Todo el [núcleo de centros](../../02-arquitectura-centros.md): agenda, clientes, avisos, bonos, caja, facturación con VERI*FACTU, consentimientos, copias y licencia.

**Propio del sector:**
- Odontograma por pieza (numeración FDI, 32 piezas permanentes y 20 temporales) con hallazgos y tratamientos
- Plan de tratamiento por fases que pasa a presupuesto, con lo aceptado, lo hecho y lo pendiente
- Presupuesto con financiación en cuotas (solo el cálculo; la financiación la da un tercero)
- Consentimientos por tratamiento (extracción, implante, endodoncia, blanqueamiento) firmados en la tablet
- Fotos y radiografías en la ficha (como archivo; no visor DICOM)
- Facturación exenta de IVA para tratamientos sanitarios; con IVA para lo estético que no lo esté
- Agenda por doctor y por gabinete, con avisos de alergias y anticoagulantes

## Nota
Es el producto estrella y el más caro de la familia. Se hace en tercer lugar, cuando el núcleo esté probado con Peluquería y Estética.

## Antes de venderlo
Ver los requisitos de [01-por-donde-empezar.md](../../01-por-donde-empezar.md#lo-que-no-se-puede-hacer-en-una-noche-vender).
