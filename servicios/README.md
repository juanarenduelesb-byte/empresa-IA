# Servicios: programas por sector

Catálogo de programas de gestión que queremos vender a negocios pequeños y medianos: **pago único, instalados en el ordenador del cliente, con un perfil por sector**. La idea viene de analizar a un competidor que ya lo hace ([00-analisis-competidor.md](00-analisis-competidor.md)). Copiamos el modelo, no sus textos, su marca ni su código.

**Estado (10/12/2026):** Clínicas y centros, **cerrada** (D-050): los ocho programas terminados con datos inventados, guía y demo; falta lo que depende de fuera (VERI*FACTU con los documentos de la AEAT, el esquema oficial de SEPA, la sociedad, el abogado y el asesor). Ver [clinicas-y-centros/CIERRE.md](clinicas-y-centros/CIERRE.md). Siguiente: Oficios (D-051, propuesta). Nada se vende hasta cumplir los requisitos de [01-por-donde-empezar.md](01-por-donde-empezar.md). Decisiones: D-040, D-041 y D-050.

## Familias

| Familia | Programas | Resumen |
|---|---|---|
| [Clínicas y centros](clinicas-y-centros/README.md) | 8 | Un solo programa (el núcleo de [02-arquitectura-centros |
| [Oficios](oficios/README.md) | 4 | Cada programa es distinto y depende de servicios de terceros |
| [Empresas y autónomos](empresas-y-autonomos/README.md) | 3 | Programas generales |
| [Complementos con IA](complementos-ia/README.md) | 2 | Se venden encima de otro programa |
| [Hostelería](hosteleria/README.md) | 1 (propuesta) | Al lado del TPV: alérgenos, escandallo, APPCC, turnos y jornada (D-054). Hechos la carta, el coste, el almacén, los turnos, la sala y la cocina, sin activar |
| [Clubes](clubes/README.md) | 4 (demo) | Pádel, tenis, pádel y tenis, y golf, con el club en 3D desde arriba (D-069). Hecha la demo; no guarda nada |

**Además de los programas:** [Servicios a medida](a-medida/README.md) (D-053, propuesta): diez trabajos por encargo con alcance cerrado (automatizaciones, asistentes, paneles, calculadoras, webs pequeñas, documentos, formación y puesta en marcha de la IA de empresa), sin precios todavía.

## Documentos
1. [Análisis del competidor](00-analisis-competidor.md): qué vende, cómo lo monta, sus puntos débiles y qué podemos copiar.
2. [Por dónde empezar](01-por-donde-empezar.md): comparación de familias, recomendación y lo que falta para vender.
3. [Arquitectura del programa de centros](02-arquitectura-centros.md): un núcleo y un perfil por sector.
4. [Plan de noches](PLAN-NOCHES.md): doce noches hasta tener los 17 programas. Juan lo lanza cada día con «lanza la noche».

## Dónde va cada cosa
- `servicios/<familia>/<programa>/README.md`: ficha de cada programa (qué lleva, prioridad, datos sensibles, estado).
- [`servicios/clinicas-y-centros/programa/`](clinicas-y-centros/programa/README.md): el código del núcleo de centros (datos y reglas en C1, interfaz en C2 y módulos de Peluquería y Estética en C3 y de Dental en C4, 03/12/2026).
- Precios propios: `negocio/finanzas/precios/` (Álvaro).
