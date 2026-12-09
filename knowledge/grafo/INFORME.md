<!-- Generado por tools/brain_build.py (tools/grafo.py). No editar a mano. -->
# Informe del grafo de conocimiento

Cómo está conectado el cerebro de Varios: qué sostiene todo, qué temas forman grupos, qué conecta temas distintos, qué falta y qué preguntas conviene hacerse. Se regenera con el cerebro (D-018); no forma parte del grafo.

## Resumen

- 6256 nodos: seccion 5397, documento 466, fuente 153, habilidad 65, decision 50, proceso 38, especialista 34, agente 34, puerta 12, departamento 7.
- 9804 relaciones: 60 % EXTRACTADAS (escritas en la fuente), 37 % INFERIDAS (temas compartidos, con puntuación) y 239 AMBIGUAS (para revisar).
- 16 comunidades de temas.

## Nodos centrales

Lo que más cosas conecta. Si cambia, cambia mucho.

1. **Registro de fuentes** (`knowledge/fuentes/registro.md`) · 265 conexiones
2. **Trabajo nocturno de Claude** (`docs/21-trabajo-nocturno.md`) · 205 conexiones
3. **Registro de decisiones** (`DECISIONS.md`) · 191 conexiones
4. **Índice del conocimiento de Varios** (`knowledge/INDEX.md`) · 125 conexiones
5. **Fase 1 del mandato de agentes · Informe de cierre** (`docs/34-fase1-informe.md`) · 98 conexiones
6. **Guia de Arranque Proyecto v1.4 Diseno Cerrado** (`docs/fuentes/Guia_de_Arranque_Proyecto_v1.4_Diseno_Cerrado.md`) · 89 conexiones
7. **Catálogo de procesos P01–P38** (`processes/catalog/README.md`) · 85 conexiones
8. **Estudios** (`knowledge/estudios/README.md`) · 83 conexiones
9. **L2 (puerta técnica)** · 78 conexiones
10. **Varios · empresa-ia** (`CLAUDE.md`) · 72 conexiones
11. **P22 · Gestión de errores y reintentos** · 70 conexiones
12. **Habilidades de los agentes** (`claude/habilidades/README.md`) · 70 conexiones

## Puentes entre temas

Nodos por los que pasa el camino entre comunidades distintas (intermediación).

- **Registro de fuentes** · intermediación 0.13 · une la comunidad 2 con 0, 1, 3, 4, 5, 6
- **Trabajo nocturno de Claude** · intermediación 0.069 · une la comunidad 1 con 2, 3, 4, 5, 6, 7
- **Registro de decisiones** · intermediación 0.06 · une la comunidad 1 con 0, 2, 3, 4, 5, 6
- **Habilidades de los agentes** · intermediación 0.039 · une la comunidad 4 con 0, 1, 3, 5, 6, 7
- **Guia de Arranque Proyecto v1.4 Diseno Cerrado** · intermediación 0.015 · une la comunidad 10 con 1, 2, 3, 4, 5, 8
- **L2 (puerta técnica)** · intermediación 0.015 · une la comunidad 13 con 0, 1, 2, 3, 4, 5
- **Fase 1 del mandato de agentes · Informe de cierre** · intermediación 0.014 · une la comunidad 11 con 1, 2, 3, 4, 5, 6
- **Índice del conocimiento de Varios** · intermediación 0.014 · une la comunidad 9 con 0, 1, 2, 3, 4, 5
- **Estudios** · intermediación 0.013 · une la comunidad 6 con 1, 2, 3, 4, 5, 7
- **D-011 · Construir primero, clientes desde el 15/02/2027** · intermediación 0.011 · une la comunidad 7 con 1, 2, 3, 4, 6, 9

## Conexiones sorprendentes

Secciones de carpetas y comunidades distintas que tratan lo mismo y no se enlazan. Relación INFERIDA: compruébala.

- `DECISIONS.md` › D-005 — Aislamiento multi-cliente  ↔  `docs/06-seguridad-y-gobierno.md` › Multi-tenancy  [INFERIDA 0.85]
- `claude/habilidades/business-case.md` › Pasos  ↔  `knowledge/agentes/prop.md` › Caso de negocio resumido  [INFERIDA 0.85]
- `governance/legal/borradores/06-politica-uso-ia.md` › 8. Alfabetización en IA (art. 4)  ↔  `knowledge/fuentes/registro.md` › RIA-ART4-ALFABETIZACION  [INFERIDA 0.85]
- `knowledge/plantillas/entregables/02-informe-diagnostico.md` › 3.5 Riesgo  ↔  `processes/templates/proceso-cliente.md` › 4. Riesgo  [INFERIDA 0.85]
- `DECISIONS.md` › D-043 — Envío real de los avisos por correo con el servidor del propio centro  ↔  `servicios/clinicas-y-centros/programa/README.md` › Envío real de correo (C4, 05/12)  [INFERIDA 0.85]
- `docs/21-trabajo-nocturno.md` › Registro  ↔  `servicios/clinicas-y-centros/programa/README.md` › Qué hay  [INFERIDA 0.85]
- `docs/21-trabajo-nocturno.md` › Registro  ↔  `servicios/clinicas-y-centros/programa/README.md` › Facturación (C5)  [INFERIDA 0.85]
- `docs/21-trabajo-nocturno.md` › Registro  ↔  `servicios/clinicas-y-centros/programa/README.md` › Avisos, correo, comisiones y fórmulas (B3, Peluquería terminada)  [INFERIDA 0.85]
- `docs/21-trabajo-nocturno.md` › Registro  ↔  `servicios/clinicas-y-centros/programa/README.md` › Estética terminada (B4)  [INFERIDA 0.85]
- `docs/21-trabajo-nocturno.md` › Registro  ↔  `servicios/clinicas-y-centros/programa/README.md` › Estética terminada (B4)  [INFERIDA 0.85]

## Comunidades

### 0 · claude/habilidades · Legal y privacidad y Diseño y experiencia

Cohesión 0.06 · 104 nodos: Legal y privacidad; Diseño y experiencia; Diseñador de producto y experiencia (UX); Arquitecto de procesos; Jefe comercial; Director financiero; IA y evaluación; Seguridad (y 96 más)

### 1 · docs · Trabajo nocturno de Claude y Registro de decisiones

Cohesión 0.08 · 92 nodos: Trabajo nocturno de Claude; Registro de decisiones; Base de datos (D-023, propuesta); Informe de la mañana · 29/11/2026; Informe de la mañana · 28/11/2026; Informe de la mañana · 27/11/2026; Identidad y roles: opciones para los socios y, más adelante, los clientes (S3a); Plan maestro: la empresa completa, sin que se escape nada (y 84 más)

### 2 · knowledge/sectores · Registro de fuentes y Coordinación sectorial y seguros

Cohesión 0.07 · 89 nodos: Registro de fuentes; Coordinación sectorial y seguros; Experto en sanidad privada; Experto en servicios financieros no bancarios; Catálogo de excepciones al abrir un siniestro; Experto en logística y transporte; Normas para abrir un siniestro en una correduría; Experto en industria manufacturera (y 81 más)

### 3 · docs · Auditoría de agentes y habilidades frente a los procesos (M-040) y Dependencias entre procesos

Cohesión 0.15 · 74 nodos: Auditoría de agentes y habilidades frente a los procesos (M-040); Dependencias entre procesos; Mapa de autonomía por proceso, A0–A4 (M-045); P32 · Descubrimiento de procesos; Procesos y estados; P02 · Clasificación y triaje; P31 · Calificación de oportunidad; P38 · Gestión de despliegue por cliente (y 66 más)

### 4 · claude/habilidades · Habilidades de los agentes y Jefe comercial

Cohesión 0.07 · 73 nodos: Habilidades de los agentes; Jefe comercial; Arquitecto de procesos; Éxito de cliente; Plan y seguimiento; Director comercial; Bibliotecario / responsable de conocimiento; INT-ATLAS · Atlas Evolución v1.1 · modelo operativo, procesos y despliegue (y 65 más)

### 5 · knowledge/agentes · Director financiero y Experto en asesorías, gestorías y despachos

Cohesión 0.09 · 71 nodos: Director financiero; Experto en asesorías, gestorías y despachos; Experto en asesorías y despachos; Administración; P29 · Gestión de costes y capacidad; Especialista en contabilidad y facturación; Coordinación sectorial · Seguros; Director financiero (CFO) (y 63 más)

### 6 · servicios/clinicas-y-centros · Programa de Clínicas y centros y Lista de terminado: Clínicas y centros

Cohesión 0.17 · 62 nodos: Programa de Clínicas y centros; Lista de terminado: Clínicas y centros; Informe de la mañana · 05/12/2026; Informe de la mañana · 04/12/2026; Informe de la mañana · 07/12/2026; Informe de la mañana · 03/12/2026; Estudios; Plan de noches: los 17 programas del catálogo, familia a familia (y 54 más)

### 7 · precedents/oficina · Propuesta de proceso de referencia: siniestros en corredurías y Conversaciones con Coordinación sectorial · Seguros

Cohesión 0.16 · 58 nodos: Propuesta de proceso de referencia: siniestros en corredurías; Conversaciones con Coordinación sectorial · Seguros; D-011 · Construir primero, clientes desde el 15/02/2027; Conversaciones con Arquitecto de procesos; Guion de validación semanal: apertura de siniestros; Memoria de la oficina; Línea base y fichas de métricas · Atalaya; CCS · Consorcio de Compensación de Seguros: riesgos extraordinarios (y 50 más)

### 8 · claude/habilidades · Backend y Especialista en ciberseguridad

Cohesión 0.11 · 49 nodos: Backend; Especialista en ciberseguridad; Arquitecto técnico; Plataforma y operaciones; IA y evaluación; Ingeniero de plataforma y operaciones (DevOps/SRE); Integraciones; Arquitecto de datos e IA (y 41 más)

### 9 · processes/catalog · Índice del conocimiento de Varios y P22 · Gestión de errores y reintentos

Cohesión 0.4 · 46 nodos: Índice del conocimiento de Varios; P22 · Gestión de errores y reintentos; Catálogo de procesos P01–P38; P28 · Gestión de incidentes; P22 · Gestión de errores y reintentos; P33 · Diseño y validación TO-BE; P32 · Descubrimiento de procesos; P12 · Gestión de cambios (y 38 más)

### 10 · docs/atlas · Guia de Arranque Proyecto v1.4 Diseno Cerrado y Flujo ceo

Cohesión 0.35 · 33 nodos: Guia de Arranque Proyecto v1.4 Diseno Cerrado; Flujo ceo; Ejecucion agentes; Motor conocimiento obsidian; 12 · Ciclo de vida de un proyecto con cliente; Marco Integral Legal Ciberseguridad IA Espana UE 2026-11-16; Calidad gobierno; Comunicaciones estados (y 25 más)

### 11 · docs · D-026 · Cada agente sirve a un proceso medido: de 34 se quedan 22 y Fase 1 del mandato de agentes · Informe de cierre

Cohesión 0.17 · 31 nodos: D-026 · Cada agente sirve a un proceso medido: de 34 se quedan 22; Fase 1 del mandato de agentes · Informe de cierre; CEO digital; CEO digital; Varios — repositorio maestro; Inventario documental; Responsable de decisiones y seguimiento; Fase 1 · Mejoras y examen a ciegas de los puestos (y 23 más)

### 12 · claude/habilidades · Legal y privacidad y Responsable de cumplimiento normativo

Cohesión 0.18 · 24 nodos: Legal y privacidad; Responsable de cumplimiento normativo; Especialista legal y privacidad; Propuestas; Cumplimiento normativo; Especialista en propuestas y licitaciones; Responsable de cumplimiento normativo; UE-RIA-OMNIBUS · Reglamento (UE) 2026/1744 (ómnibus digital sobre IA), que modifica el Reglamento (UE) 2024/1689 (y 16 más)

### 13 · precedents/oficina · Acta de protección de la IA y examen de 50 casos y Conversaciones con IA y evaluación

Cohesión 0.29 · 19 nodos: Acta de protección de la IA y examen de 50 casos; L2 (puerta técnica); Conversaciones con IA y evaluación; Reunión: IA y evaluación y Seguridad; Conversaciones con CEO digital; Conversaciones con Registro de decisiones; Conversaciones con Plan y seguimiento; Plan de construcción · 18/11/2026 → 12/02/2027 (y 11 más)

### 14 · knowledge/plantillas · Calidad y riesgo y Plantillas de entregables al cliente (E1)

Cohesión 0.3 · 19 nodos: Calidad y riesgo; L0 (puerta técnica); Plantillas de entregables al cliente (E1); Rúbrica de calidad de entregables y listas de comprobación (C3); Propuesta de diagnóstico · Atalaya Correduría de Seguros (FICTICIA); Propuesta de diagnóstico · [Cliente]; Informe de diagnóstico · [Cliente] · [Proceso]; Plan de piloto · [Cliente] · [Proceso] (y 11 más)

### 15 · docs · Varios · empresa-ia y Manifiesto

Cohesión 0.29 · 13 nodos: Varios · empresa-ia; Manifiesto; Negocio; Mapa de la web de Varios (W1); Web para clientes: estudio de referencias, estructura y textos (F2); Inventario de la web interna (site/) frente a la web para clientes (N5); Web de Varios (en construcción); Marca de la web de Varios (W1) (y 5 más)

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
  - `docs/34-fase1-informe.md` → `docs/fuentes/sepa/README.md`
  - `docs/34-fase1-informe.md` → `docs/informes/README.md`
  - `docs/34-fase1-informe.md` → `governance/README.md`
  - `docs/34-fase1-informe.md` → `governance/legal/borradores/README.md`
  - `docs/34-fase1-informe.md` → `governance/socios/README.md`
  - `docs/34-fase1-informe.md` → `integrations/README.md`

## Preguntas sugeridas

_Preguntas que este grafo ayuda a responder o que conviene decidir:_

- **¿Por qué «Registro de fuentes» conecta la comunidad 2 con las comunidades 0, 1, 3, 4?**
  _Intermediación alta (0.13): es un puente entre temas._
- **¿Por qué «Trabajo nocturno de Claude» conecta la comunidad 1 con las comunidades 2, 3, 4, 5?**
  _Intermediación alta (0.069): es un puente entre temas._
- **¿Por qué «Registro de decisiones» conecta la comunidad 1 con las comunidades 0, 2, 3, 4?**
  _Intermediación alta (0.06): es un puente entre temas._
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
- **¿Qué es D-044? Se menciona 2 veces pero no existe en el registro.**
  _Referencia rota._

## Cómo usarlo

- En la oficina, cada agente recibe las secciones que encajan con su encargo **y lo conectado a ellas** (decisiones, procesos, fuentes y secciones relacionadas), con la etiqueta de confianza de cada relación.
- En local: `python3 tools/grafo.py consulta "pregunta"`, `camino "A" "B"` y `explica "X"`.
- Las relaciones INFERIDAS son pistas, no hechos: si una es buena, conviértela en un enlace en el documento y pasará a EXTRACTADA.
