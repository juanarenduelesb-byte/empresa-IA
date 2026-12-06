<!-- Generado por tools/brain_build.py (tools/grafo.py). No editar a mano. -->
# Informe del grafo de conocimiento

Cómo está conectado el cerebro de Varios: qué sostiene todo, qué temas forman grupos, qué conecta temas distintos, qué falta y qué preguntas conviene hacerse. Se regenera con el cerebro (D-018); no forma parte del grafo.

## Resumen

- 6254 nodos: seccion 5408, documento 456, fuente 153, habilidad 65, decision 47, proceso 38, especialista 34, agente 34, puerta 12, departamento 7.
- 9547 relaciones: 61 % EXTRACTADAS (escritas en la fuente), 36 % INFERIDAS (temas compartidos, con puntuación) y 233 AMBIGUAS (para revisar).
- 15 comunidades de temas.

## Nodos centrales

Lo que más cosas conecta. Si cambia, cambia mucho.

1. **Registro de fuentes** (`knowledge/fuentes/registro.md`) · 261 conexiones
2. **Trabajo nocturno de Claude** (`docs/21-trabajo-nocturno.md`) · 191 conexiones
3. **Registro de decisiones** (`DECISIONS.md`) · 183 conexiones
4. **Índice del conocimiento de Varios** (`knowledge/INDEX.md`) · 125 conexiones
5. **Fase 1 del mandato de agentes · Informe de cierre** (`docs/34-fase1-informe.md`) · 96 conexiones
6. **Guia de Arranque Proyecto v1.4 Diseno Cerrado** (`docs/fuentes/Guia_de_Arranque_Proyecto_v1.4_Diseno_Cerrado.md`) · 86 conexiones
7. **Catálogo de procesos P01–P38** (`processes/catalog/README.md`) · 85 conexiones
8. **Estudios** (`knowledge/estudios/README.md`) · 81 conexiones
9. **L2 (puerta técnica)** · 78 conexiones
10. **Varios · empresa-ia** (`CLAUDE.md`) · 72 conexiones
11. **P22 · Gestión de errores y reintentos** · 70 conexiones
12. **Habilidades de los agentes** (`claude/habilidades/README.md`) · 70 conexiones

## Puentes entre temas

Nodos por los que pasa el camino entre comunidades distintas (intermediación).

- **Registro de fuentes** · intermediación 0.13 · une la comunidad 1 con 0, 3, 4, 5, 6, 7
- **Trabajo nocturno de Claude** · intermediación 0.065 · une la comunidad 0 con 1, 3, 4, 5, 6, 7
- **Registro de decisiones** · intermediación 0.057 · une la comunidad 0 con 1, 3, 4, 5, 6, 7
- **Habilidades de los agentes** · intermediación 0.039 · une la comunidad 3 con 0, 1, 2, 4, 5, 6
- **L2 (puerta técnica)** · intermediación 0.016 · une la comunidad 13 con 0, 1, 3, 4, 5, 6
- **Índice del conocimiento de Varios** · intermediación 0.015 · une la comunidad 4 con 0, 1, 3, 5, 6, 7
- **Fase 1 del mandato de agentes · Informe de cierre** · intermediación 0.014 · une la comunidad 11 con 0, 1, 3, 4, 5, 6
- **Estudios** · intermediación 0.014 · une la comunidad 0 con 1, 3, 4, 5, 6, 7
- **Legal y privacidad** · intermediación 0.012 · une la comunidad 1 con 0, 2, 3, 4, 5, 6
- **Guia de Arranque Proyecto v1.4 Diseno Cerrado** · intermediación 0.012 · une la comunidad 10 con 0, 1, 3, 4, 5, 6

## Conexiones sorprendentes

Secciones de carpetas y comunidades distintas que tratan lo mismo y no se enlazan. Relación INFERIDA: compruébala.

- `DECISIONS.md` › D-005 — Aislamiento multi-cliente  ↔  `docs/06-seguridad-y-gobierno.md` › Multi-tenancy  [INFERIDA 0.85]
- `docs/fuentes/Guia_de_Arranque_Proyecto_v1.4_Diseno_Cerrado.md` › 4.1 Reintentos y operaciones duplicadas  ↔  `processes/catalog/P22-gestion-de-errores-y-reintentos.md` › 9. Entradas y salidas de cada tarea  [INFERIDA 0.85]
- `knowledge/plantillas/entregables/02-informe-diagnostico.md` › 3.5 Riesgo  ↔  `processes/templates/proceso-cliente.md` › 4. Riesgo  [INFERIDA 0.85]
- `docs/26-web-clientes.md` › 4. Requisitos legales de la web  ↔  `knowledge/fuentes/registro.md` › LSSI-34-2002  [INFERIDA 0.85]
- `docs/28-auditoria-agentes.md` › Criterio  ↔  `knowledge/fuentes/registro.md` › ANTHROPIC-AGENTES  [INFERIDA 0.85]
- `docs/29-autonomia.md` › Niveles  ↔  `knowledge/fuentes/registro.md` › KNIGHT-NIVELES-AUTONOMIA  [INFERIDA 0.85]
- `claude/habilidades/business-case.md` › Pasos  ↔  `knowledge/administracion-finanzas/direccion-financiera.md` › Metodologías y marcos  [INFERIDA 0.75]
- `claude/habilidades/casos-sinteticos.md` › Pasos  ↔  `precedents/oficina/encargos/2026-11/2026-11-17-examen-de-25-casos-ficticios-para-atalaya-qq164.md` › Contrato de tarea del CEO  [INFERIDA 0.75]
- `docs/fuentes/Guia_de_Arranque_Proyecto_v1.4_Diseno_Cerrado.md` › 5. Motor de conocimiento: RAW · WIKI · SCHEMA  ↔  `knowledge/direccion/bibliotecario.md` › Fundamentos y terminología  [INFERIDA 0.75]
- `docs/fuentes/Guia_de_Arranque_Proyecto_v1.4_Diseno_Cerrado.md` › ANEXO · PROCESOS QUE DEBEN EXISTIR  ↔  `processes/diagrams/dependencias.md` › Dependencias entre procesos  [INFERIDA 0.75]

## Comunidades

### 0 · servicios/clinicas-y-centros · Trabajo nocturno de Claude y Registro de decisiones

Cohesión 0.07 · 136 nodos: Trabajo nocturno de Claude; Registro de decisiones; Programa de Clínicas y centros; Base de datos (D-023, propuesta); Informe de la mañana · 29/11/2026; Informe de la mañana · 28/11/2026; Informe de la mañana · 27/11/2026; Informe de la mañana · 05/12/2026 (y 128 más)

### 1 · knowledge/sectores · Registro de fuentes y Legal y privacidad

Cohesión 0.07 · 106 nodos: Registro de fuentes; Legal y privacidad; Coordinación sectorial y seguros; Varios · empresa-ia; Responsable de cumplimiento normativo; Experto en sanidad privada; Especialista legal y privacidad; Experto en servicios financieros no bancarios (y 98 más)

### 2 · claude/habilidades · Legal y privacidad y Arquitecto de procesos

Cohesión 0.08 · 87 nodos: Legal y privacidad; Arquitecto de procesos; Jefe comercial; Director financiero; IA y evaluación; Seguridad; Arquitecto técnico; Plan y seguimiento (y 79 más)

### 3 · claude/habilidades · Jefe comercial y Habilidades de los agentes

Cohesión 0.07 · 84 nodos: Jefe comercial; Habilidades de los agentes; Arquitecto de procesos; Arquitecto de procesos; Éxito de cliente; Plan y seguimiento; Propuestas; Director comercial (y 76 más)

### 4 · docs · Auditoría de agentes y habilidades frente a los procesos (M-040) y Índice del conocimiento de Varios

Cohesión 0.18 · 67 nodos: Auditoría de agentes y habilidades frente a los procesos (M-040); Índice del conocimiento de Varios; Dependencias entre procesos; Mapa de autonomía por proceso, A0–A4 (M-045); P32 · Descubrimiento de procesos; Procesos y estados; P02 · Clasificación y triaje; P10 · Aprobación humana (y 59 más)

### 5 · knowledge/agentes · Director financiero y Experto en asesorías, gestorías y despachos

Cohesión 0.11 · 60 nodos: Director financiero; Experto en asesorías, gestorías y despachos; Administración; Experto en asesorías y despachos; P29 · Gestión de costes y capacidad; Coordinación sectorial · Seguros; Especialista en contabilidad y facturación; Director financiero (CFO) (y 52 más)

### 6 · claude/habilidades · Backend y Arquitecto técnico

Cohesión 0.09 · 58 nodos: Backend; Arquitecto técnico; Especialista en ciberseguridad; Plataforma y operaciones; IA y evaluación; Integraciones; Ingeniero de plataforma y operaciones (DevOps/SRE); Arquitecto de datos e IA (y 50 más)

### 7 · precedents/oficina · Propuesta de proceso de referencia: siniestros en corredurías y Conversaciones con Coordinación sectorial · Seguros

Cohesión 0.16 · 58 nodos: Propuesta de proceso de referencia: siniestros en corredurías; Conversaciones con Coordinación sectorial · Seguros; D-011 · Construir primero, clientes desde el 15/02/2027; Guion de validación semanal: apertura de siniestros; Conversaciones con Arquitecto de procesos; Memoria de la oficina; Línea base y fichas de métricas · Atalaya; CCS · Consorcio de Compensación de Seguros: riesgos extraordinarios (y 50 más)

### 8 · processes/catalog · P22 · Gestión de errores y reintentos y Catálogo de procesos P01–P38

Cohesión 0.42 · 39 nodos: P22 · Gestión de errores y reintentos; Catálogo de procesos P01–P38; P28 · Gestión de incidentes; P22 · Gestión de errores y reintentos; P13 · Aprendizaje y actualización de la wiki; P12 · Gestión de cambios; P11 · Entrega y cierre; P02 · Clasificación y triaje (y 31 más)

### 9 · knowledge/plantillas · Bibliotecario y Bibliotecario / responsable de conocimiento

Cohesión 0.18 · 32 nodos: Bibliotecario; Bibliotecario / responsable de conocimiento; L0 (puerta técnica); Matriz de aprobaciones · BORRADOR; Plantillas de entregables al cliente (E1); G6 (puerta de cliente); Propuesta de diagnóstico · Atalaya Correduría de Seguros (FICTICIA); Rúbrica de calidad de entregables y listas de comprobación (C3) (y 24 más)

### 10 · docs/atlas · Guia de Arranque Proyecto v1.4 Diseno Cerrado y Flujo ceo

Cohesión 0.39 · 30 nodos: Guia de Arranque Proyecto v1.4 Diseno Cerrado; Flujo ceo; Ejecucion agentes; Motor conocimiento obsidian; 12 · Ciclo de vida de un proyecto con cliente; Comunicaciones estados; Calidad gobierno; 07 · Motor de conocimiento con Obsidian (y 22 más)

### 11 · docs · D-026 · Cada agente sirve a un proceso medido: de 34 se quedan 22 y Fase 1 del mandato de agentes · Informe de cierre

Cohesión 0.19 · 29 nodos: D-026 · Cada agente sirve a un proceso medido: de 34 se quedan 22; Fase 1 del mandato de agentes · Informe de cierre; Varios — repositorio maestro; Inventario documental; Fase 1 · Mejoras y examen a ciegas de los puestos; D-047 · Umbrales iniciales para todas las métricas de los puestos; Fase 1 del mandato de agentes · Lista de trabajo; Inventario de la web interna (site/) frente a la web para clientes (N5) (y 21 más)

### 12 · claude/habilidades · CEO digital y CEO digital

Cohesión 0.14 · 26 nodos: CEO digital; CEO digital; Calidad y riesgo; Responsable de decisiones y seguimiento; Especialista en calidad y riesgos; INT-GUIA · Guía de Arranque v1.4 (diseño cerrado); Especialista en evaluación de IA; P09 · Control de calidad (y 18 más)

### 13 · precedents/oficina · Acta de protección de la IA y examen de 50 casos y Conversaciones con IA y evaluación

Cohesión 0.28 · 20 nodos: Acta de protección de la IA y examen de 50 casos; L2 (puerta técnica); Conversaciones con IA y evaluación; Reunión: IA y evaluación y Seguridad; Conversaciones con CEO digital; Conversaciones con Registro de decisiones; Conversaciones con Bibliotecario; Conversaciones con Plan y seguimiento (y 12 más)

### 14 · claude/habilidades · Diseño y experiencia y Diseñador de producto y experiencia (UX)

Cohesión 0.26 · 12 nodos: Diseño y experiencia; Diseñador de producto y experiencia (UX); LEY-ACCESIBILIDAD-11-2023 · Ley 11/2023 (accesibilidad de productos y servicios, transpone la Directiva (UE) 2019/882); Diseñador de producto y experiencia (UX); Revisión de accesibilidad; NNG-HEURISTICAS · 10 heurísticas de usabilidad (Jakob Nielsen); W3C-WCAG22 · Web Content Accessibility Guidelines (WCAG) 2.2; Flujo y pantallas de una tarea (y 4 más)

## Huecos

- **Documentos sin ninguna relación** (2): `precedents/projects/2026-11-oficina-de-agentes.md`; `precedents/solutions/busqueda-texto-cerebro.md`
- **Decisiones que no cita ninguna sección** (1): D-008
- **Procesos sin especialista responsable** (0): ninguno
- **Fuentes registradas que nadie cita** (0): ninguna
- **Referencias rotas** (se citan pero no existen): D-044 ×2
- **Enlaces ambiguos** (un nombre de archivo con varios destinos): 20
  - `docs/34-fase1-informe.md` → `README.md`
  - `docs/34-fase1-informe.md` → `claude/habilidades/README.md`
  - `docs/34-fase1-informe.md` → `docs/atlas/README.md`
  - `docs/34-fase1-informe.md` → `docs/fuentes/aeat/README.md`
  - `docs/34-fase1-informe.md` → `docs/informes/README.md`
  - `docs/34-fase1-informe.md` → `governance/README.md`
  - `docs/34-fase1-informe.md` → `governance/legal/borradores/README.md`
  - `docs/34-fase1-informe.md` → `governance/socios/README.md`
  - `docs/34-fase1-informe.md` → `integrations/README.md`
  - `docs/34-fase1-informe.md` → `integrations/catalog/README.md`

## Preguntas sugeridas

_Preguntas que este grafo ayuda a responder o que conviene decidir:_

- **¿Por qué «Registro de fuentes» conecta la comunidad 1 con las comunidades 0, 3, 4, 5?**
  _Intermediación alta (0.13): es un puente entre temas._
- **¿Por qué «Trabajo nocturno de Claude» conecta la comunidad 0 con las comunidades 1, 3, 4, 5?**
  _Intermediación alta (0.065): es un puente entre temas._
- **¿Por qué «Registro de decisiones» conecta la comunidad 0 con las comunidades 1, 3, 4, 5?**
  _Intermediación alta (0.057): es un puente entre temas._
- **¿Se aprueba D-027 · Cada proceso tiene un nivel de autonomía A0–A4 con techo y criterio? Sigue en propuesta y la citan 29 secciones.**
  _Una decisión en propuesta que ya sostiene mucho contenido._
- **¿Se aprueba D-033 · Identidad: Keycloak autoalojado para el piloto; los roles siguen en la base de Varios? Sigue en propuesta y la citan 27 secciones.**
  _Una decisión en propuesta que ya sostiene mucho contenido._
- **¿Se aprueba D-019 · Calidad exigente, todo pasa por un socio y cada rechazo se rehace aprendiendo? Sigue en propuesta y la citan 25 secciones.**
  _Una decisión en propuesta que ya sostiene mucho contenido._
- **¿Deberían enlazarse «DECISIONS.md» y «docs/06-seguridad-y-gobierno.md»?**
  _Tratan lo mismo (relación INFERIDA 0.85) pero no se citan._
- **¿Deberían enlazarse «docs/fuentes/Guia_de_Arranque_Proyecto_v1.4_Diseno_Cerrado.md» y «processes/catalog/P22-gestion-de-errores-y-reintentos.md»?**
  _Tratan lo mismo (relación INFERIDA 0.85) pero no se citan._
- **¿Siguen vigentes D-008? Ningún documento las cita.**
  _Decisiones que nadie menciona._
- **¿Qué es D-044? Se menciona 2 veces pero no existe en el registro.**
  _Referencia rota._

## Cómo usarlo

- En la oficina, cada agente recibe las secciones que encajan con su encargo **y lo conectado a ellas** (decisiones, procesos, fuentes y secciones relacionadas), con la etiqueta de confianza de cada relación.
- En local: `python3 tools/grafo.py consulta "pregunta"`, `camino "A" "B"` y `explica "X"`.
- Las relaciones INFERIDAS son pistas, no hechos: si una es buena, conviértela en un enlace en el documento y pasará a EXTRACTADA.
