<!-- Generado por tools/brain_build.py (tools/grafo.py). No editar a mano. -->
# Informe del grafo de conocimiento

Cómo está conectado el cerebro de Varios: qué sostiene todo, qué temas forman grupos, qué conecta temas distintos, qué falta y qué preguntas conviene hacerse. Se regenera con el cerebro (D-018); no forma parte del grafo.

## Resumen

- 5932 nodos: seccion 5095, documento 452, fuente 153, habilidad 65, decision 42, proceso 38, especialista 34, agente 34, puerta 12, departamento 7.
- 8986 relaciones: 62 % EXTRACTADAS (escritas en la fuente), 36 % INFERIDAS (temas compartidos, con puntuación) y 155 AMBIGUAS (para revisar).
- 15 comunidades de temas.

## Nodos centrales

Lo que más cosas conecta. Si cambia, cambia mucho.

1. **Registro de fuentes** (`knowledge/fuentes/registro.md`) · 264 conexiones
2. **Trabajo nocturno de Claude** (`docs/21-trabajo-nocturno.md`) · 187 conexiones
3. **Registro de decisiones** (`DECISIONS.md`) · 172 conexiones
4. **Índice del conocimiento de Varios** (`knowledge/INDEX.md`) · 125 conexiones
5. **Guia de Arranque Proyecto v1.4 Diseno Cerrado** (`docs/fuentes/Guia_de_Arranque_Proyecto_v1.4_Diseno_Cerrado.md`) · 88 conexiones
6. **Catálogo de procesos P01–P38** (`processes/catalog/README.md`) · 84 conexiones
7. **Estudios** (`knowledge/estudios/README.md`) · 80 conexiones
8. **L2 (puerta técnica)** · 76 conexiones
9. **Varios · empresa-ia** (`CLAUDE.md`) · 71 conexiones
10. **P22 · Gestión de errores y reintentos** · 70 conexiones
11. **Habilidades de los agentes** (`claude/habilidades/README.md`) · 69 conexiones
12. **Mapa de autonomía por proceso, A0–A4 (M-045)** (`docs/29-autonomia.md`) · 67 conexiones

## Puentes entre temas

Nodos por los que pasa el camino entre comunidades distintas (intermediación).

- **Registro de fuentes** · intermediación 0.137 · une la comunidad 0 con 2, 3, 4, 5, 6, 7
- **Trabajo nocturno de Claude** · intermediación 0.07 · une la comunidad 2 con 0, 3, 4, 5, 6, 7
- **Registro de decisiones** · intermediación 0.053 · une la comunidad 2 con 0, 3, 4, 5, 6, 7
- **Habilidades de los agentes** · intermediación 0.04 · une la comunidad 3 con 1, 2, 4, 5, 6, 7
- **Estudios** · intermediación 0.018 · une la comunidad 8 con 0, 2, 3, 4, 5, 6
- **L2 (puerta técnica)** · intermediación 0.018 · une la comunidad 12 con 0, 2, 3, 4, 5, 6
- **Índice del conocimiento de Varios** · intermediación 0.016 · une la comunidad 10 con 0, 2, 3, 4, 5, 6
- **Guia de Arranque Proyecto v1.4 Diseno Cerrado** · intermediación 0.015 · une la comunidad 11 con 0, 2, 3, 4, 5, 7
- **D-011 · Construir primero, clientes desde el 15/02/2027** · intermediación 0.011 · une la comunidad 6 con 0, 2, 4, 5, 7, 8
- **Plataforma y operaciones** · intermediación 0.009 · une la comunidad 7 con 0, 1, 2, 3, 4, 5

## Conexiones sorprendentes

Secciones de carpetas y comunidades distintas que tratan lo mismo y no se enlazan. Relación INFERIDA: compruébala.

- `DECISIONS.md` › D-005 — Aislamiento multi-cliente  ↔  `docs/06-seguridad-y-gobierno.md` › Multi-tenancy  [INFERIDA 0.85]
- `docs/21-trabajo-nocturno.md` › Registro  ↔  `servicios/clinicas-y-centros/programa/README.md` › Qué hay  [INFERIDA 0.85]
- `docs/21-trabajo-nocturno.md` › Registro  ↔  `servicios/clinicas-y-centros/programa/README.md` › Módulos de Peluquería y Estética (C3)  [INFERIDA 0.85]
- `docs/21-trabajo-nocturno.md` › Registro  ↔  `servicios/clinicas-y-centros/programa/README.md` › Facturación (C5)  [INFERIDA 0.85]
- `docs/21-trabajo-nocturno.md` › Registro  ↔  `servicios/clinicas-y-centros/TERMINADO.md` › Común a los ocho  [INFERIDA 0.85]
- `docs/21-trabajo-nocturno.md` › Registro  ↔  `servicios/clinicas-y-centros/programa/README.md` › Avisos, correo, comisiones y fórmulas (B3, Peluquería terminada)  [INFERIDA 0.85]
- `docs/21-trabajo-nocturno.md` › Registro  ↔  `servicios/clinicas-y-centros/programa/README.md` › Estética terminada (B4)  [INFERIDA 0.85]
- `docs/21-trabajo-nocturno.md` › Registro  ↔  `servicios/clinicas-y-centros/programa/README.md` › Estética terminada (B4)  [INFERIDA 0.85]
- `docs/26-web-clientes.md` › 4. Requisitos legales de la web  ↔  `knowledge/fuentes/registro.md` › LSSI-34-2002  [INFERIDA 0.85]
- `docs/28-auditoria-agentes.md` › Criterio  ↔  `knowledge/fuentes/registro.md` › ANTHROPIC-AGENTES  [INFERIDA 0.85]

## Comunidades

### 0 · knowledge/sectores · Registro de fuentes y Coordinación sectorial y seguros

Cohesión 0.07 · 103 nodos: Registro de fuentes; Coordinación sectorial y seguros; Experto en sanidad privada; Especialista en ciberseguridad; Responsable de cumplimiento normativo; Experto en servicios financieros no bancarios; Especialista legal y privacidad; Catálogo de excepciones al abrir un siniestro (y 95 más)

### 1 · claude/habilidades · Legal y privacidad y Arquitecto de procesos

Cohesión 0.06 · 98 nodos: Legal y privacidad; Arquitecto de procesos; Jefe comercial; Director financiero; IA y evaluación; Seguridad; Arquitecto técnico; Plan y seguimiento (y 90 más)

### 2 · docs · Trabajo nocturno de Claude y Registro de decisiones

Cohesión 0.09 · 78 nodos: Trabajo nocturno de Claude; Registro de decisiones; Base de datos (D-023, propuesta); Informe de la mañana · 29/11/2026; Informe de la mañana · 28/11/2026; Informe de la mañana · 27/11/2026; Identidad y roles: opciones para los socios y, más adelante, los clientes (S3a); Plan maestro: la empresa completa, sin que se escape nada (y 70 más)

### 3 · claude/habilidades · Habilidades de los agentes y Experto en asesorías, gestorías y despachos

Cohesión 0.09 · 76 nodos: Habilidades de los agentes; Experto en asesorías, gestorías y despachos; Administración; Experto en asesorías y despachos; Especialista en contabilidad y facturación; Director financiero (CFO); Agentes de la oficina; Especialista administrativo (y 68 más)

### 4 · processes/runbooks · Auditoría de agentes y habilidades frente a los procesos (M-040) y Dependencias entre procesos

Cohesión 0.16 · 73 nodos: Auditoría de agentes y habilidades frente a los procesos (M-040); Dependencias entre procesos; Mapa de autonomía por proceso, A0–A4 (M-045); P32 · Descubrimiento de procesos; Procesos y estados; P38 · Gestión de despliegue por cliente; P02 · Clasificación y triaje; P10 · Aprobación humana (y 65 más)

### 5 · knowledge/plantillas · Arquitecto de procesos y Arquitecto de procesos

Cohesión 0.1 · 59 nodos: Arquitecto de procesos; Arquitecto de procesos; INT-ATLAS · Atlas Evolución v1.1 · modelo operativo, procesos y despliegue; G0 (puerta de cliente); L0 (puerta técnica); Responsable de implantación de clientes; Matriz de aprobaciones · BORRADOR; Plantillas de entregables al cliente (E1) (y 51 más)

### 6 · precedents/oficina · Propuesta de proceso de referencia: siniestros en corredurías y Conversaciones con Coordinación sectorial · Seguros

Cohesión 0.16 · 57 nodos: Propuesta de proceso de referencia: siniestros en corredurías; Conversaciones con Coordinación sectorial · Seguros; D-011 · Construir primero, clientes desde el 15/02/2027; Guion de validación semanal: apertura de siniestros; Memoria de la oficina; Conversaciones con Arquitecto de procesos; Línea base y fichas de métricas · Atalaya; CCS · Consorcio de Compensación de Seguros: riesgos extraordinarios (y 49 más)

### 7 · claude/habilidades · Backend y Arquitecto técnico

Cohesión 0.08 · 54 nodos: Backend; Arquitecto técnico; IA y evaluación; Ingeniero de plataforma y operaciones (DevOps/SRE); Plataforma y operaciones; Arquitecto de datos e IA; Integraciones; Especialista en automatización (y 46 más)

### 8 · servicios/clinicas-y-centros · Programa de Clínicas y centros y Informe de la mañana · 04/12/2026

Cohesión 0.17 · 53 nodos: Programa de Clínicas y centros; Informe de la mañana · 04/12/2026; Estudios; Lista de terminado: Clínicas y centros; Informe de la mañana · 03/12/2026; Plan de noches: los 17 programas del catálogo, familia a familia; Por dónde empezar; Arquitectura del programa de centros (propuesta) (y 45 más)

### 9 · claude/habilidades · Varios · empresa-ia y Jefe comercial

Cohesión 0.12 · 49 nodos: Varios · empresa-ia; Jefe comercial; D-026 · Cada agente sirve a un proceso medido: de 34 se quedan 22; Éxito de cliente; Plan y seguimiento; Propuestas; Director comercial; Especialista en éxito de cliente (y 41 más)

### 10 · processes/catalog · Índice del conocimiento de Varios y P22 · Gestión de errores y reintentos

Cohesión 0.44 · 44 nodos: Índice del conocimiento de Varios; P22 · Gestión de errores y reintentos; Catálogo de procesos P01–P38; P28 · Gestión de incidentes; P22 · Gestión de errores y reintentos; P33 · Diseño y validación TO-BE; P13 · Aprendizaje y actualización de la wiki; P12 · Gestión de cambios (y 36 más)

### 11 · docs/atlas · Guia de Arranque Proyecto v1.4 Diseno Cerrado y Varios — repositorio maestro

Cohesión 0.25 · 41 nodos: Guia de Arranque Proyecto v1.4 Diseno Cerrado; Varios — repositorio maestro; Flujo ceo; Ejecucion agentes; Inventario documental; Motor conocimiento obsidian; 12 · Ciclo de vida de un proyecto con cliente; Calidad gobierno (y 33 más)

### 12 · precedents/oficina · Acta de protección de la IA y examen de 50 casos y Conversaciones con IA y evaluación

Cohesión 0.26 · 21 nodos: Acta de protección de la IA y examen de 50 casos; L2 (puerta técnica); Conversaciones con IA y evaluación; Reunión: IA y evaluación y Seguridad; Conversaciones con CEO digital; Conversaciones con Registro de decisiones; Conversaciones con Plan y seguimiento; Conversaciones con Bibliotecario (y 13 más)

### 13 · claude/habilidades · CEO digital y CEO digital

Cohesión 0.19 · 16 nodos: CEO digital; CEO digital; Bibliotecario / responsable de conocimiento; Responsable de decisiones y seguimiento; Bibliotecario; INT-GUIA · Guía de Arranque v1.4 (diseño cerrado); D-006 · Primer proceso piloto; Las cinco decisiones del CEO (y 8 más)

### 14 · claude/habilidades · Diseño y experiencia y Diseñador de producto y experiencia (UX)

Cohesión 0.28 · 13 nodos: Diseño y experiencia; Diseñador de producto y experiencia (UX); Diseño y experiencia; LEY-ACCESIBILIDAD-11-2023 · Ley 11/2023 (accesibilidad de productos y servicios, transpone la Directiva (UE) 2019/882); Diseñador de producto y experiencia (UX); NNG-HEURISTICAS · 10 heurísticas de usabilidad (Jakob Nielsen); W3C-WCAG22 · Web Content Accessibility Guidelines (WCAG) 2.2; Revisión de accesibilidad (y 5 más)

## Huecos

- **Documentos sin ninguna relación** (2): `precedents/projects/2026-11-oficina-de-agentes.md`; `precedents/solutions/busqueda-texto-cerebro.md`
- **Decisiones que no cita ninguna sección** (1): D-008
- **Procesos sin especialista responsable** (0): ninguno
- **Fuentes registradas que nadie cita** (0): ninguna
- **Referencias rotas** (se citan pero no existen): D-043 ×2, D-044 ×2, D-042 ×1
- **Enlaces ambiguos** (un nombre de archivo con varios destinos): 20
  - `knowledge/estudios/README.md` → `README.md`
  - `knowledge/estudios/README.md` → `claude/habilidades/README.md`
  - `knowledge/estudios/README.md` → `docs/atlas/README.md`
  - `knowledge/estudios/README.md` → `docs/fuentes/aeat/README.md`
  - `knowledge/estudios/README.md` → `docs/informes/README.md`
  - `knowledge/estudios/README.md` → `governance/README.md`
  - `knowledge/estudios/README.md` → `governance/legal/borradores/README.md`
  - `knowledge/estudios/README.md` → `governance/socios/README.md`
  - `knowledge/estudios/README.md` → `integrations/README.md`
  - `knowledge/estudios/README.md` → `integrations/catalog/README.md`

## Preguntas sugeridas

_Preguntas que este grafo ayuda a responder o que conviene decidir:_

- **¿Por qué «Registro de fuentes» conecta la comunidad 0 con las comunidades 2, 3, 4, 5?**
  _Intermediación alta (0.137): es un puente entre temas._
- **¿Por qué «Trabajo nocturno de Claude» conecta la comunidad 2 con las comunidades 0, 3, 4, 5?**
  _Intermediación alta (0.07): es un puente entre temas._
- **¿Por qué «Registro de decisiones» conecta la comunidad 2 con las comunidades 0, 3, 4, 5?**
  _Intermediación alta (0.053): es un puente entre temas._
- **¿Se aprueba D-033 · Identidad: Keycloak autoalojado para el piloto; los roles siguen en la base de Varios? Sigue en propuesta y la citan 27 secciones.**
  _Una decisión en propuesta que ya sostiene mucho contenido._
- **¿Se aprueba D-019 · Calidad exigente, todo pasa por un socio y cada rechazo se rehace aprendiendo? Sigue en propuesta y la citan 25 secciones.**
  _Una decisión en propuesta que ya sostiene mucho contenido._
- **¿Se aprueba D-027 · Cada proceso tiene un nivel de autonomía A0–A4 con techo y criterio? Sigue en propuesta y la citan 25 secciones.**
  _Una decisión en propuesta que ya sostiene mucho contenido._
- **¿Deberían enlazarse «DECISIONS.md» y «docs/06-seguridad-y-gobierno.md»?**
  _Tratan lo mismo (relación INFERIDA 0.85) pero no se citan._
- **¿Deberían enlazarse «docs/21-trabajo-nocturno.md» y «servicios/clinicas-y-centros/programa/README.md»?**
  _Tratan lo mismo (relación INFERIDA 0.85) pero no se citan._
- **¿Siguen vigentes D-008? Ningún documento las cita.**
  _Decisiones que nadie menciona._
- **¿Qué es D-043? Se menciona 2 veces pero no existe en el registro.**
  _Referencia rota._
- **¿Qué es D-044? Se menciona 2 veces pero no existe en el registro.**
  _Referencia rota._

## Cómo usarlo

- En la oficina, cada agente recibe las secciones que encajan con su encargo **y lo conectado a ellas** (decisiones, procesos, fuentes y secciones relacionadas), con la etiqueta de confianza de cada relación.
- En local: `python3 tools/grafo.py consulta "pregunta"`, `camino "A" "B"` y `explica "X"`.
- Las relaciones INFERIDAS son pistas, no hechos: si una es buena, conviértela en un enlace en el documento y pasará a EXTRACTADA.
