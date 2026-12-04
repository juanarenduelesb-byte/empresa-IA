# Matriz preliminar de encaje — prioridad alta

**Estado:** análisis de encaje, no aprobación de perfiles ni cambios del catálogo.  
**Rama:** `work/varios-agents-phases-1-4`  
**Fecha:** 04/12/2026

## Propósito y criterio

Esta matriz contrasta los diez perfiles priorizados con el catálogo interno vigente (34 perfiles), las habilidades existentes (65) y los procesos P01–P38. Es una primera decisión de arquitectura para evitar crear puestos duplicados. **No sustituye la lectura completa de cada perfil original de Agency Agents**: antes de adaptar o copiar contenido hay que revisar su Markdown íntegro, metadatos, licencia y atribución en el repositorio fuente.

La autorización del usuario permite ampliar el catálogo, pero no convierte automáticamente cada perfil externo en un agente ejecutable. La decisión debe separar:
- **Perfil de catálogo:** especialidad localizable y documentada.
- **Capacidad/habilidad reutilizable:** procedimiento que se asigna a un agente existente.
- **Agente ejecutable:** solo cuando exista runtime, herramientas, permisos, entradas/salidas, pruebas y propietario operativo.

D-006 permanece intacta: el CEO digital sigue limitado a la orquestación del proceso de referencia; ningún perfil nuevo amplía su mandato generalista. D-026 sigue siendo propuesta y no se aplican fusiones ni retiradas automáticamente.

## Encaje preliminar

| Perfil prioritario | Encaje interno que debe comprobarse | Procesos candidatos | Habilidades internas relacionadas | Hipótesis inicial |
|---|---|---|---|---|
| Product Manager | `proj` Arquitecto de procesos; `pmo`; `exito` | P05, P31–P38 | `plan-con-criterio`, `mapeo-as-is`, `diseno-to-be`, `revision-valor` | Probable capacidad transversal de priorización de producto y discovery; no crear un segundo PMO. Nuevo perfil solo si su mandato y entregables son distintos. |
| UX Researcher | `val` Validación; `ux` Diseño y experiencia | P03, P10, P32, P33 | `entrevista-descubrimiento`, `sintesis-entrevistas`, `prueba-usabilidad`, `flujo-pantallas` | Solapamiento alto. Evaluar especialización en investigación de usuarios y evidencia; decidir entre ampliar `val`/`ux` o crear perfil con frontera explícita. |
| Data Engineer | `back` Backend; `dat` Datos de prueba; `kpi` Métricas | P07, P14, P24, P34, P35 | `modelo-datos`, `ficha-metrica`, `linea-base`, `casos-sinteticos` | Puede aportar ingeniería de pipelines/calidad/linaje no cubierta explícitamente. Requiere comprobar stack y necesidad real antes de crear agente. |
| Knowledge Graph Engineer | `bib` Bibliotecario; `back`; `ia` IA y evaluación | P04, P13, P16, P23, P24 | `ficha-conocimiento`, `contraste-fuentes`, `citar-cerebro`, `modelo-datos` | Diferenciar curación de conocimiento de diseño/operación de grafo, ontologías, resolución de entidades y evaluación de recuperación. Posible especialidad técnica, no duplicar bibliotecario. |
| Test Automation Engineer | `calj` Calidad y riesgo; `ingj`; `back` | P08–P10, P17, P23, P25 | `pruebas`, `criterio-aceptacion`, `revision-entregable`, `integracion-continua` | Candidato claro a especialidad de automatización de pruebas; definir frontera frente a QA funcional y demostrar herramientas de ejecución reales. |
| Performance Benchmarker | `ops` Plataforma y operaciones; `back`; `kpi` | P15, P18, P26, P29 | `observabilidad`, `ficha-metrica`, `linea-base`, `copias-restauracion` | Especialidad potencial de pruebas de carga, profiling y capacidad; separar benchmark técnico de KPI de negocio y no inventar resultados sin entorno. |
| Threat Intelligence Analyst | `sec` Seguridad; `leg` Legal y privacidad | P17, P19, P20, P27, P28, P30 | `modelo-amenazas`, `contraste-fuentes`, `mapa-obligaciones` | Complemento de inteligencia de amenazas externas, TTP, fuentes y priorización contextual; no duplicar análisis de amenazas de producto ni vigilancia no autorizada. |
| Incident Responder | `ops` Plataforma y operaciones; `sec` Seguridad | P15, P17, P26, P28 | `runbook-incidente`, `observabilidad`, `copias-restauracion` | Especialidad operativa plausible. Separar respuesta técnica, coordinación, preservación de evidencias y notificación legal; acciones externas siempre aprobadas. |
| Cloud Security Architect | `sec`; `back`; `ops`; `int` Integraciones | P14, P17, P20, P21, P27, P30 | `modelo-amenazas`, `modelo-datos`, `ficha-integracion`, `observabilidad` | Posible especialidad de arquitectura cloud; hoy no se debe asumir proveedor ni infraestructura cloud. Perfil de catálogo hasta que haya entorno y responsabilidades concretas. |
| FP&A Analyst | `cfo` Director financiero; `fin` Costes; `kpi` | P29, P31, P37 | `coste-unitario`, `margen-proyecto`, `business-case`, `linea-base` | Solapamiento alto con CFO/costes. Puede ser capacidad de escenarios, forecast y análisis de desviaciones; no crear doble dueño del modelo financiero. |

## Puertas de decisión por perfil

Antes de aprobar una incorporación:
1. Leer íntegramente el perfil original de Agency Agents y registrar ruta, autoría y licencia aplicable.
2. Comparar misión, responsabilidades, herramientas, entradas/salidas y flujo operativo con el agente interno propuesto.
3. Definir qué capacidad falta en Varios y qué proceso concreto la consume.
4. Definir métrica observable y fuente de datos; no aceptar métricas aspiracionales sin instrumentación.
5. Declarar límites, permisos, datos permitidos, escalado y aprobación humana.
6. Elegir explícitamente entre ampliar una ficha existente, añadir habilidad reutilizable, añadir perfil de catálogo o habilitar agente ejecutable.
7. Actualizar fuente Python, auditoría D-026 (sin convertirla en decisión aprobada), generadores, JSON/fichas derivadas y pruebas de consistencia en un mismo cambio revisable.
8. Ejecutar validadores y pruebas en entorno real antes de declarar integración.

## Estado de verificación

| Evidencia | Estado |
|---|---|
| Catálogo interno y habilidades | Leídos desde fuentes Python; 34 perfiles y 65 habilidades |
| Procesos P01–P38 | Catálogo leído; P31–P38 se identifican como propuestas en la fuente |
| Auditoría D-026 | Leída; permanece propuesta |
| Perfiles originales de Agency Agents (10) | Pendiente de lectura completa y registro de licencia/ruta |
| Runtime y herramientas disponibles para cada perfil | No demostrado por esta matriz |
| Tests, Ruff y generadores | No ejecutados en esta sesión; la interfaz GitHub usada aquí es de lectura/escritura, no un runner local |
| Cambios en el catálogo | Ninguno en esta matriz |

## Siguiente hito

Obtener los diez perfiles originales completos de Agency Agents, registrar sus rutas y licencia, y revisar las hipótesis anteriores una por una. Solo después se preparará una propuesta de incorporación concreta con cambios mínimos en el catálogo y su auditoría.