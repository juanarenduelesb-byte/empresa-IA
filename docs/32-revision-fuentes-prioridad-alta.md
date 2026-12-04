# Revisión de fuentes originales — prioridad alta

**Estado:** lectura de los diez Markdown originales completada; análisis de encaje, no incorporación automática.
**Fecha:** 2026-12-04
**Fuente:** `msitarzewski/agency-agents`, rama `main`.
**Licencia:** MIT. Toda adaptación sustancial debe conservar el aviso de copyright y permiso; no se copia aquí el contenido original.

## Método y límites

Se recuperó el árbol Git recursivo del repositorio fuente y se leyeron los diez archivos completos. Se registraron metadatos, estructura, entregables, flujo operativo y dependencias tecnológicas. Esta revisión no ejecuta scripts de los perfiles, no concede permisos ni acredita que sus herramientas estén disponibles en Varios.

## Fichas revisadas

| Perfil solicitado | Ruta original | Contenido/énfasis observado | Decisión de encaje para Varios |
|---|---|---|---|
| Product Manager | [product/product-manager.md](https://github.com/msitarzewski/agency-agents/blob/main/product/product-manager.md) | Ciclo completo de producto: discovery, oportunidad, PRD, roadmap, GTM, salud de sprint y medición. Metadatos declaran WebFetch, WebSearch, Read, Write y Edit. | No importar el mandato de ownership integral: se solapa con PMO/Arquitecto de procesos y excedería el CEO limitado. Extraer plantillas de discovery/PRD/priorización como capacidad con aprobaciones. |
| UX Researcher | [design/design-ux-researcher.md](https://github.com/msitarzewski/agency-agents/blob/main/design/design-ux-researcher.md) | Investigación cualitativa/cuanti, ética, plan de estudio, personas, protocolo de usabilidad, síntesis y recomendaciones. | Perfil diferenciado solo si su responsabilidad es evidencia de usuario; separar de diseño UX y validación funcional. Participantes, consentimiento y datos personales requieren controles humanos. |
| Data Engineer | [engineering/engineering-data-engineer.md](https://github.com/msitarzewski/agency-agents/blob/main/engineering/engineering-data-engineer.md) | Pipelines ETL/ELT, capas bronze/silver/gold, Spark/Delta, dbt, Great Expectations, Kafka y observabilidad. | No asumir stack Spark/Kafka/cloud. Varios debe priorizar PostgreSQL/API y los datos reales existentes; incorporar como especialidad condicionada a caso de uso y herramientas verificadas. |
| Knowledge Graph Engineer | [engineering/engineering-knowledge-graph-engineer.md](https://github.com/msitarzewski/agency-agents/blob/main/engineering/engineering-knowledge-graph-engineer.md) | Ontologías, entidades/relaciones, ingestión con procedencia, deduplicación, contradicciones, recuperación de subgrafos e impacto. Ejemplos con Neo4j, Cypher y LangChain/LangGraph. | Diferenciar de Bibliotecario: grafo, esquema, procedencia y evaluación de recuperación. No afirmar Neo4j/LangChain disponibles; contrastar con el cerebro/índice real de Varios. |
| Test Automation Engineer | [testing/testing-test-automation-engineer.md](https://github.com/msitarzewski/agency-agents/blob/main/testing/testing-test-automation-engineer.md) | Playwright/Cypress, selectores resilientes, fixtures aisladas, trazas, paralelización CI y gestión de flaky tests. | Especialidad clara, pero adaptar al framework y CI que existan en el repo. No activar ejecución/merge automático; resultados reproducibles y artefactos de prueba. |
| Performance Benchmarker | [testing/testing-performance-benchmarker.md](https://github.com/msitarzewski/agency-agents/blob/main/testing/testing-performance-benchmarker.md) | Baselines, carga, Core Web Vitals, capacidad, análisis de cuellos de botella y ROI. | Capacidad útil bajo demanda. Separar rendimiento técnico de KPI de negocio; toda cifra debe venir de benchmark reproducible con entorno, carga y fecha. |
| Threat Intelligence Analyst | [security/security-threat-intelligence-analyst.md](https://github.com/msitarzewski/agency-agents/blob/main/security/security-threat-intelligence-analyst.md) | Requisitos de inteligencia, ATT&CK, TLP, IOC/STIX, reglas Sigma/YARA, atribución y confidence. | Alto valor para Seguridad. Añadir trazabilidad, fecha/frescura, confianza, falsos positivos y revisión antes de bloquear/publicar. No recolectar fuentes restringidas ni ejecutar muestras o reglas sobre sistemas sin autorización. |
| Incident Responder | [security/security-incident-responder.md](https://github.com/msitarzewski/agency-agents/blob/main/security/security-incident-responder.md) | Triage, severidad, contención, forense, preservación de evidencias, recuperación y post-mortem; incluye ejemplos de scripts de recolección privilegiada. | Perfil consultivo/triage inicialmente. Contención, adquisición forense, borrado, aislamiento y cambios productivos requieren autorización explícita y cadena de custodia. No ejecutar los scripts originales. |
| Cloud Security Architect | [security/security-cloud-security-architect.md](https://github.com/msitarzewski/agency-agents/blob/main/security/security-cloud-security-architect.md) | Zero Trust, IAM, IaC, AWS Organizations/SCP, logging, GuardDuty, Kubernetes NetworkPolicy y CI/CD OIDC. | Perfil de diseño, no operador cloud. No asumir proveedor/infraestructura; cualquier cambio de IAM, red o despliegue necesita revisión y aprobación. |
| FP&A Analyst | [finance/finance-fpa-analyst.md](https://github.com/msitarzewski/agency-agents/blob/main/finance/finance-fpa-analyst.md) | Presupuestos, forecast rolling, variaciones, AOP, MBR, escenarios y asignación de recursos. | Se solapa con CFO/Costes. Mejor capacidad especializada en forecast y análisis de desviaciones con datos conciliados; no aprobar pagos, presupuestos ni decisiones financieras. |

## Hallazgos transversales

1. **Los perfiles describen metodologías, no integraciones de Varios.** La presencia de herramientas o ejemplos en un Markdown externo no prueba que Varios tenga esas herramientas conectadas.
2. **No convertir seniority/persona ficticia en autoridad.** Nombres, años de experiencia y estilo narrativo del origen no son credenciales ni permisos.
3. **La especialidad no amplía el CEO.** Product Manager no puede absorber la orquestación general ni alterar D-006.
4. **Datos y seguridad requieren guardrails.** Datos personales de investigación, evidencias forenses, IOCs y datos financieros necesitan minimización, control de acceso, procedencia y retención.
5. **No copiar código de ejemplo a producción.** Los ejemplos de scripts, Terraform, reglas de detección y pipelines deben revisarse, probarse y adaptarse en un entorno autorizado antes de cualquier uso.

## Puerta de incorporación

Para cada perfil se requiere antes de modificar el catálogo:
- asignar un identificador y departamento coherentes con el modelo Python actual;
- definir misión, no-objetivos, entradas/salidas, permisos, herramientas efectivamente conectadas y límites;
- asociar proceso(s) concretos y un responsable humano;
- especificar métrica observable con fuente y método de cálculo;
- decidir entre perfil de catálogo, habilidad reutilizable o agente ejecutable;
- añadir pruebas de esquema, unicidad, generación y delegación;
- mantener aviso MIT y atribución aplicables.

## Estado

- Diez fuentes originales: **leídas completas**.
- Encaje conceptual: **documentado**.
- Perfiles añadidos al catálogo: **0**.
- Herramientas externas activadas: **0**.
- Ejecución autónoma demostrada: **0**.
- Tests locales: **no ejecutados** (la conexión GitHub permite inspección/escritura, no ejecutar pytest/Ruff).

Siguiente paso: inspeccionar el diff completo y la genealogía divergente de la rama antes de decidir cómo preservar los commits entrantes de `main`. No hacer rebase/merge automático: el historial contiene cambios sustanciales ajenos al alcance de Varios y el usuario pidió mantener el trabajo en la rama designada.
