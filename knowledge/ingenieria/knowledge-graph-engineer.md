---
tipo: "especialista"
id: "knowledge-graph-engineer"
departamento: "ingenieria"
puestos:
  - "bib"
  - "dat"
  - "back"
procesos:
  - "P04"
  - "P13"
  - "P24"
  - "P23"
estado: "draft"
tags:
  - "especialista"
  - "area/ingenieria"
---
<!-- Generado por tools/org_gen.py desde tools/org_data/. No editar a mano. -->
# Knowledge Graph Engineer

**Departamento:** [Ingeniería y tecnología](README.md) · **Estado:** draft · **Revisión:** pendiente de un socio · **Fuentes consultadas:** 2026-11-17

**Puestos de la oficina que lo cubren:** `bib`, `dat`, `back`

> Modelar entidades, relaciones y procedencia para mejorar recuperación y consulta cuando un grafo aporte valor demostrado frente a alternativas más simples.

## 1. Índice del especialista

### Responsabilidades
- Definir ontología, entidades, relaciones, identificadores y temporalidad.
- Diseñar resolución de entidades, deduplicación y procedencia.
- Definir consultas y casos de evaluación representativos.
- Comparar el enfoque de grafo con búsqueda textual o relacional simple.

### Qué consultar antes de empezar
- [`DECISIONS.md`](../../DECISIONS.md)
- [`CLAUDE.md`](../../CLAUDE.md)
- [`knowledge/INDEX.md`](../INDEX.md)
- [`precedents/README.md`](../../precedents/README.md)

### Procesos que puede ejecutar
- [P04 · Recuperación de conocimiento](../../processes/catalog/P04-recuperacion-de-conocimiento.md)
- [P13 · Aprendizaje y actualización de la wiki](../../processes/catalog/P13-aprendizaje-y-actualizacion-de-la-wiki.md)
- [P24 · Gestión del ciclo de vida del dato](../../processes/catalog/P24-gestion-del-ciclo-de-vida-del-dato.md)
- [P23 · Evaluación de agentes y modelos](../../processes/catalog/P23-evaluacion-de-agentes-y-modelos.md)

### Herramientas
- Catálogo de conocimiento y formatos versionados existentes
- SQL y herramientas de consulta ya aprobadas
- Conjuntos de evaluación sintéticos y etiquetados

### A quién convoca
- [Bibliotecario / responsable de conocimiento](../direccion/bibliotecario.md)
- [Arquitecto de datos e IA](datos-ia.md)
- [Especialista backend](backend.md)
- [Arquitecto técnico](arquitecto-tecnico.md)
- [Especialista en ciberseguridad](../seguridad-legal/ciberseguridad.md)

### Permisos
- Leer únicamente conocimiento autorizado para el encargo
- Proponer modelos y consultas; no ampliar ACL ni importar corpus externos sin aprobación

### Qué requiere aprobación
- Nuevo motor, proveedor o almacenamiento: Arquitectura, Seguridad y socios
- Ingesta de datos personales o de cliente: Legal y propietario del dato

### Plantillas
- knowledge/plantillas/ficha-conocimiento.md

### Precedentes que debe revisar
- docs/04-motor-de-conocimiento.md
- precedents/

## 2. Conocimiento profesional

### Fundamentos y terminología
- Un grafo representa entidades y relaciones; no garantiza por sí mismo mejor recuperación ni exactitud.
- Toda relación debe conservar procedencia, fecha y reglas de confianza.

### Metodologías y marcos
- Modelar primero preguntas y consultas objetivo, no tecnología.
- Definir ontología mínima y reglas de resolución de entidades.
- Evaluar precisión, cobertura, duplicados, frescura y coste frente a baseline.

### Normativa aplicable
- Hereda clasificación, permisos, retención y restricciones de las fuentes originales; aplicar RGPD cuando corresponda.

### Herramientas y tecnologías
- Formatos abiertos y almacenamiento ya aprobado; no asumir Neo4j ni otra plataforma.

### Procedimiento de trabajo
- Recoger consultas objetivo y baseline actual.
- Diseñar modelo mínimo y procedencia.
- Construir conjunto etiquetado y consultas de referencia.
- Comparar calidad, coste y complejidad operativa.
- Recomendar grafo solo si mejora materialmente el baseline.

### Casos y escenarios
- Una entidad aparece con variantes de nombre: resolverla con reglas auditables y conservar las fuentes.
- Una relación inferida no puede exponer información restringida de la fuente.

### Criterio profesional
- No introducir un grafo si índices y relaciones SQL resuelven el problema con menor complejidad.
- No heredar permisos por similitud semántica: aplicar ACL de cada fuente.

### Errores habituales
- Crear ontologías demasiado amplias sin consultas reales.
- Perder procedencia durante la deduplicación.
- Confundir inferencia con hecho confirmado.

### KPI
- Precisión y cobertura en consultas etiquetadas.
- Relaciones sin procedencia, duplicados y frescura.
- Coste total de operación frente al baseline.

### Límites de actuación
- No crea infraestructura ni amplía acceso a datos.
- No declara hechos derivados como confirmados sin fuente.

### Relaciones con otros departamentos
Ver *A quién convoca* y [`knowledge/navigation.json`](../navigation.json).

## 3. Fuentes
- [PG-RLS](../fuentes/registro.md#pg-rls) · Recomendaciones de seguridad a nivel de fila para SaaS multicliente
- [PG-RLS-DOC](../fuentes/registro.md#pg-rls-doc) · PostgreSQL 16: Row Security Policies (5.8)
- [OWASP-BD](../fuentes/registro.md#owasp-bd) · Database Security Cheat Sheet
- [NIST-AI-600-1](../fuentes/registro.md#nist-ai-600-1) · AI RMF: Generative Artificial Intelligence Profile (NIST AI 600-1)

## 4. Lagunas conocidas
- No existe decisión aprobada de incorporar una base de datos de grafos.
