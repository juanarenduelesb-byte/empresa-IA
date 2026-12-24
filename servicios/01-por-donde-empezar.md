# Por dónde empezar

Comparación de las cuatro familias para decidir cuál construir primero. Puntuación de 1 (bajo) a 5 (alto), con nuestro criterio a 03/12/2026: **es una propuesta, no una medición**.

| Familia | Productos por cada núcleo | Dificultad técnica | Riesgo legal | Dependencias externas | Se puede empezar hoy |
|---|---|---|---|---|---|
| **Clínicas y centros** | **8 con un solo núcleo** | 3 | 3 (datos de salud en 4 de 8) | Pocas: correo, WhatsApp con un toque | **Sí** |
| Oficios | 1 por producto (cada uno distinto) | 4 | 3 | Muchas: subastas, SES.Hospedajes, Airbnb y Booking, aseguradoras | No |
| Empresas y autónomos | 3, pero Gestión es un programa de contabilidad | 4 | 4 (modelos 303, 130 y 111) | Holded, bandeja de correo | Presupuestos sí; los otros no |
| Complementos con IA | Se venden encima de otro programa | 3 | 3 (voz y grabación de llamadas) | Telefonía, voz, Claude | No sin un programa base |

## Recomendación: Clínicas y centros

1. **Un núcleo, ocho productos.** Lo mismo que hace el competidor: agenda, fichas, caja, bonos, avisos y facturación son comunes. Cada sector añade un perfil (servicios precargados, nombres de las salas, campos de la ficha) y uno o dos módulos propios.
2. **Lo difícil se hace una vez.** VERI*FACTU, la red local con tablets, las copias y la licencia sirven para los ocho.
3. **Orden dentro de la familia**, de menos a más riesgo, para tener algo vendible pronto y el producto estrella bien hecho:
   1. **Peluquería**: sin datos de salud; caja, agenda, comisiones y fórmula de color.
   2. **Estética**: añade cabinas, fotos antes y después y consentimientos; datos de salud ligeros.
   3. **Dental**: el más caro y el más difícil (odontograma, plan de tratamiento, presupuesto, facturación exenta, datos de salud).
   4. Después, Fisio, Nutrición, Psicología (la más delicada por la confidencialidad), Fit (remesas SEPA) y Veterinaria.

Lo que **no** recomendamos: empezar por Oficios. Cada producto es un desarrollo distinto con integraciones frágiles (subastas, el Ministerio del Interior, Airbnb y Booking).

## Lo que no se puede hacer en una noche: vender

Un programa que factura en España es un **sistema informático de facturación**. Para vender el primero hacen falta cosas que no son código:

| Requisito | Por qué | Quién | Estado |
|---|---|---|---|
| Registro de facturación VERI*FACTU correcto (huella encadenada, QR, envío a la AEAT) | Reglamento (RD 1007/2023 y Orden HAC/1177/2024) | Claude lo construye; un asesor fiscal lo revisa | Pendiente |
| **Declaración responsable** del productor, por versión | Obligatoria desde el 29/07/2025; multa de hasta 150.000 € por ejercicio | Esclusa como productor, con asesor | Pendiente |
| Sociedad o alta que factura la venta | Quién es el productor y quién cobra | Socios y gestor (D2, M-003) | Pendiente |
| Certificado de firma de código (Windows) y cuenta de desarrollador de Apple (Mac) | Que el instalador no salga como peligroso | Socios (pago) | Pendiente |
| Contrato de licencia, aviso legal y privacidad | Derechos del cliente, datos de salud | Abogado | Pendiente |
| Pruebas con datos inventados y luego con un centro piloto | Que funcione de verdad | Claude y un centro amigo | Pendiente |

**Conclusión honesta:** esta noche se puede construir el núcleo y los tres primeros perfiles **funcionando en local con datos inventados**. Para que un cliente lo descargue y pague faltan, como mínimo, la declaración responsable, la firma del instalador y la sociedad. Calculamos varias semanas, sobre todo por lo que no depende del código.
