<!-- Generado por tools/brain_build.py (tools/grafo.py). No editar a mano. -->
# Informe del grafo de conocimiento

Cómo está conectado el cerebro de Varios: qué sostiene todo, qué temas forman grupos, qué conecta temas distintos, qué falta y qué preguntas conviene hacerse. Se regenera con el cerebro (D-018); no forma parte del grafo.

## Resumen

- 6482 nodos: seccion 5602, documento 484, fuente 153, habilidad 65, decision 53, proceso 38, especialista 34, agente 34, puerta 12, departamento 7.
- 10304 relaciones: 60 % EXTRACTADAS (escritas en la fuente), 37 % INFERIDAS (temas compartidos, con puntuación) y 256 AMBIGUAS (para revisar).
- 17 comunidades de temas.

## Nodos centrales

Lo que más cosas conecta. Si cambia, cambia mucho.

1. **Registro de fuentes** (`knowledge/fuentes/registro.md`) · 272 conexiones
2. **Trabajo nocturno de Claude** (`docs/21-trabajo-nocturno.md`) · 227 conexiones
3. **Registro de decisiones** (`DECISIONS.md`) · 199 conexiones
4. **Índice del conocimiento de Varios** (`knowledge/INDEX.md`) · 125 conexiones
5. **Fase 1 del mandato de agentes · Informe de cierre** (`docs/34-fase1-informe.md`) · 102 conexiones
6. **Guia de Arranque Proyecto v1.4 Diseno Cerrado** (`docs/fuentes/Guia_de_Arranque_Proyecto_v1.4_Diseno_Cerrado.md`) · 88 conexiones
7. **Estudios** (`knowledge/estudios/README.md`) · 87 conexiones
8. **Catálogo de procesos P01–P38** (`processes/catalog/README.md`) · 85 conexiones
9. **L2 (puerta técnica)** · 80 conexiones
10. **D-011 · Construir primero, clientes desde el 15/02/2027** · 74 conexiones
11. **Varios · empresa-ia** (`CLAUDE.md`) · 74 conexiones
12. **P22 · Gestión de errores y reintentos** · 70 conexiones

## Puentes entre temas

Nodos por los que pasa el camino entre comunidades distintas (intermediación).

- **Registro de fuentes** · intermediación 0.133 · une la comunidad 2 con 0, 3, 4, 5, 6, 7
- **Trabajo nocturno de Claude** · intermediación 0.079 · une la comunidad 0 con 2, 3, 4, 5, 6, 7
- **Registro de decisiones** · intermediación 0.057 · une la comunidad 0 con 2, 3, 4, 5, 6, 7
- **Habilidades de los agentes** · intermediación 0.039 · une la comunidad 3 con 0, 1, 4, 5, 6, 7
- **L2 (puerta técnica)** · intermediación 0.017 · une la comunidad 13 con 0, 2, 3, 4, 5, 6
- **Índice del conocimiento de Varios** · intermediación 0.015 · une la comunidad 4 con 0, 2, 3, 5, 6, 7
- **Fase 1 del mandato de agentes · Informe de cierre** · intermediación 0.014 · une la comunidad 8 con 0, 2, 3, 4, 5, 6
- **Estudios** · intermediación 0.013 · une la comunidad 8 con 0, 2, 3, 4, 5, 6
- **Guia de Arranque Proyecto v1.4 Diseno Cerrado** · intermediación 0.013 · une la comunidad 10 con 0, 2, 3, 4, 5, 8
- **D-011 · Construir primero, clientes desde el 15/02/2027** · intermediación 0.013 · une la comunidad 7 con 0, 2, 3, 4, 5, 8

## Conexiones sorprendentes

Secciones de carpetas y comunidades distintas que tratan lo mismo y no se enlazan. Relación INFERIDA: compruébala.

- `DECISIONS.md` › D-005 — Aislamiento multi-cliente  ↔  `docs/06-seguridad-y-gobierno.md` › Multi-tenancy  [INFERIDA 0.85]
- `claude/habilidades/business-case.md` › Pasos  ↔  `knowledge/agentes/prop.md` › Caso de negocio resumido  [INFERIDA 0.85]
- `docs/fuentes/Guia_de_Arranque_Proyecto_v1.4_Diseno_Cerrado.md` › 4.1 Reintentos y operaciones duplicadas  ↔  `processes/catalog/P22-gestion-de-errores-y-reintentos.md` › 9. Entradas y salidas de cada tarea  [INFERIDA 0.85]
- `governance/legal/borradores/06-politica-uso-ia.md` › 8. Alfabetización en IA (art. 4)  ↔  `knowledge/fuentes/registro.md` › RIA-ART4-ALFABETIZACION  [INFERIDA 0.85]
- `knowledge/plantillas/entregables/02-informe-diagnostico.md` › 3.5 Riesgo  ↔  `processes/templates/proceso-cliente.md` › 4. Riesgo  [INFERIDA 0.85]
- `docs/21-trabajo-nocturno.md` › Registro  ↔  `web/varios/README.md` › Repaso de la última tanda web (10/12, 04:20)  [INFERIDA 0.85]
- `docs/26-web-clientes.md` › 4. Requisitos legales de la web  ↔  `knowledge/fuentes/registro.md` › LSSI-34-2002  [INFERIDA 0.85]
- `docs/28-auditoria-agentes.md` › Criterio  ↔  `knowledge/fuentes/registro.md` › ANTHROPIC-AGENTES  [INFERIDA 0.85]
- `docs/29-autonomia.md` › Niveles  ↔  `knowledge/fuentes/registro.md` › KNIGHT-NIVELES-AUTONOMIA  [INFERIDA 0.85]
- `claude/habilidades/business-case.md` › Pasos  ↔  `knowledge/agentes/kpi.md` › Hoja de caso de negocio  [INFERIDA 0.75]

## Comunidades

### 0 · servicios/clinicas-y-centros · Trabajo nocturno de Claude y Registro de decisiones

Cohesión 0.08 · 130 nodos: Trabajo nocturno de Claude; Registro de decisiones; Programa de Clínicas y centros; Lista de terminado: Clínicas y centros; Informe de la mañana · 05/12/2026; Base de datos (D-023, propuesta); Plan de noches: los 17 programas del catálogo, familia a familia; Informe de la mañana · 29/11/2026 (y 122 más)

### 1 · claude/habilidades · Legal y privacidad y Arquitecto de procesos

Cohesión 0.08 · 85 nodos: Legal y privacidad; Arquitecto de procesos; Jefe comercial; Director financiero; IA y evaluación; Seguridad; Arquitecto técnico; Plan y seguimiento (y 77 más)

### 2 · knowledge/sectores · Registro de fuentes y Coordinación sectorial y seguros

Cohesión 0.07 · 83 nodos: Registro de fuentes; Coordinación sectorial y seguros; Experto en sanidad privada; Experto en servicios financieros no bancarios; Catálogo de excepciones al abrir un siniestro; Experto en logística y transporte; Normas para abrir un siniestro en una correduría; Experto en industria manufacturera (y 75 más)

### 3 · claude/habilidades · Varios · empresa-ia y Habilidades de los agentes

Cohesión 0.07 · 75 nodos: Varios · empresa-ia; Habilidades de los agentes; Jefe comercial; Arquitecto de procesos; Éxito de cliente; Arquitecto de procesos; Plan y seguimiento; Director comercial (y 67 más)

### 4 · processes/runbooks · Auditoría de agentes y habilidades frente a los procesos (M-040) y Índice del conocimiento de Varios

Cohesión 0.19 · 73 nodos: Auditoría de agentes y habilidades frente a los procesos (M-040); Índice del conocimiento de Varios; Catálogo de procesos P01–P38; Dependencias entre procesos; Mapa de autonomía por proceso, A0–A4 (M-045); P32 · Descubrimiento de procesos; Procesos y estados; P02 · Clasificación y triaje (y 65 más)

### 5 · claude/habilidades · Backend y Especialista en ciberseguridad

Cohesión 0.08 · 63 nodos: Backend; Especialista en ciberseguridad; Arquitecto técnico; Plataforma y operaciones; IA y evaluación; Ingeniero de plataforma y operaciones (DevOps/SRE); Integraciones; Arquitecto de datos e IA (y 55 más)

### 6 · knowledge/agentes · Director financiero y Experto en asesorías, gestorías y despachos

Cohesión 0.11 · 58 nodos: Director financiero; Experto en asesorías, gestorías y despachos; Administración; Experto en asesorías y despachos; Coordinación sectorial · Seguros; Especialista en contabilidad y facturación; Director financiero (CFO); Agentes de la oficina (y 50 más)

### 7 · precedents/oficina · Propuesta de proceso de referencia: siniestros en corredurías y D-011 · Construir primero, clientes desde el 15/02/2027

Cohesión 0.16 · 58 nodos: Propuesta de proceso de referencia: siniestros en corredurías; D-011 · Construir primero, clientes desde el 15/02/2027; Conversaciones con Coordinación sectorial · Seguros; Guion de validación semanal: apertura de siniestros; Conversaciones con Arquitecto de procesos; Memoria de la oficina; Línea base y fichas de métricas · Atalaya; CCS · Consorcio de Compensación de Seguros: riesgos extraordinarios (y 50 más)

### 8 · docs · D-026 · Cada agente sirve a un proceso medido: de 34 se quedan 22 y Fase 1 del mandato de agentes · Informe de cierre

Cohesión 0.12 · 53 nodos: D-026 · Cada agente sirve a un proceso medido: de 34 se quedan 22; Fase 1 del mandato de agentes · Informe de cierre; Estudios; Varios — repositorio maestro; Inventario documental; Fase 1 · Mejoras y examen a ciegas de los puestos; D-047 · Umbrales iniciales para todas las métricas de los puestos; Fase 1 del mandato de agentes · Lista de trabajo (y 45 más)

### 9 · processes/catalog · P22 · Gestión de errores y reintentos y P28 · Gestión de incidentes

Cohesión 0.39 · 43 nodos: P22 · Gestión de errores y reintentos; P28 · Gestión de incidentes; P22 · Gestión de errores y reintentos; P33 · Diseño y validación TO-BE; G0 (puerta de cliente); P32 · Descubrimiento de procesos; P12 · Gestión de cambios; P13 · Aprendizaje y actualización de la wiki (y 35 más)

### 10 · docs/atlas · Guia de Arranque Proyecto v1.4 Diseno Cerrado y Flujo ceo

Cohesión 0.36 · 32 nodos: Guia de Arranque Proyecto v1.4 Diseno Cerrado; Flujo ceo; Ejecucion agentes; Motor conocimiento obsidian; Marco Integral Legal Ciberseguridad IA Espana UE 2026-11-16; Comunicaciones estados; Calidad gobierno; 12 · Ciclo de vida de un proyecto con cliente (y 24 más)

### 11 · claude/habilidades · Legal y privacidad y Responsable de cumplimiento normativo

Cohesión 0.17 · 25 nodos: Legal y privacidad; Responsable de cumplimiento normativo; Especialista legal y privacidad; Propuestas; Cumplimiento normativo; Especialista en propuestas y licitaciones; Responsable de cumplimiento normativo; UE-RIA-OMNIBUS · Reglamento (UE) 2026/1744 (ómnibus digital sobre IA), que modifica el Reglamento (UE) 2024/1689 (y 17 más)

### 12 · knowledge/comercial · Objeciones: qué hay detrás y cómo responder sin presionar y Kit para la primera conversación con clientes

Cohesión 0.19 · 24 nodos: Objeciones: qué hay detrás y cómo responder sin presionar; Kit para la primera conversación con clientes; Plantillas; Guion de demo de 10 minutos; Guion de 30 minutos: conversación de validación; Plantilla · Ficha de cliente; Hojas de una página; Guion de la conversación semanal de validación (y 16 más)

### 13 · precedents/oficina · Acta de protección de la IA y examen de 50 casos y Conversaciones con IA y evaluación

Cohesión 0.23 · 23 nodos: Acta de protección de la IA y examen de 50 casos; L2 (puerta técnica); Conversaciones con IA y evaluación; Reunión: IA y evaluación y Seguridad; 17 · Cerebro, conocimiento y procesos: auditoría e informe; Conversaciones con CEO digital; Conversaciones con Registro de decisiones; Plan de construcción · 18/11/2026 → 12/02/2027 (y 15 más)

### 14 · claude/habilidades · CEO digital y CEO digital

Cohesión 0.14 · 22 nodos: CEO digital; CEO digital; Responsable de decisiones y seguimiento; Bibliotecario / responsable de conocimiento; Bibliotecario; Especialista en calidad y riesgos; INT-GUIA · Guía de Arranque v1.4 (diseño cerrado); D-006 · Primer proceso piloto (y 14 más)

### 15 · knowledge/plantillas · Calidad y riesgo y Plantillas de entregables al cliente (E1)

Cohesión 0.32 · 18 nodos: Calidad y riesgo; L0 (puerta técnica); Plantillas de entregables al cliente (E1); Rúbrica de calidad de entregables y listas de comprobación (C3); Propuesta de diagnóstico · Atalaya Correduría de Seguros (FICTICIA); Propuesta de diagnóstico · [Cliente]; Informe de diagnóstico · [Cliente] · [Proceso]; Plan de piloto · [Cliente] · [Proceso] (y 10 más)

### 16 · claude/habilidades · Diseño y experiencia y Diseñador de producto y experiencia (UX)

Cohesión 0.23 · 13 nodos: Diseño y experiencia; Diseñador de producto y experiencia (UX); LEY-ACCESIBILIDAD-11-2023 · Ley 11/2023 (accesibilidad de productos y servicios, transpone la Directiva (UE) 2019/882); Diseñador de producto y experiencia (UX); D-007 · Nombre provisional: Varios; NNG-HEURISTICAS · 10 heurísticas de usabilidad (Jakob Nielsen); W3C-WCAG22 · Web Content Accessibility Guidelines (WCAG) 2.2; Flujo y pantallas de una tarea (y 5 más)

## Huecos

- **Documentos sin ninguna relación** (2): `precedents/projects/2026-11-oficina-de-agentes.md`; `precedents/solutions/busqueda-texto-cerebro.md`
- **Decisiones que no cita ninguna sección** (1): D-008
- **Procesos sin especialista responsable** (0): ninguno
- **Fuentes registradas que nadie cita** (0): ninguna
- **Referencias rotas** (se citan pero no existen): D-044 ×6
- **Enlaces ambiguos** (un nombre de archivo con varios destinos): 20
  - `docs/34-fase1-informe.md` → `README.md`
  - `docs/34-fase1-informe.md` → `claude/habilidades/README.md`
  - `docs/34-fase1-informe.md` → `docs/atlas/README.md`
  - `docs/34-fase1-informe.md` → `docs/fuentes/aeat/README.md`
  - `docs/34-fase1-informe.md` → `docs/fuentes/sepa/README.md`
  - `docs/34-fase1-informe.md` → `docs/informes/README.md`
  - `docs/34-fase1-informe.md` → `governance/README.md`
  - `docs/34-fase1-informe.md` → `governance/legal/borradores/README.md`
  - `docs/34-fase1-informe.md` → `governance/socios/README.md`
  - `docs/34-fase1-informe.md` → `integrations/README.md`

## Preguntas sugeridas

_Preguntas que este grafo ayuda a responder o que conviene decidir:_

- **¿Por qué «Registro de fuentes» conecta la comunidad 2 con las comunidades 0, 3, 4, 5?**
  _Intermediación alta (0.133): es un puente entre temas._
- **¿Por qué «Trabajo nocturno de Claude» conecta la comunidad 0 con las comunidades 2, 3, 4, 5?**
  _Intermediación alta (0.079): es un puente entre temas._
- **¿Por qué «Registro de decisiones» conecta la comunidad 0 con las comunidades 2, 3, 4, 5?**
  _Intermediación alta (0.057): es un puente entre temas._
- **¿Se aprueba D-033 · Identidad: Keycloak autoalojado para el piloto; los roles siguen en la base de Varios? Sigue en propuesta y la citan 27 secciones.**
  _Una decisión en propuesta que ya sostiene mucho contenido._
- **¿Se aprueba D-027 · Cada proceso tiene un nivel de autonomía A0–A4 con techo y criterio? Sigue en propuesta y la citan 26 secciones.**
  _Una decisión en propuesta que ya sostiene mucho contenido._
- **¿Se aprueba D-019 · Calidad exigente, todo pasa por un socio y cada rechazo se rehace aprendiendo? Sigue en propuesta y la citan 25 secciones.**
  _Una decisión en propuesta que ya sostiene mucho contenido._
- **¿Deberían enlazarse «DECISIONS.md» y «docs/06-seguridad-y-gobierno.md»?**
  _Tratan lo mismo (relación INFERIDA 0.85) pero no se citan._
- **¿Deberían enlazarse «claude/habilidades/business-case.md» y «knowledge/agentes/prop.md»?**
  _Tratan lo mismo (relación INFERIDA 0.85) pero no se citan._
- **¿Siguen vigentes D-008? Ningún documento las cita.**
  _Decisiones que nadie menciona._
- **¿Qué es D-044? Se menciona 6 veces pero no existe en el registro.**
  _Referencia rota._

## Cómo usarlo

- En la oficina, cada agente recibe las secciones que encajan con su encargo **y lo conectado a ellas** (decisiones, procesos, fuentes y secciones relacionadas), con la etiqueta de confianza de cada relación.
- En local: `python3 tools/grafo.py consulta "pregunta"`, `camino "A" "B"` y `explica "X"`.
- Las relaciones INFERIDAS son pistas, no hechos: si una es buena, conviértela en un enlace en el documento y pasará a EXTRACTADA.
