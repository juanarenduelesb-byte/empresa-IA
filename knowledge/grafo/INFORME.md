<!-- Generado por tools/brain_build.py (tools/grafo.py). No editar a mano. -->
# Informe del grafo de conocimiento

Cómo está conectado el cerebro de Varios: qué sostiene todo, qué temas forman grupos, qué conecta temas distintos, qué falta y qué preguntas conviene hacerse. Se regenera con el cerebro (D-018); no forma parte del grafo.

## Resumen

- 6453 nodos: seccion 5574, documento 483, fuente 153, habilidad 65, decision 53, proceso 38, especialista 34, agente 34, puerta 12, departamento 7.
- 10263 relaciones: 60 % EXTRACTADAS (escritas en la fuente), 37 % INFERIDAS (temas compartidos, con puntuación) y 256 AMBIGUAS (para revisar).
- 17 comunidades de temas.

## Nodos centrales

Lo que más cosas conecta. Si cambia, cambia mucho.

1. **Registro de fuentes** (`knowledge/fuentes/registro.md`) · 271 conexiones
2. **Trabajo nocturno de Claude** (`docs/21-trabajo-nocturno.md`) · 226 conexiones
3. **Registro de decisiones** (`DECISIONS.md`) · 200 conexiones
4. **Índice del conocimiento de Varios** (`knowledge/INDEX.md`) · 125 conexiones
5. **Fase 1 del mandato de agentes · Informe de cierre** (`docs/34-fase1-informe.md`) · 102 conexiones
6. **Guia de Arranque Proyecto v1.4 Diseno Cerrado** (`docs/fuentes/Guia_de_Arranque_Proyecto_v1.4_Diseno_Cerrado.md`) · 88 conexiones
7. **Estudios** (`knowledge/estudios/README.md`) · 87 conexiones
8. **Catálogo de procesos P01–P38** (`processes/catalog/README.md`) · 85 conexiones
9. **L2 (puerta técnica)** · 80 conexiones
10. **Varios · empresa-ia** (`CLAUDE.md`) · 74 conexiones
11. **D-011 · Construir primero, clientes desde el 15/02/2027** · 73 conexiones
12. **P22 · Gestión de errores y reintentos** · 70 conexiones

## Puentes entre temas

Nodos por los que pasa el camino entre comunidades distintas (intermediación).

- **Registro de fuentes** · intermediación 0.129 · une la comunidad 2 con 1, 3, 4, 5, 6, 7
- **Trabajo nocturno de Claude** · intermediación 0.078 · une la comunidad 1 con 2, 3, 4, 5, 6, 7
- **Registro de decisiones** · intermediación 0.058 · une la comunidad 1 con 2, 3, 4, 5, 6, 7
- **Habilidades de los agentes** · intermediación 0.041 · une la comunidad 6 con 0, 1, 3, 4, 5, 7
- **L2 (puerta técnica)** · intermediación 0.015 · une la comunidad 14 con 1, 2, 3, 5, 6, 7
- **Fase 1 del mandato de agentes · Informe de cierre** · intermediación 0.015 · une la comunidad 15 con 1, 2, 3, 4, 5, 6
- **Estudios** · intermediación 0.014 · une la comunidad 4 con 1, 2, 3, 5, 6, 7
- **Índice del conocimiento de Varios** · intermediación 0.014 · une la comunidad 3 con 1, 2, 4, 5, 6, 7
- **Guia de Arranque Proyecto v1.4 Diseno Cerrado** · intermediación 0.013 · une la comunidad 11 con 1, 3, 4, 5, 6, 9
- **D-011 · Construir primero, clientes desde el 15/02/2027** · intermediación 0.012 · une la comunidad 8 con 1, 2, 3, 4, 5, 6

## Conexiones sorprendentes

Secciones de carpetas y comunidades distintas que tratan lo mismo y no se enlazan. Relación INFERIDA: compruébala.

- `DECISIONS.md` › D-005 — Aislamiento multi-cliente  ↔  `docs/06-seguridad-y-gobierno.md` › Multi-tenancy  [INFERIDA 0.85]
- `claude/habilidades/business-case.md` › Pasos  ↔  `knowledge/agentes/prop.md` › Caso de negocio resumido  [INFERIDA 0.85]
- `docs/fuentes/Guia_de_Arranque_Proyecto_v1.4_Diseno_Cerrado.md` › 4.1 Reintentos y operaciones duplicadas  ↔  `processes/catalog/P22-gestion-de-errores-y-reintentos.md` › 9. Entradas y salidas de cada tarea  [INFERIDA 0.85]
- `DECISIONS.md` › D-043 — Envío real de los avisos por correo con el servidor del propio centro  ↔  `servicios/clinicas-y-centros/programa/README.md` › Envío real de correo (C4, 05/12)  [INFERIDA 0.85]
- `docs/21-trabajo-nocturno.md` › Registro  ↔  `servicios/clinicas-y-centros/programa/README.md` › Qué hay  [INFERIDA 0.85]
- `docs/21-trabajo-nocturno.md` › Registro  ↔  `servicios/clinicas-y-centros/programa/README.md` › Facturación (C5)  [INFERIDA 0.85]
- `docs/21-trabajo-nocturno.md` › Registro  ↔  `servicios/clinicas-y-centros/programa/README.md` › Estética terminada (B4)  [INFERIDA 0.85]
- `docs/21-trabajo-nocturno.md` › Registro  ↔  `servicios/clinicas-y-centros/programa/README.md` › Estética terminada (B4)  [INFERIDA 0.85]
- `docs/21-trabajo-nocturno.md` › Registro  ↔  `servicios/clinicas-y-centros/programa/README.md` › Envío real de correo (C4, 05/12)  [INFERIDA 0.85]
- `docs/21-trabajo-nocturno.md` › Registro  ↔  `servicios/clinicas-y-centros/TERMINADO.md` › Psicología  [INFERIDA 0.85]

## Comunidades

### 0 · claude/habilidades · Legal y privacidad y Arquitecto de procesos

Cohesión 0.08 · 87 nodos: Legal y privacidad; Arquitecto de procesos; Jefe comercial; Director financiero; IA y evaluación; Seguridad; Arquitecto técnico; Plan y seguimiento (y 79 más)

### 1 · docs · Trabajo nocturno de Claude y Registro de decisiones

Cohesión 0.08 · 83 nodos: Trabajo nocturno de Claude; Registro de decisiones; Base de datos (D-023, propuesta); Informe de la mañana · 29/11/2026; Informe de la mañana · 28/11/2026; Informe de la mañana · 27/11/2026; Identidad y roles: opciones para los socios y, más adelante, los clientes (S3a); Plan maestro: la empresa completa, sin que se escape nada (y 75 más)

### 2 · knowledge/sectores · Registro de fuentes y Coordinación sectorial y seguros

Cohesión 0.08 · 82 nodos: Registro de fuentes; Coordinación sectorial y seguros; Experto en sanidad privada; Experto en servicios financieros no bancarios; Catálogo de excepciones al abrir un siniestro; Experto en logística y transporte; Normas para abrir un siniestro en una correduría; Experto en industria manufacturera (y 74 más)

### 3 · processes/runbooks · Auditoría de agentes y habilidades frente a los procesos (M-040) y Índice del conocimiento de Varios

Cohesión 0.19 · 73 nodos: Auditoría de agentes y habilidades frente a los procesos (M-040); Índice del conocimiento de Varios; Catálogo de procesos P01–P38; Dependencias entre procesos; Mapa de autonomía por proceso, A0–A4 (M-045); P32 · Descubrimiento de procesos; Procesos y estados; P02 · Clasificación y triaje (y 65 más)

### 4 · servicios/clinicas-y-centros · Programa de Clínicas y centros y Lista de terminado: Clínicas y centros

Cohesión 0.16 · 72 nodos: Programa de Clínicas y centros; Lista de terminado: Clínicas y centros; Informe de la mañana · 05/12/2026; Plan de noches: los 17 programas del catálogo, familia a familia; Informe de la mañana · 07/12/2026; Informe de la mañana · 04/12/2026; Estudios; Informe de la mañana · 03/12/2026 (y 64 más)

### 5 · claude/habilidades · Backend y Especialista en ciberseguridad

Cohesión 0.08 · 63 nodos: Backend; Especialista en ciberseguridad; Arquitecto técnico; Plataforma y operaciones; IA y evaluación; Ingeniero de plataforma y operaciones (DevOps/SRE); Integraciones; Arquitecto de datos e IA (y 55 más)

### 6 · claude/habilidades · Varios · empresa-ia y Habilidades de los agentes

Cohesión 0.09 · 63 nodos: Varios · empresa-ia; Habilidades de los agentes; Jefe comercial; Éxito de cliente; Plan y seguimiento; Director comercial; Especialista en éxito de cliente; Métricas (y 55 más)

### 7 · knowledge/agentes · Director financiero y Experto en asesorías, gestorías y despachos

Cohesión 0.1 · 61 nodos: Director financiero; Experto en asesorías, gestorías y despachos; Administración; Experto en asesorías y despachos; Coordinación sectorial · Seguros; Especialista en contabilidad y facturación; Director financiero (CFO); Agentes de la oficina (y 53 más)

### 8 · precedents/oficina · Propuesta de proceso de referencia: siniestros en corredurías y D-011 · Construir primero, clientes desde el 15/02/2027

Cohesión 0.16 · 58 nodos: Propuesta de proceso de referencia: siniestros en corredurías; D-011 · Construir primero, clientes desde el 15/02/2027; Conversaciones con Coordinación sectorial · Seguros; Guion de validación semanal: apertura de siniestros; Conversaciones con Arquitecto de procesos; Memoria de la oficina; Línea base y fichas de métricas · Atalaya; CCS · Consorcio de Compensación de Seguros: riesgos extraordinarios (y 50 más)

### 9 · knowledge/plantillas · Arquitecto de procesos y Arquitecto de procesos

Cohesión 0.11 · 53 nodos: Arquitecto de procesos; Arquitecto de procesos; INT-ATLAS · Atlas Evolución v1.1 · modelo operativo, procesos y despliegue; G0 (puerta de cliente); G2 (puerta de cliente); L0 (puerta técnica); G1 (puerta de cliente); G6 (puerta de cliente) (y 45 más)

### 10 · processes/catalog · P22 · Gestión de errores y reintentos y P28 · Gestión de incidentes

Cohesión 0.37 · 44 nodos: P22 · Gestión de errores y reintentos; P28 · Gestión de incidentes; P22 · Gestión de errores y reintentos; P33 · Diseño y validación TO-BE; P32 · Descubrimiento de procesos; P12 · Gestión de cambios; P13 · Aprendizaje y actualización de la wiki; P11 · Entrega y cierre (y 36 más)

### 11 · docs/atlas · Guia de Arranque Proyecto v1.4 Diseno Cerrado y Flujo ceo

Cohesión 0.35 · 33 nodos: Guia de Arranque Proyecto v1.4 Diseno Cerrado; Flujo ceo; Ejecucion agentes; Motor conocimiento obsidian; Marco Integral Legal Ciberseguridad IA Espana UE 2026-11-16; Comunicaciones estados; 12 · Ciclo de vida de un proyecto con cliente; Calidad gobierno (y 25 más)

### 12 · claude/habilidades · CEO digital y CEO digital

Cohesión 0.12 · 25 nodos: CEO digital; CEO digital; Calidad y riesgo; Responsable de decisiones y seguimiento; Bibliotecario / responsable de conocimiento; Bibliotecario; Especialista en calidad y riesgos; INT-GUIA · Guía de Arranque v1.4 (diseño cerrado) (y 17 más)

### 13 · claude/habilidades · Legal y privacidad y Responsable de cumplimiento normativo

Cohesión 0.18 · 24 nodos: Legal y privacidad; Responsable de cumplimiento normativo; Especialista legal y privacidad; Propuestas; Cumplimiento normativo; Especialista en propuestas y licitaciones; Responsable de cumplimiento normativo; UE-RIA-OMNIBUS · Reglamento (UE) 2026/1744 (ómnibus digital sobre IA), que modifica el Reglamento (UE) 2024/1689 (y 16 más)

### 14 · precedents/oficina · Acta de protección de la IA y examen de 50 casos y Conversaciones con IA y evaluación

Cohesión 0.23 · 23 nodos: Acta de protección de la IA y examen de 50 casos; L2 (puerta técnica); Conversaciones con IA y evaluación; Reunión: IA y evaluación y Seguridad; 17 · Cerebro, conocimiento y procesos: auditoría e informe; Conversaciones con CEO digital; Conversaciones con Registro de decisiones; Plan de construcción · 18/11/2026 → 12/02/2027 (y 15 más)

### 15 · docs · D-026 · Cada agente sirve a un proceso medido: de 34 se quedan 22 y Fase 1 del mandato de agentes · Informe de cierre

Cohesión 0.27 · 21 nodos: D-026 · Cada agente sirve a un proceso medido: de 34 se quedan 22; Fase 1 del mandato de agentes · Informe de cierre; Varios — repositorio maestro; Inventario documental; Fase 1 · Mejoras y examen a ciegas de los puestos; D-047 · Umbrales iniciales para todas las métricas de los puestos; Fase 1 del mandato de agentes · Lista de trabajo; D-045 · Mandato de agentes en cinco fases (y 13 más)

### 16 · claude/habilidades · Diseño y experiencia y Diseñador de producto y experiencia (UX)

Cohesión 0.26 · 12 nodos: Diseño y experiencia; Diseñador de producto y experiencia (UX); LEY-ACCESIBILIDAD-11-2023 · Ley 11/2023 (accesibilidad de productos y servicios, transpone la Directiva (UE) 2019/882); Diseñador de producto y experiencia (UX); NNG-HEURISTICAS · 10 heurísticas de usabilidad (Jakob Nielsen); W3C-WCAG22 · Web Content Accessibility Guidelines (WCAG) 2.2; Flujo y pantallas de una tarea; Prueba de usabilidad (y 4 más)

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

- **¿Por qué «Registro de fuentes» conecta la comunidad 2 con las comunidades 1, 3, 4, 5?**
  _Intermediación alta (0.129): es un puente entre temas._
- **¿Por qué «Trabajo nocturno de Claude» conecta la comunidad 1 con las comunidades 2, 3, 4, 5?**
  _Intermediación alta (0.078): es un puente entre temas._
- **¿Por qué «Registro de decisiones» conecta la comunidad 1 con las comunidades 2, 3, 4, 5?**
  _Intermediación alta (0.058): es un puente entre temas._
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
