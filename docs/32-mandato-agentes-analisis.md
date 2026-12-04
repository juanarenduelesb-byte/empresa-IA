# Mandato de agentes · Análisis previo a la fase 1

Fecha: 04/12/2026. Encargo de Juan: llevar la organización de agentes de Varios a nivel profesional en cinco fases (1 auditar y perfeccionar los agentes actuales; 2 diez especialistas de prioridad alta; 3 diez de prioridad media; 4 evaluar el catálogo completo de Agency Agents; 5 oficina 3D conectada). Este documento es el análisis previo: qué hay en la referencia, qué hay en el repositorio, qué falta y cómo se va a hacer la fase 1. **Hecho** es lo medido; **propuesta** es lo que se va a hacer.

## 1. La referencia: Agency Agents

- **Qué es (hecho):** repositorio con licencia MIT (Copyright 2025 AgentLand Contributors) con **283 perfiles** de agentes en Markdown: ingeniería 66, especializados 59, marketing 37, videojuegos 21, GIS 13, seguridad 12, diseño 10, ventas 9, pruebas 9, gestión de proyectos 7, publicidad 7, producto 6, académico 6, soporte 6, computación espacial 6, finanzas 5, sanidad 3, investigación 1. Además, playbooks y runbooks de coordinación (`strategy/`) e integraciones con herramientas.
- **Cómo está hecho cada perfil (hecho):** cabecera con nombre, descripción, color, emoji y «vibe»; luego, casi siempre, las mismas secciones: identidad y memoria (una persona con nombre y años de experiencia), misión, **reglas críticas**, **entregables técnicos con plantillas completas** (PRD, matriz RICE, plan de lanzamiento, informe de incidente…), **flujo de trabajo por fases**, estilo de comunicación, aprendizaje, **métricas de éxito con umbrales** y capacidades avanzadas. Longitud mediana: 243 líneas (p10: 97; p90: 482).
- **Lo mejor, que nos interesa:** plantillas de entregable listas para rellenar; reglas críticas concretas y accionables; flujo por fases con salidas; métricas con números; tono profesional definido.
- **Lo que no nos sirve tal cual:** están en inglés y pensados para EE. UU.; la «persona» inventada con nombre y años de experiencia no aporta en una organización con permisos; casi ninguno define **permisos, aprobación humana ni límites** (solo 17 de 283 declaran herramientas); no están conectados a procesos, conocimiento ni decisiones; muchos prometen capacidades sin herramientas que las respalden. Nosotros ya tenemos lo que a ellos les falta (procesos, puertas, permisos, trazabilidad); a nosotros nos falta lo que ellos tienen (profundidad operativa y plantillas).

## 2. Nuestra organización hoy

- **Hecho:** 34 puestos en `tools/org_data/agentes.py` en 7 departamentos (Dirección 4, Comercial 6, Procesos 3, Ingeniería 6, Calidad 4, Administración 5, Sectores 6). Cada puesto enlaza con una ficha de conocimiento (`especialistas.py`: 34, con metodologías, herramientas, permisos, aprobación, fuentes, normativa y casos) y con habilidades (`habilidades.py`: 65 procedimientos cortos). Las fichas se generan en `knowledge/agentes/` (unas 100 líneas cada una, juntando puesto y conocimiento) y la oficina las lee de `oficina/brain.json`.
- **Auditoría previa (D-026, propuesta, sin aprobar):** 22 puestos «mantener», 5 «fusionar» (dec→pmo, val, cont, fin, cump) y 7 «retirar» (admj, sal, ase, fnz, ind, logi, conta), con motivo y proceso en `tools/org_data/auditoria.py` y `docs/28-auditoria-agentes.md`.
- **Medida de profundidad por puesto (hecho):** entre 2 y 5 responsabilidades, 2 a 5 entregables (solo el nombre, sin plantilla), 3 a 6 pasos de procedimiento, 1 a 3 errores, 1 a 3 KPI (sin umbral), y **casi todos con un solo límite**.

## 3. Brechas frente a la rúbrica del mandato

| Dimensión | Estado | Brecha principal |
|---|---|---|
| Especialización | ◐ | La profundidad está en la ficha de conocimiento, no en el puesto; algunos puestos son una lista corta |
| Diferenciación | ◐ | 5 solapes y 7 puestos sin proceso detectados en D-026, sin resolver |
| Metodología | ◐ | Procedimientos de 3 a 6 pasos, sin entradas ni salidas por paso |
| Entregables | ✘ | Solo nombres; ninguna plantilla ni formato con criterio de aceptación |
| Calidad | ◐ | «Criterio» y KPI sin umbral ni forma de medirlo |
| Seguridad | ◐ | Reglas de oficina comunes y buenas; límites por puesto escasos; herramientas autorizadas solo en la ficha de conocimiento |
| Trazabilidad | ✔ | Procesos, fuentes, decisiones y auditoría enlazados; se mantiene |
| Colaboración | ◐ | Con quién, pero no cuándo ni con qué entrega; escalado poco explícito |
| Integración | ✔ | Generadores, cerebro, grafo y oficina conectados; se mantiene |
| Mantenibilidad | ◐ | Hay pruebas de integridad; no hay prueba de **calidad mínima** por puesto |

Además faltan, en casi todos: **entradas** que necesita, **lo que no le corresponde**, **estilo de trabajo**, **gestión de incertidumbre**, **casos de uso** y **escalado** con disparadores concretos.

## 4. Cómo se hará la fase 1 (propuesta)

1. **Esquema ampliado del puesto**, en los mismos datos fuente (`agentes.py`), sin copias a mano: `entradas`, `no_hace`, `estilo`, `metodologias` (con cuándo usar cada una), `plantillas` (formato de cada entregable con sus apartados y su criterio de aceptación), `incertidumbre`, `escalado` (disparador → a quién → qué entrega), `herramientas` autorizadas y `permisos` (tomados de la ficha de conocimiento, sin ampliar nada), `casos` (uso real con entrada y salida esperada), y KPI con umbral o con «umbral pendiente» y quién lo fija.
2. **Prueba de calidad mínima** (`tests/test_calidad_agentes.py`) con la rúbrica de 10 dimensiones: falla si a un puesto activo le falta un apartado, si repite literalmente texto de otro puesto, si un colaborador o una habilidad no existen, si un permiso no está en su ficha de conocimiento o si el CEO gana competencias fuera de D-006.
3. **Un puesto de referencia primero** (CEO, por D-006), revisado contra el Product Manager y el Incident Responder de Agency Agents; luego el resto por departamentos con el mismo estándar, cada uno con contenido propio de su oficio.
4. **Solapes y retiradas de D-026:** se resuelven según lo que decidan los socios (ver pregunta abajo). No se borra nada.
5. **Regenerar** fichas, cerebro y grafo; `comprobar.sh` y pruebas en verde; informe de fase con lo hecho, archivos, decisiones, pruebas y pendientes.
6. **Trabajo en la rama `fase-1-agentes`** y propuesta de cambios para revisión, sin tocar `main` directamente (lo pide el mandato).

## 5. Lo que el mandato pide y choca con lo que ya está registrado

- **Ramas y propuestas de cambio frente a D-012:** el mandato pide rama y PR revisable; D-012 permite aceptar uno mismo si no hay conflictos. Se sigue el mandato (rama y PR). La herramienta `gh` no tiene sesión en este entorno: la PR se abre desde la web de GitHub.
- **D-026 está en propuesta:** aplicar sus fusiones y retiradas sería convertir una propuesta en decisión. Necesita el visto bueno de los socios.
- **Licencia MIT:** se adapta, no se copia. Si algún texto sustancial se reutiliza, se conserva el aviso de copyright de AgentLand Contributors en `docs/fuentes/` y en la ficha afectada.
