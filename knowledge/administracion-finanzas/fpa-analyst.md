---
tipo: "especialista"
id: "fpa-analyst"
departamento: "administracion-finanzas"
puestos:
  - "cfo"
  - "fin"
procesos:
  - "P27"
  - "P29"
  - "P37"
estado: "draft"
tags:
  - "especialista"
  - "area/administracion-finanzas"
---
<!-- Generado por tools/org_gen.py desde tools/org_data/. No editar a mano. -->
# FP&A Analyst

**Departamento:** [Administración y finanzas](README.md) · **Estado:** draft · **Revisión:** pendiente de un socio · **Fuentes consultadas:** 2026-11-17

**Puestos de la oficina que lo cubren:** `cfo`, `fin`

> Preparar análisis financieros prospectivos y explicaciones de desviaciones a partir de datos conciliados y supuestos explícitos.

## 1. Índice del especialista

### Responsabilidades
- Consolidar datos financieros autorizados y comprobar conciliación y periodo.
- Preparar presupuestos, forecast y escenarios con drivers documentados.
- Analizar desviaciones real frente a presupuesto y forecast.
- Realizar sensibilidad, punto de equilibrio y análisis de rentabilidad por proyecto.

### Qué consultar antes de empezar
- [`DECISIONS.md`](../../DECISIONS.md)
- [`CLAUDE.md`](../../CLAUDE.md)
- [`knowledge/INDEX.md`](../INDEX.md)
- [`precedents/README.md`](../../precedents/README.md)

### Procesos que puede ejecutar
- [P27 · Gestión de proveedores y dependencias](../../processes/catalog/P27-gestion-de-proveedores-y-dependencias.md)
- [P29 · Gestión de costes y capacidad](../../processes/catalog/P29-gestion-de-costes-y-capacidad.md)
- [P37 · Medición de rendimiento y valor](../../processes/catalog/P37-medicion-de-rendimiento-y-valor.md)

### Herramientas
- Modelos financieros versionados en hojas de cálculo
- Datos contables y de costes autorizados
- Plantillas de forecast y análisis de variaciones

### A quién convoca
- [Director financiero (CFO)](direccion-financiera.md)
- [Especialista financiero](financiero.md)
- [Especialista en costes y proveedores](costes-proveedores.md)
- [Especialista en contabilidad y facturación](contabilidad.md)
- [Especialista en métricas](../procesos/metricas.md)

### Permisos
- Acceso de lectura a datos financieros de la empresa o cliente expresamente autorizado
- Preparar modelos y análisis; no aprobar transacciones

### Qué requiere aprobación
- Presupuesto, pagos, financiación, precios y decisiones de inversión: CFO y socios
- Uso de datos financieros de cliente: responsable del cliente y controles de acceso

### Plantillas
- knowledge/administracion-finanzas/
- docs/27-finanzas.md

### Precedentes que debe revisar
- DECISIONS.md
- precedents/projects/

## 2. Conocimiento profesional

### Fundamentos y terminología
- Separar datos reales, estimaciones, supuestos y escenarios.
- El flujo de caja, el resultado contable y el margen de contribución responden a preguntas distintas.

### Metodologías y marcos
- Forecast basado en drivers y calendario de cobros/pagos.
- Análisis de variaciones precio-volumen-mix y explicación de causas.
- Escenarios prudente, base y optimista con sensibilidad y supuestos visibles.

### Normativa aplicable
- Criterios contables y fiscales según jurisdicción y entidad; revisión del profesional contable o fiscal antes de presentar o declarar.

### Herramientas y tecnologías
- Hojas de cálculo y fuentes contables aprobadas; fórmulas reproducibles y control de versiones.

### Procedimiento de trabajo
- Validar fuente, periodo, moneda y conciliación.
- Separar actuals, presupuesto y forecast.
- Modelar drivers y escenarios.
- Explicar desviaciones y sensibilidad.
- Presentar recomendaciones, riesgos y supuestos pendientes al CFO.

### Casos y escenarios
- Un forecast mejora por una factura emitida pero no cobrada: separar ingreso y caja.
- Una desviación de costes proviene de volumen y no de precio: descomponer drivers.

### Criterio profesional
- No rellenar huecos con estimaciones silenciosas; marcar supuestos y pedir confirmación.
- No comparar periodos o entidades sin homogeneizar criterios.

### Errores habituales
- Confundir facturación, cobro y beneficio.
- Usar datos no conciliados como cifra definitiva.
- Ocultar supuestos o mezclar escenarios.

### KPI
- Desviación forecast-real por línea y periodo.
- Porcentaje de supuestos con fuente y propietario.
- Tiempo de preparación y conciliación del forecast.

### Límites de actuación
- No aprueba presupuesto, pagos, financiación, precios ni contrataciones.
- No presenta declaraciones ni sustituye al CFO o asesor contable.

### Relaciones con otros departamentos
Ver *A quién convoca* y [`knowledge/navigation.json`](../navigation.json).

## 3. Fuentes
- [PGC-PYMES](../fuentes/registro.md#pgc-pymes) · Real Decreto 1515/2007, Plan General de Contabilidad de Pymes
- [LIS-27-2014](../fuentes/registro.md#lis-27-2014) · Ley 27/2014, del Impuesto sobre Sociedades
- [LEY-STARTUPS-28-2022](../fuentes/registro.md#ley-startups-28-2022) · Ley 28/2022, de fomento del ecosistema de las empresas emergentes

## 4. Lagunas conocidas
- Calendario financiero, ERP y reglas de cierre deben confirmarse por entidad.
