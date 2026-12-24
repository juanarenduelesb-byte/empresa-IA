# Concesionario

Programa para compraventas de coches que compran en subastas. Familia: [Oficios](../README.md). Es otro **perfil del programa de centros** (D-041, D-051), como el Taller, Reformas y Alojamientos.

- **Estado:** en construcción desde el 22/12/2026 (K0 a K7 de [docs/21](../../../docs/21-trabajo-nocturno.md)). Qué está hecho, en [TERMINADO.md](../TERMINADO.md#concesionario-compraventas-que-compran-en-subastas).
- **Probarlo y qué mirar:** [GUIA.md](GUIA.md).
- **Auditoría:** [AUDITORIA.md](AUDITORIA.md) (K6, 22/12/2026).
- **Norma:** [normativa.md](normativa.md), copia literal del BOE. Borrador sin revisión fiscal ni legal.
- **Referencia del mercado:** el competidor analizado lo vende a 1.490 € + IVA, pago único (03/12/2026). **Nuestro precio lo fija Álvaro** en `negocio/finanzas/precios/`; esta cifra es solo orientación.
- **Datos sensibles:** media (identidad de quien vende y de quien compra). Sin datos de salud.

## Quién lo usa
| Rol del programa | Aquí se llama | Qué ve |
|---|---|---|
| admin | Dueño | Todo, y es quien pone las reglas de la mesa de compra |
| recepcion | Administración | Stock, papeles, gastos, señales, facturas, libro del REBU |
| profesional | Comercial | El stock y el precio de venta; **ni precio de compra, ni gastos, ni margen** |

## Lo que más cuidado pide
1. **El régimen de IVA lo decide la compra, no la venta.** Un coche comprado con IVA desglosado no puede ir en REBU.
2. **El margen del REBU no resta los gastos.** Se paga IVA sobre venta menos compra aunque el taller se haya comido el beneficio: la mesa de compra lo enseña antes de pujar.
3. **La puja máxima vale lo que vale el precio de venta que escribe el dueño.** El programa no conoce el mercado.
4. **Un año para vender** (ITP y DGT).

## Antes de venderlo
La pregunta 22 de `docs/21` contestada por un asesor fiscal y un abogado, y los requisitos de [01-por-donde-empezar.md](../../01-por-donde-empezar.md#lo-que-no-se-puede-hacer-en-una-noche-vender).
