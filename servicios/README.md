# Servicios: programas por sector

Catálogo de programas de gestión que queremos vender a negocios pequeños y medianos: **pago único, instalados en el ordenador del cliente, con un perfil por sector**. La idea viene de analizar a un competidor que ya lo hace ([00-analisis-competidor.md](00-analisis-competidor.md)). Copiamos el modelo, no sus textos, su marca ni su código.

**Estado (03/12/2026):** análisis hecho y estructura creada. El núcleo de Clínicas y centros tiene ya datos y reglas (agenda, bonos y caja) con datos inventados, un programa que se abre en el navegador (agenda, fichas y caja; `python -m centros --demo`) los módulos de Peluquería y Estética (fórmula de color, comisiones, stock, fotos, consentimientos firmados en la tablet y avisos que solo se preparan) y los de Dental (odontograma FDI, plan de tratamiento que pasa a presupuesto y servicios exentos de IVA o no) y la facturación (series, ticket y factura completa, rectificativa, exención y libro para la gestoría; VERI*FACTU preparado y desactivado hasta leer la especificación oficial de la AEAT). Nada se vende hasta cumplir los requisitos de [01-por-donde-empezar.md](01-por-donde-empezar.md). Decisiones: D-040 y D-041 (propuestas).

## Familias

| Familia | Programas | Resumen |
|---|---|---|
| [Clínicas y centros](clinicas-y-centros/README.md) | 8 | Un solo programa (el núcleo de [02-arquitectura-centros |
| [Oficios](oficios/README.md) | 4 | Cada programa es distinto y depende de servicios de terceros |
| [Empresas y autónomos](empresas-y-autonomos/README.md) | 3 | Programas generales |
| [Complementos con IA](complementos-ia/README.md) | 2 | Se venden encima de otro programa |

## Documentos
1. [Análisis del competidor](00-analisis-competidor.md): qué vende, cómo lo monta, sus puntos débiles y qué podemos copiar.
2. [Por dónde empezar](01-por-donde-empezar.md): comparación de familias, recomendación y lo que falta para vender.
3. [Arquitectura del programa de centros](02-arquitectura-centros.md): un núcleo y un perfil por sector.
4. [Plan de noches](PLAN-NOCHES.md): doce noches hasta tener los 17 programas. Juan lo lanza cada día con «lanza la noche».

## Dónde va cada cosa
- `servicios/<familia>/<programa>/README.md`: ficha de cada programa (qué lleva, prioridad, datos sensibles, estado).
- [`servicios/clinicas-y-centros/programa/`](clinicas-y-centros/programa/README.md): el código del núcleo de centros (datos y reglas en C1, interfaz en C2 y módulos de Peluquería y Estética en C3 y de Dental en C4, 03/12/2026).
- Precios propios: `negocio/finanzas/precios/` (Álvaro).
