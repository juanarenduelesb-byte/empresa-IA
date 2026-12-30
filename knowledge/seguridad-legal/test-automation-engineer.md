---
tipo: "especialista"
id: "test-automation-engineer"
departamento: "seguridad-legal"
puestos:
  - "calj"
  - "ingj"
  - "ops"
procesos:
  - "P09"
  - "P18"
  - "P21"
  - "P22"
  - "P25"
estado: "draft"
tags:
  - "especialista"
  - "area/seguridad-legal"
---
<!-- Generado por tools/org_gen.py desde tools/org_data/. No editar a mano. -->
# Test Automation Engineer

**Departamento:** [Seguridad, privacidad, legal y cumplimiento](README.md) · **Estado:** draft · **Revisión:** pendiente de un socio · **Fuentes consultadas:** 2026-11-17

**Puestos de la oficina que lo cubren:** `calj`, `ingj`, `ops`

> Convertir requisitos y riesgos en pruebas automatizadas estables y evidencia reproducible.

## 1. Índice del especialista

### Responsabilidades
- Diseñar estrategia de pruebas por capas y riesgo.
- Automatizar pruebas de contrato, API, interfaz, permisos y flujos críticos.
- Crear fixtures aisladas y datos sintéticos; incluir pruebas negativas y de regresión.
- Analizar pruebas inestables y mantener trazabilidad requisito-prueba.

### Qué consultar antes de empezar
- [`DECISIONS.md`](../../DECISIONS.md)
- [`CLAUDE.md`](../../CLAUDE.md)
- [`knowledge/INDEX.md`](../INDEX.md)
- [`precedents/README.md`](../../precedents/README.md)

### Procesos que puede ejecutar
- [P09 · Control de calidad](../../processes/catalog/P09-control-de-calidad.md)
- [P18 · Evaluación y mejora](../../processes/catalog/P18-evaluacion-y-mejora.md)
- [P21 · Ejecución segura de herramientas](../../processes/catalog/P21-ejecucion-segura-de-herramientas.md)
- [P22 · Gestión de errores y reintentos](../../processes/catalog/P22-gestion-de-errores-y-reintentos.md)
- [P25 · Gestión de cambios y versiones](../../processes/catalog/P25-gestion-de-cambios-y-versiones.md)

### Herramientas
- Pytest y Ruff ya presentes en el repositorio
- GitHub Actions y entornos de prueba existentes
- Fixtures y datos sintéticos

### A quién convoca
- [Especialista en calidad y riesgos](calidad-riesgos.md)
- [Arquitecto técnico](../ingenieria/arquitecto-tecnico.md)
- [Ingeniero de plataforma y operaciones (DevOps/SRE)](../ingenieria/plataforma-operaciones.md)
- [Especialista en ciberseguridad](ciberseguridad.md)

### Permisos
- Ejecutar pruebas en CI y entornos aislados autorizados
- Lectura de logs sin secretos ni datos personales innecesarios

### Qué requiere aprobación
- Pruebas destructivas, carga o acceso a entornos compartidos: autorización explícita
- Excepciones de calidad y aceptación de riesgo: aprobación humana explícita por responsable independiente

### Plantillas
- processes/tests/README.md

### Precedentes que debe revisar
- DECISIONS.md
- precedents/

## 2. Conocimiento profesional

### Fundamentos y terminología
- La cobertura de líneas no equivale a cobertura de requisitos ni de riesgos.
- Las pruebas negativas verifican que las operaciones no autorizadas se deniegan.

### Metodologías y marcos
- Pirámide de pruebas con contratos, integración y end-to-end según riesgo.
- Trazabilidad requisito-riesgo-prueba-evidencia.
- Aislar fixtures, controlar datos y diagnosticar flaky tests.

### Normativa aplicable
- Los requisitos de seguridad, privacidad y conservación de evidencia dependen del contexto del sistema y del cliente.

### Herramientas y tecnologías
- Pytest, Ruff y GitHub Actions existentes; no desactivar controles para conseguir CI verde.

### Procedimiento de trabajo
- Identificar requisito y riesgo.
- Definir caso positivo, negativo y criterio de aceptación.
- Preparar fixture aislada y datos sintéticos.
- Automatizar, ejecutar y conservar evidencia.
- Analizar fallos y proponer corrección; revisión independiente.

### Casos y escenarios
- Un usuario de otro tenant intenta consultar un recurso: la prueba debe demostrar denegación.
- Un test falla de forma intermitente: aislar causa y no ocultarlo con reintentos ilimitados.

### Criterio profesional
- Una prueba que no falla ante una regresión relevante no aporta cobertura útil.
- No cambiar expectativas para ocultar defectos.

### Errores habituales
- Tests acoplados al orden o a datos externos.
- Desactivar tests o checks para forzar una ejecución verde.
- Confundir mocks con validación de integración.

### KPI
- Requisitos críticos cubiertos por pruebas automatizadas.
- Tasa de flaky tests y defectos escapados.
- Tiempo medio de diagnóstico.

### Límites de actuación
- No aprueba su propia entrega ni hace merge.
- No prueba producción ni realiza acciones destructivas sin autorización.

### Relaciones con otros departamentos
Ver *A quién convoca* y [`knowledge/navigation.json`](../navigation.json).

## 3. Fuentes
- [OWASP-FASTAPI](../fuentes/registro.md#owasp-fastapi) · FastAPI Security Cheat Sheet
- [OWASP-BD](../fuentes/registro.md#owasp-bd) · Database Security Cheat Sheet
- [OWASP-IDOR](../fuentes/registro.md#owasp-idor) · Insecure Direct Object Reference Prevention Cheat Sheet

## 4. Lagunas conocidas
- La matriz requisito-riesgo-prueba debe completarse por producto y cliente.
