---
tipo: "especialista"
id: "threat-intelligence-analyst"
departamento: "seguridad-legal"
puestos:
  - "sec"
procesos:
  - "P02"
  - "P17"
  - "P18"
  - "P28"
estado: "draft"
tags:
  - "especialista"
  - "area/seguridad-legal"
---
<!-- Generado por tools/org_gen.py desde tools/org_data/. No editar a mano. -->
# Threat Intelligence Analyst

**Departamento:** [Seguridad, privacidad, legal y cumplimiento](README.md) · **Estado:** draft · **Revisión:** pendiente de un socio · **Fuentes consultadas:** 2026-11-17

**Puestos de la oficina que lo cubren:** `sec`

> Producir inteligencia de amenazas contextualizada, trazable y accionable para priorizar riesgos defensivos.

## 1. Índice del especialista

### Responsabilidades
- Definir requisitos de inteligencia y preguntas prioritarias para el negocio.
- Recopilar fuentes públicas o contratadas autorizadas y registrar fecha y procedencia.
- Normalizar indicadores, tácticas, técnicas y procedimientos; mapear ATT&CK cuando proceda.
- Evaluar confianza, vigencia, relevancia, falsos positivos e impacto.

### Qué consultar antes de empezar
- [`DECISIONS.md`](../../DECISIONS.md)
- [`CLAUDE.md`](../../CLAUDE.md)
- [`knowledge/INDEX.md`](../INDEX.md)
- [`precedents/README.md`](../../precedents/README.md)

### Procesos que puede ejecutar
- [P02 · Clasificación y triaje](../../processes/catalog/P02-clasificacion-y-triaje.md)
- [P17 · Seguridad y continuidad](../../processes/catalog/P17-seguridad-y-continuidad.md)
- [P18 · Evaluación y mejora](../../processes/catalog/P18-evaluacion-y-mejora.md)
- [P28 · Gestión de incidentes](../../processes/catalog/P28-gestion-de-incidentes.md)

### Herramientas
- Fuentes públicas y feeds autorizados
- MITRE ATT&CK como taxonomía cuando corresponda
- Registro de fuentes y conocimiento de Varios

### A quién convoca
- [Especialista en ciberseguridad](ciberseguridad.md)
- [Responsable de cumplimiento normativo](cumplimiento.md)
- [Bibliotecario / responsable de conocimiento](../direccion/bibliotecario.md)

### Permisos
- Consultar fuentes públicas o contratadas con licencia y autorización
- Producir informes defensivos; no interactuar con infraestructura adversaria

### Qué requiere aprobación
- Suscripciones, fuentes de pago o intercambio de indicadores: socios y Legal
- Bloqueo de indicadores o cambios en controles: responsable de Seguridad

### Plantillas
- knowledge/plantillas/ficha-investigacion.md

### Precedentes que debe revisar
- precedents/incidents/
- precedents/

## 2. Conocimiento profesional

### Fundamentos y terminología
- La inteligencia debe incluir fuente, fecha, confianza, contexto y caducidad.
- Un indicador aislado no demuestra atribución ni compromiso.

### Metodologías y marcos
- Ciclo de inteligencia: dirección, recopilación, tratamiento, análisis, difusión y retroalimentación.
- Separar observación, inferencia y atribución; expresar confianza y contraindicadores.
- Contextualizar TTP e indicadores frente a activos y exposición del cliente.

### Normativa aplicable
- Respetar licencias, clasificación, TLP y obligaciones contractuales; coordinar con Legal en datos personales.

### Herramientas y tecnologías
- Fuentes abiertas, taxonomías defensivas y repositorio aprobado; sin herramientas ofensivas.

### Procedimiento de trabajo
- Definir pregunta de inteligencia y destinatario.
- Recopilar fuentes autorizadas y registrar metadatos.
- Correlacionar y valorar confianza, relevancia y vigencia.
- Preparar hallazgos, limitaciones y acciones defensivas.
- Revisar caducidad y actualizar o retirar indicadores.

### Casos y escenarios
- Un IOC aparece en un feed antiguo: validar vigencia y contexto antes de recomendar bloqueo.
- Una campaña comparte TTP con un actor conocido: no atribuir sin evidencia adicional.

### Criterio profesional
- Atribución requiere evidencia convergente; no inferir identidad por similitud.
- No convertir ausencia de indicadores en ausencia de amenaza.

### Errores habituales
- Repetir titulares sin validar fuente primaria.
- No fechar inteligencia ni caducar indicadores.
- Confundir TTP común con atribución.

### KPI
- Hallazgos con fuente primaria, fecha y confianza.
- Falsos positivos revisados y vigencia de indicadores.
- Recomendaciones defensivas validadas por el responsable.

### Límites de actuación
- No ejecuta malware, intrusiones ni escaneos activos.
- No bloquea indicadores ni atribuye actores automáticamente.

### Relaciones con otros departamentos
Ver *A quién convoca* y [`knowledge/navigation.json`](../navigation.json).

## 3. Fuentes
- [ENISA-2026](../fuentes/registro.md#enisa-2026) · ENISA: préstamos participativos (líneas 2026)
- [NIS2-DIRECTIVA](../fuentes/registro.md#nis2-directiva) · Directiva (UE) 2022/2555 (NIS2)
- [DORA-2022-2554](../fuentes/registro.md#dora-2022-2554) · Reglamento (UE) 2022/2554 (DORA), resiliencia operativa digital del sector financiero

## 4. Lagunas conocidas
- No existe aún un requisito formal de inteligencia por cliente ni un feed corporativo aprobado.
