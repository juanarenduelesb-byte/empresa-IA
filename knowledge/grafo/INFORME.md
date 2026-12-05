<!-- Generado por tools/brain_build.py (tools/grafo.py). No editar a mano. -->
# Informe del grafo de conocimiento

Cómo está conectado el cerebro de Varios: qué sostiene todo, qué temas forman grupos, qué conecta temas distintos, qué falta y qué preguntas conviene hacerse. Se regenera con el cerebro (D-018); no forma parte del grafo.

## Resumen

- 6128 nodos: seccion 5282, documento 456, fuente 153, habilidad 65, decision 47, proceso 38, especialista 34, agente 34, puerta 12, departamento 7.
- 9514 relaciones: 61 % EXTRACTADAS (escritas en la fuente), 36 % INFERIDAS (temas compartidos, con puntuación) y 233 AMBIGUAS (para revisar).
- 15 comunidades de temas.

## Nodos centrales

Lo que más cosas conecta. Si cambia, cambia mucho.

1. **Registro de fuentes** (`knowledge/fuentes/registro.md`) · 263 conexiones
2. **Trabajo nocturno de Claude** (`docs/21-trabajo-nocturno.md`) · 191 conexiones
3. **Registro de decisiones** (`DECISIONS.md`) · 184 conexiones
4. **Índice del conocimiento de Varios** (`knowledge/INDEX.md`) · 125 conexiones
5. **Fase 1 del mandato de agentes · Informe de cierre** (`docs/34-fase1-informe.md`) · 96 conexiones
6. **Guia de Arranque Proyecto v1.4 Diseno Cerrado** (`docs/fuentes/Guia_de_Arranque_Proyecto_v1.4_Diseno_Cerrado.md`) · 89 conexiones
7. **Catálogo de procesos P01–P38** (`processes/catalog/README.md`) · 85 conexiones
8. **Estudios** (`knowledge/estudios/README.md`) · 81 conexiones
9. **L2 (puerta técnica)** · 78 conexiones
10. **Varios · empresa-ia** (`CLAUDE.md`) · 72 conexiones
11. **P22 · Gestión de errores y reintentos** · 70 conexiones
12. **Habilidades de los agentes** (`claude/habilidades/README.md`) · 70 conexiones

## Puentes entre temas

Nodos por los que pasa el camino entre comunidades distintas (intermediación).

- **Registro de fuentes** · intermediación 0.133 · une la comunidad 2 con 0, 1, 3, 4, 5, 6
- **Trabajo nocturno de Claude** · intermediación 0.064 · une la comunidad 0 con 2, 3, 4, 5, 6, 7
- **Registro de decisiones** · intermediación 0.058 · une la comunidad 0 con 1, 2, 3, 4, 5, 6
- **Habilidades de los agentes** · intermediación 0.039 · une la comunidad 5 con 0, 1, 3, 4, 6, 7
- **L2 (puerta técnica)** · intermediación 0.017 · une la comunidad 14 con 0, 1, 2, 3, 4, 5
- **Índice del conocimiento de Varios** · intermediación 0.015 · une la comunidad 10 con 0, 1, 2, 3, 4, 5
- **Fase 1 del mandato de agentes · Informe de cierre** · intermediación 0.014 · une la comunidad 6 con 0, 2, 3, 4, 5, 7
- **Estudios** · intermediación 0.013 · une la comunidad 6 con 0, 2, 3, 4, 5, 7
- **Guia de Arranque Proyecto v1.4 Diseno Cerrado** · intermediación 0.013 · une la comunidad 11 con 0, 3, 4, 5, 6, 8
- **D-011 · Construir primero, clientes desde el 15/02/2027** · intermediación 0.012 · une la comunidad 7 con 0, 2, 3, 5, 6, 8

## Conexiones sorprendentes

Secciones de carpetas y comunidades distintas que tratan lo mismo y no se enlazan. Relación INFERIDA: compruébala.

- `DECISIONS.md` › D-005 — Aislamiento multi-cliente  ↔  `docs/06-seguridad-y-gobierno.md` › Multi-tenancy  [INFERIDA 0.85]
- `claude/habilidades/business-case.md` › Pasos  ↔  `knowledge/agentes/prop.md` › Caso de negocio resumido  [INFERIDA 0.85]
- `docs/26-web-clientes.md` › 4. Requisitos legales de la web  ↔  `knowledge/fuentes/registro.md` › LSSI-34-2002  [INFERIDA 0.85]
- `docs/28-auditoria-agentes.md` › Criterio  ↔  `knowledge/fuentes/registro.md` › ANTHROPIC-AGENTES  [INFERIDA 0.85]
- `docs/29-autonomia.md` › Niveles  ↔  `knowledge/fuentes/registro.md` › KNIGHT-NIVELES-AUTONOMIA  [INFERIDA 0.85]
- `claude/habilidades/business-case.md` › Pasos  ↔  `knowledge/agentes/kpi.md` › Hoja de caso de negocio  [INFERIDA 0.75]
- `claude/habilidades/casos-sinteticos.md` › Pasos  ↔  `precedents/oficina/encargos/2026-11/2026-11-17-examen-de-25-casos-ficticios-para-atalaya-qq164.md` › Contrato de tarea del CEO  [INFERIDA 0.75]
- `docs/fuentes/Guia_de_Arranque_Proyecto_v1.4_Diseno_Cerrado.md` › 5. Motor de conocimiento: RAW · WIKI · SCHEMA  ↔  `knowledge/direccion/bibliotecario.md` › Fundamentos y terminología  [INFERIDA 0.75]
- `docs/fuentes/Guia_de_Arranque_Proyecto_v1.4_Diseno_Cerrado.md` › ANEXO · PROCESOS QUE DEBEN EXISTIR  ↔  `processes/diagrams/dependencias.md` › Dependencias entre procesos  [INFERIDA 0.75]
- `docs/fuentes/Guia_de_Arranque_Proyecto_v1.4_Diseno_Cerrado.md` › 4.1 Reintentos y operaciones duplicadas  ↔  `processes/catalog/P22-gestion-de-errores-y-reintentos.md` › 4. Actividades y tareas  [INFERIDA 0.75]

## Comunidades

### 0 · servicios/clinicas-y-centros · Trabajo nocturno de Claude y Registro de decisiones

Cohesión 0.09 · 101 nodos: Trabajo nocturno de Claude; Registro de decisiones; Programa de Clínicas y centros; Base de datos (D-023, propuesta); Informe de la mañana · 29/11/2026; Informe de la mañana · 28/11/2026; Informe de la mañana · 27/11/2026; Informe de la mañana · 05/12/2026 (y 93 más)

### 1 · claude/habilidades · Legal y privacidad y Diseño y experiencia

Cohesión 0.06 · 98 nodos: Legal y privacidad; Diseño y experiencia; Diseñador de producto y experiencia (UX); Arquitecto de procesos; Jefe comercial; Director financiero; IA y evaluación; Seguridad (y 90 más)

### 2 · knowledge/sectores · Registro de fuentes y Coordinación sectorial y seguros

Cohesión 0.07 · 86 nodos: Registro de fuentes; Coordinación sectorial y seguros; Experto en sanidad privada; Experto en servicios financieros no bancarios; Experto en logística y transporte; Catálogo de excepciones al abrir un siniestro; Normas para abrir un siniestro en una correduría; Experto en industria manufacturera (y 78 más)

### 3 · docs · Auditoría de agentes y habilidades frente a los procesos (M-040) y Dependencias entre procesos

Cohesión 0.17 · 67 nodos: Auditoría de agentes y habilidades frente a los procesos (M-040); Dependencias entre procesos; Mapa de autonomía por proceso, A0–A4 (M-045); P32 · Descubrimiento de procesos; Procesos y estados; P02 · Clasificación y triaje; P31 · Calificación de oportunidad; P38 · Gestión de despliegue por cliente (y 59 más)

### 4 · knowledge/agentes · Director financiero y Experto en asesorías, gestorías y despachos

Cohesión 0.1 · 61 nodos: Director financiero; Experto en asesorías, gestorías y despachos; Experto en asesorías y despachos; Administración; P29 · Gestión de costes y capacidad; Especialista en contabilidad y facturación; Coordinación sectorial · Seguros; Director financiero (CFO) (y 53 más)

### 5 · claude/habilidades · Varios · empresa-ia y Habilidades de los agentes

Cohesión 0.09 · 61 nodos: Varios · empresa-ia; Habilidades de los agentes; Jefe comercial; Éxito de cliente; Plan y seguimiento; Propuestas; Director comercial; Especialista en éxito de cliente (y 53 más)

### 6 · docs · D-026 · Cada agente sirve a un proceso medido: de 34 se quedan 22 y Fase 1 del mandato de agentes · Informe de cierre

Cohesión 0.11 · 59 nodos: D-026 · Cada agente sirve a un proceso medido: de 34 se quedan 22; Fase 1 del mandato de agentes · Informe de cierre; Estudios; Varios — repositorio maestro; Inventario documental; Fase 1 · Mejoras y examen a ciegas de los puestos; D-047 · Umbrales iniciales para todas las métricas de los puestos; Fase 1 del mandato de agentes · Lista de trabajo (y 51 más)

### 7 · precedents/oficina · Propuesta de proceso de referencia: siniestros en corredurías y Conversaciones con Coordinación sectorial · Seguros

Cohesión 0.16 · 58 nodos: Propuesta de proceso de referencia: siniestros en corredurías; Conversaciones con Coordinación sectorial · Seguros; D-011 · Construir primero, clientes desde el 15/02/2027; Conversaciones con Arquitecto de procesos; Guion de validación semanal: apertura de siniestros; Memoria de la oficina; Línea base y fichas de métricas · Atalaya; CCS · Consorcio de Compensación de Seguros: riesgos extraordinarios (y 50 más)

### 8 · knowledge/plantillas · Arquitecto de procesos y Arquitecto de procesos

Cohesión 0.1 · 56 nodos: Arquitecto de procesos; Arquitecto de procesos; Bibliotecario; Bibliotecario / responsable de conocimiento; INT-ATLAS · Atlas Evolución v1.1 · modelo operativo, procesos y despliegue; G0 (puerta de cliente); L0 (puerta técnica); Responsable de implantación de clientes (y 48 más)

### 9 · claude/habilidades · Backend y Especialista en ciberseguridad

Cohesión 0.1 · 52 nodos: Backend; Especialista en ciberseguridad; Arquitecto técnico; Plataforma y operaciones; IA y evaluación; Ingeniero de plataforma y operaciones (DevOps/SRE); Integraciones; Arquitecto de datos e IA (y 44 más)

### 10 · processes/catalog · Índice del conocimiento de Varios y P22 · Gestión de errores y reintentos

Cohesión 0.39 · 47 nodos: Índice del conocimiento de Varios; P22 · Gestión de errores y reintentos; Catálogo de procesos P01–P38; P28 · Gestión de incidentes; P22 · Gestión de errores y reintentos; P33 · Diseño y validación TO-BE; P32 · Descubrimiento de procesos; P12 · Gestión de cambios (y 39 más)

### 11 · docs/atlas · Guia de Arranque Proyecto v1.4 Diseno Cerrado y Flujo ceo

Cohesión 0.38 · 31 nodos: Guia de Arranque Proyecto v1.4 Diseno Cerrado; Flujo ceo; Ejecucion agentes; Motor conocimiento obsidian; Marco Integral Legal Ciberseguridad IA Espana UE 2026-11-16; 12 · Ciclo de vida de un proyecto con cliente; Calidad gobierno; Comunicaciones estados (y 23 más)

### 12 · claude/habilidades · Legal y privacidad y Responsable de cumplimiento normativo

Cohesión 0.16 · 27 nodos: Legal y privacidad; Responsable de cumplimiento normativo; Especialista legal y privacidad; P27 · Gestión de proveedores y dependencias; Proveedores; Especialista en costes y proveedores; Cumplimiento normativo; Responsable de cumplimiento normativo (y 19 más)

### 13 · claude/habilidades · CEO digital y CEO digital

Cohesión 0.16 · 20 nodos: CEO digital; CEO digital; Calidad y riesgo; Responsable de decisiones y seguimiento; Especialista en calidad y riesgos; INT-GUIA · Guía de Arranque v1.4 (diseño cerrado); P09 · Control de calidad; D-006 · Primer proceso piloto (y 12 más)

### 14 · precedents/oficina · Acta de protección de la IA y examen de 50 casos y Conversaciones con IA y evaluación

Cohesión 0.27 · 20 nodos: Acta de protección de la IA y examen de 50 casos; L2 (puerta técnica); Conversaciones con IA y evaluación; Reunión: IA y evaluación y Seguridad; Conversaciones con CEO digital; Conversaciones con Registro de decisiones; Conversaciones con Plan y seguimiento; Conversaciones con Bibliotecario (y 12 más)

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

- **¿Por qué «Registro de fuentes» conecta la comunidad 2 con las comunidades 0, 1, 3, 4?**
  _Intermediación alta (0.133): es un puente entre temas._
- **¿Por qué «Trabajo nocturno de Claude» conecta la comunidad 0 con las comunidades 2, 3, 4, 5?**
  _Intermediación alta (0.064): es un puente entre temas._
- **¿Por qué «Registro de decisiones» conecta la comunidad 0 con las comunidades 1, 2, 3, 4?**
  _Intermediación alta (0.058): es un puente entre temas._
- **¿Se aprueba D-027 · Cada proceso tiene un nivel de autonomía A0–A4 con techo y criterio? Sigue en propuesta y la citan 27 secciones.**
  _Una decisión en propuesta que ya sostiene mucho contenido._
- **¿Se aprueba D-033 · Identidad: Keycloak autoalojado para el piloto; los roles siguen en la base de Varios? Sigue en propuesta y la citan 27 secciones.**
  _Una decisión en propuesta que ya sostiene mucho contenido._
- **¿Se aprueba D-019 · Calidad exigente, todo pasa por un socio y cada rechazo se rehace aprendiendo? Sigue en propuesta y la citan 25 secciones.**
  _Una decisión en propuesta que ya sostiene mucho contenido._
- **¿Deberían enlazarse «DECISIONS.md» y «docs/06-seguridad-y-gobierno.md»?**
  _Tratan lo mismo (relación INFERIDA 0.85) pero no se citan._
- **¿Deberían enlazarse «claude/habilidades/business-case.md» y «knowledge/agentes/prop.md»?**
  _Tratan lo mismo (relación INFERIDA 0.85) pero no se citan._
- **¿Siguen vigentes D-008? Ningún documento las cita.**
  _Decisiones que nadie menciona._
- **¿Qué es D-044? Se menciona 2 veces pero no existe en el registro.**
  _Referencia rota._

## Cómo usarlo

- En la oficina, cada agente recibe las secciones que encajan con su encargo **y lo conectado a ellas** (decisiones, procesos, fuentes y secciones relacionadas), con la etiqueta de confianza de cada relación.
- En local: `python3 tools/grafo.py consulta "pregunta"`, `camino "A" "B"` y `explica "X"`.
- Las relaciones INFERIDAS son pistas, no hechos: si una es buena, conviértela en un enlace en el documento y pasará a EXTRACTADA.
