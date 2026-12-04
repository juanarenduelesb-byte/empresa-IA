# Hallazgos de consistencia del catálogo y alcance del CEO

Fecha de inspección: 2026-12-04. Rama inspeccionada: `work/varios-agents-phases-1-4`.

## Evidencia de fuente de verdad

Se han inspeccionado directamente en la rama:

- `tools/org_data/agentes.py` (blob `f85dbf77ecd33d9985682ea93ac91a3e2cae868a`).
- `tools/org_data/habilidades.py` (blob `af0d4460957fdef37e20b11c59ee9836fdc02c49`).
- `tools/agentes_gen.py` (blob `d48a1daa1c74fe4b6745791b1d98121fd211caa3`).
- `oficina/README.md` y `oficina/agentes.json`.

El recuento reproducible por inspección estática de las declaraciones fuente es:

- 34 llamadas `ag(id=...)`, con 34 identificadores explícitos distintos.
- 65 llamadas `hab(id=...)`, con 65 identificadores explícitos distintos.
- 7 departamentos en el catálogo generado.

Los SHA de `agentes.py`, `habilidades.py` y `agentes_gen.py` son idénticos entre la rama de trabajo y `main` en esta inspección. Por tanto, el hallazgo aplica a ambas referencias observadas.

## Discrepancia documental

El docstring inicial de `tools/org_data/agentes.py` todavía dice «Fichas de los 28 puestos», mientras que el propio archivo contiene 34 declaraciones. `oficina/README.md` y el generador describen 34. La referencia histórica 28/45 no debe utilizarse como recuento operativo actual.

No se ha editado el archivo fuente ni se ha regenerado ningún artefacto en este hito: corregir el docstring y regenerar salidas debe hacerse como un cambio de código separado, con ejecución de `python tools/agentes_gen.py --check` y pruebas del repositorio.

## Validaciones presentes en el generador

`tools/agentes_gen.py::validar()` comprueba, entre otros aspectos:

- IDs duplicados.
- Departamentos válidos.
- Referencias a habilidades, agentes colaboradores y especialistas existentes.
- Rutas de lectura obligatoria existentes.
- Presencia de misión y nivel.
- Mínimos de reglas y pasos de procedimiento.
- Exactamente un responsable de departamento por cada departamento.

Esta validación estructural no demuestra que los perfiles sean ejecutables, que las herramientas estén conectadas ni que la delegación funcione en runtime.

## Hallazgo de alcance: CEO digital

La ficha `ceo` contiene una regla explícita que cita D-006 y prohíbe convertirse en CEO generalista. Sin embargo, su misión y responsabilidades actuales hablan de recibir «cada encargo», clasificarlo frente al catálogo, asignar agentes y vigilar el cierre. Esa formulación puede interpretarse como una orquestación transversal de toda la firma.

D-006 establece como prioridad descubrir, diseñar, integrar y medir un proceso real; no construir primero un CEO omnisciente. La ficha debe acotarse operacionalmente al proceso piloto aprobado y a sus límites, sin ampliar su autoridad por el mero hecho de añadir perfiles al catálogo. Este documento registra el riesgo; no modifica la ficha ni la decisión aprobada.

## Límites de esta inspección

- La comparación Git confirma que la rama tiene 3 commits propios y está 12 commits por detrás de `main`. Los cambios de `main` observados afectan principalmente a otros módulos y artefactos; no se ha hecho merge, rebase ni reset.
- La búsqueda del nombre `tests/test_agentes.py` devolvió 404; no se concluye que no existan pruebas. Hay que localizar el conjunto real de tests antes de ejecutar la puerta de calidad.
- No se ejecutaron Python, generadores, linters ni tests en un runner local en este hito.
- No se ha modificado `DECISIONS.md`, `CLAUDE.md`, el catálogo fuente ni los JSON generados.

## Siguiente hito

1. Localizar los tests y comandos de CI reales.
2. Corregir el docstring 28/34 en un cambio acotado y validar el generador.
3. Preparar una propuesta de alcance operativo del CEO limitada al proceso piloto, sin tocar D-006.
4. Solo después, decidir qué perfiles de prioridad alta son puestos diferenciados y cuáles son habilidades compartidas.
