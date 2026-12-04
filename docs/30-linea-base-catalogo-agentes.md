# Línea base verificable del catálogo de agentes

**Fecha de revisión:** 04/12/2026  
**Rama revisada:** `work/varios-agents-phases-1-4`  
**Estado:** informe de auditoría; no implica aprobación de cambios de catálogo ni capacidad autónoma ejecutable.

## 1. Fuente de verdad y recuentos

La fuente de verdad del catálogo es `tools/org_data/agentes.py`; las habilidades se definen en `tools/org_data/habilidades.py`. `tools/agentes_gen.py` genera las fichas y `oficina/agentes.json`. La auditoría proceso/métrica se define en `tools/org_data/auditoria.py` y el documento `docs/28-auditoria-agentes.md` se genera con `tools/auditoria_gen.py`.

Comprobación estática realizada leyendo los archivos de la rama:

| Elemento | Recuento | Evidencia |
|---|---:|---|
| Perfiles declarados en `agentes.py` | 34 | 34 llamadas `ag(id=...)` |
| Perfiles en `oficina/agentes.json` | 34 | Claves del objeto `agentes`; mismos IDs que la fuente |
| Entradas de auditoría de agentes | 34 | Mismos IDs que el catálogo |
| Habilidades declaradas en `habilidades.py` | 65 | 65 llamadas `hab(id=...)` |
| Entradas de auditoría de habilidades | 65 | Mismos IDs que la fuente |
| Departamentos | 7 | `DEPS` en `agentes.py` |

**Resultado:** la discrepancia 28/45 frente a 34/65 no existe en la fuente Python actual ni en el JSON generado ni en la auditoría. Sí persisten referencias históricas desactualizadas: el comentario inicial de `agentes.py` y D-017 en `DECISIONS.md` mencionan 28 agentes y 45 habilidades. No se modifican esos documentos en esta intervención porque contienen decisiones y contexto histórico; su reconciliación requiere una propuesta explícita y revisión de socios.

## 2. Estado y límites del catálogo

Las fichas declaran estado `draft` y la propia fuente indica que están pendientes de revisión de un socio. Por tanto, los 34 son **perfiles configurados**, no evidencia de 34 agentes autónomos desplegados o ejecutables.

La auditoría D-026 es una propuesta, no una decisión aprobada. Sus veredictos de mantener, fusionar o retirar no deben aplicarse destructivamente. Deben utilizarse como análisis de cobertura proceso/métrica y como base de cambios reversibles.

El CEO mantiene en su ficha la limitación D-006: coordina el trabajo requerido por el proceso, no se convierte en un CEO omnisciente/generalista, no ejecuta acciones privilegiadas ni se autoaprueba.

## 3. Arquitectura de generación y controles existentes

- `tools/org_data/agentes.py`: definición de perfiles y responsabilidades.
- `tools/org_data/habilidades.py`: biblioteca reutilizable de habilidades.
- `tools/org_data/auditoria.py`: relación de agentes/habilidades con procesos, métricas y propuestas de fusión/retirada.
- `tools/agentes_gen.py`: validación de departamentos, referencias de habilidades, colaboradores, especialistas y completitud mínima de fichas; genera `oficina/agentes.json` y fichas Markdown.
- `tests/test_auditoria_agentes.py`: exige trazabilidad proceso/métrica o propuesta, cobertura de habilidades, cobertura de procesos y sincronía del documento de auditoría.

La oficina y los documentos describen una experiencia amplia, pero eso no demuestra que todos sus flujos sean backend operativo ni que cada perfil pueda ejecutar herramientas. Debe mantenerse la distinción entre catálogo, simulación de oficina, prototipo, proceso en memoria y capacidad realmente ejecutable.

## 4. Puerta de calidad antes de ampliar

Antes de incorporar perfiles de Agency Agents:

1. Leer el perfil original completo y registrar su ruta y licencia.
2. Identificar proceso Varios, necesidad, métrica y propietario funcional.
3. Compararlo con perfiles y habilidades existentes; preferir ampliar una ficha/habilidad antes que duplicar un puesto.
4. Clasificarlo como perfil de catálogo, capacidad reutilizable o agente ejecutable. La última categoría requiere runtime, herramientas, permisos y pruebas reales.
5. Definir entradas, salidas, procedimiento, límites, escalado y colaboraciones.
6. Añadir su correspondencia a la auditoría de procesos/métricas y regenerar artefactos.
7. Ejecutar validadores, tests, generadores en modo `--check` y revisión del diff antes de commit.

La expansión autorizada por el usuario se realizará por prioridad alta, prioridad media y después por familias del catálogo externo. Esta autorización de alcance no cambia D-006 ni convierte D-026 en decisión aprobada.

## 5. Verificación y limitaciones de esta revisión

**Verificado mediante lectura estática de GitHub:** recuentos 34/65; igualdad de IDs entre fuente, JSON y auditoría; estructura del generador y pruebas; limitación del CEO recogida en su ficha.

**No ejecutado en esta revisión:** pytest, Ruff, generadores, build, interfaz 3D, backend, pruebas de integración o ejecución real de agentes. La integración GitHub utilizada permite leer/escribir archivos y no proporciona por sí sola un entorno local para ejecutar la suite. No se declara ninguna fase completada.

**Siguiente hito:** inspeccionar la matriz D-026 completa y el catálogo de Agency Agents para preparar una matriz de incorporación de prioridad alta, con mapeo de cada perfil a proceso, perfil existente, habilidades reutilizables, métrica, estado operativo y fuente/licencia. No modificar el catálogo hasta que esa matriz identifique una incorporación sin duplicidad y con trazabilidad.
