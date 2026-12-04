<!-- Generado por tools/brain_build.py (tools/grafo.py). No editar a mano. -->
# Informe del grafo de conocimiento

Cómo está conectado el cerebro de Varios: qué sostiene todo, qué temas forman grupos, qué conecta temas distintos, qué falta y qué preguntas conviene hacerse. Se regenera con el cerebro (D-018); no forma parte del grafo.

## Resumen

- 5857 nodos: seccion 5020, documento 452, fuente 153, habilidad 65, decision 42, proceso 38, especialista 34, agente 34, puerta 12, departamento 7.
- 8808 relaciones: 62 % EXTRACTADAS (escritas en la fuente), 36 % INFERIDAS (temas compartidos, con puntuación) y 155 AMBIGUAS (para revisar).
- 14 comunidades de temas.

## Nodos centrales

Lo que más cosas conecta. Si cambia, cambia mucho.

1. **Registro de fuentes** (`knowledge/fuentes/registro.md`) · 261 conexiones
2. **Trabajo nocturno de Claude** (`docs/21-trabajo-nocturno.md`) · 187 conexiones
3. **Registro de decisiones** (`DECISIONS.md`) · 171 conexiones
4. **Índice del conocimiento de Varios** (`knowledge/INDEX.md`) · 125 conexiones
5. **Guia de Arranque Proyecto v1.4 Diseno Cerrado** (`docs/fuentes/Guia_de_Arranque_Proyecto_v1.4_Diseno_Cerrado.md`) · 84 conexiones
6. **Catálogo de procesos P01–P38** (`processes/catalog/README.md`) · 84 conexiones
7. **Estudios** (`knowledge/estudios/README.md`) · 80 conexiones
8. **L2 (puerta técnica)** · 76 conexiones
9. **Varios · empresa-ia** (`CLAUDE.md`) · 71 conexiones
10. **Habilidades de los agentes** (`claude/habilidades/README.md`) · 70 conexiones
11. **P22 · Gestión de errores y reintentos** · 67 conexiones
12. **Mapa de autonomía por proceso, A0–A4 (M-045)** (`docs/29-autonomia.md`) · 67 conexiones

## Puentes entre temas

Nodos por los que pasa el camino entre comunidades distintas (intermediación).

- **Registro de fuentes** · intermediación 0.134 · une la comunidad 2 con 0, 3, 4, 5, 6, 7
- **Trabajo nocturno de Claude** · intermediación 0.073 · une la comunidad 0 con 2, 3, 4, 5, 6, 7
- **Registro de decisiones** · intermediación 0.055 · une la comunidad 0 con 2, 3, 4, 5, 6, 7
- **Habilidades de los agentes** · intermediación 0.046 · une la comunidad 3 con 0, 1, 4, 5, 6, 7
- **L2 (puerta técnica)** · intermediación 0.019 · une la comunidad 13 con 0, 2, 3, 4, 5, 6
- **Estudios** · intermediación 0.019 · une la comunidad 8 con 0, 2, 3, 4, 5, 6
- **Índice del conocimiento de Varios** · intermediación 0.017 · une la comunidad 9 con 0, 2, 3, 4, 5, 6
- **Guia de Arranque Proyecto v1.4 Diseno Cerrado** · intermediación 0.014 · une la comunidad 11 con 0, 2, 3, 4, 5, 7
- **D-011 · Construir primero, clientes desde el 15/02/2027** · intermediación 0.011 · une la comunidad 6 con 0, 2, 4, 5, 7, 8
- **Arquitecto de procesos** · intermediación 0.008 · une la comunidad 5 con 0, 1, 2, 3, 4, 7

## Conexiones sorprendentes

Secciones de carpetas y comunidades distintas que tratan lo mismo y no se enlazan. Relación INFERIDA: compruébala.

- `docs/fuentes/Guia_de_Arranque_Proyecto_v1.4_Diseno_Cerrado.md` › 4.1 Reintentos y operaciones duplicadas  ↔  `processes/catalog/P22-gestion-de-errores-y-reintentos.md` › 9. Entradas y salidas de cada tarea  [INFERIDA 0.85]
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

### 0 · docs · Trabajo nocturno de Claude y Registro de decisiones

Cohesión 0.07 · 101 nodos: Trabajo nocturno de Claude; Registro de decisiones; Base de datos (D-023, propuesta); Informe de la mañana · 29/11/2026; Informe de la mañana · 27/11/2026; Informe de la mañana · 28/11/2026; Identidad y roles: opciones para los socios y, más adelante, los clientes (S3a); Plan maestro: la empresa completa, sin que se escape nada (y 93 más)

### 1 · claude/habilidades · Legal y privacidad y Arquitecto de procesos

Cohesión 0.06 · 99 nodos: Legal y privacidad; Arquitecto de procesos; Jefe comercial; Seguridad; Plan y seguimiento; Director financiero; Separar hecho, hipótesis y propuesta; Coordinación sectorial · Seguros (y 91 más)

### 2 · knowledge/sectores · Registro de fuentes y Coordinación sectorial y seguros

Cohesión 0.07 · 95 nodos: Registro de fuentes; Coordinación sectorial y seguros; Experto en sanidad privada; Responsable de cumplimiento normativo; Experto en servicios financieros no bancarios; Especialista legal y privacidad; Catálogo de excepciones al abrir un siniestro; Experto en logística y transporte (y 87 más)

### 3 · claude/habilidades · Habilidades de los agentes y Experto en asesorías, gestorías y despachos

Cohesión 0.08 · 92 nodos: Habilidades de los agentes; Experto en asesorías, gestorías y despachos; Administración; Experto en asesorías y despachos; Especialista en contabilidad y facturación; Backend; Director financiero (CFO); Agentes de la oficina (y 84 más)

### 4 · processes/runbooks · Auditoría de agentes y habilidades frente a los procesos (M-040) y Dependencias entre procesos

Cohesión 0.15 · 77 nodos: Auditoría de agentes y habilidades frente a los procesos (M-040); Dependencias entre procesos; Mapa de autonomía por proceso, A0–A4 (M-045); P32 · Descubrimiento de procesos; Procesos y estados; P38 · Gestión de despliegue por cliente; P02 · Clasificación y triaje; P31 · Calificación de oportunidad (y 69 más)

### 5 · knowledge/plantillas · Arquitecto de procesos y Arquitecto de procesos

Cohesión 0.1 · 58 nodos: Arquitecto de procesos; Arquitecto de procesos; Bibliotecario; Bibliotecario / responsable de conocimiento; G0 (puerta de cliente); INT-ATLAS · Atlas Evolución v1.1 · modelo operativo, procesos y despliegue; L0 (puerta técnica); Responsable de implantación de clientes (y 50 más)

### 6 · precedents/oficina · Propuesta de proceso de referencia: siniestros en corredurías y Conversaciones con Coordinación sectorial · Seguros

Cohesión 0.16 · 57 nodos: Propuesta de proceso de referencia: siniestros en corredurías; Conversaciones con Coordinación sectorial · Seguros; D-011 · Construir primero, clientes desde el 15/02/2027; Guion de validación semanal: apertura de siniestros; Conversaciones con Arquitecto de procesos; Memoria de la oficina; Línea base y fichas de métricas · Atalaya; CCS · Consorcio de Compensación de Seguros: riesgos extraordinarios (y 49 más)

### 7 · claude/habilidades · Varios · empresa-ia y Jefe comercial

Cohesión 0.1 · 52 nodos: Varios · empresa-ia; Jefe comercial; Éxito de cliente; D-026 · Cada agente sirve a un proceso medido: de 34 se quedan 22; Plan y seguimiento; Director comercial; Propuestas; Especialista en éxito de cliente (y 44 más)

### 8 · servicios/clinicas-y-centros · Programa de Clínicas y centros y Informe de la mañana · 04/12/2026

Cohesión 0.21 · 47 nodos: Programa de Clínicas y centros; Informe de la mañana · 04/12/2026; Estudios; Lista de terminado: Clínicas y centros; Informe de la mañana · 03/12/2026; Plan de noches: los 17 programas del catálogo, familia a familia; Por dónde empezar; Arquitectura del programa de centros (propuesta) (y 39 más)

### 9 · processes/catalog · Índice del conocimiento de Varios y P22 · Gestión de errores y reintentos

Cohesión 0.42 · 45 nodos: Índice del conocimiento de Varios; P22 · Gestión de errores y reintentos; Catálogo de procesos P01–P38; P28 · Gestión de incidentes; P22 · Gestión de errores y reintentos; P33 · Diseño y validación TO-BE; P13 · Aprendizaje y actualización de la wiki; P12 · Gestión de cambios (y 37 más)

### 10 · knowledge/ingenieria · CEO digital y Especialista en ciberseguridad

Cohesión 0.15 · 34 nodos: CEO digital; Especialista en ciberseguridad; CEO digital; Arquitecto de datos e IA; Responsable de decisiones y seguimiento; Biblioteca de precedentes; Especialista en automatización; Arquitecto técnico (y 26 más)

### 11 · docs/atlas · Guia de Arranque Proyecto v1.4 Diseno Cerrado y Ejecucion agentes

Cohesión 0.38 · 31 nodos: Guia de Arranque Proyecto v1.4 Diseno Cerrado; Ejecucion agentes; Flujo ceo; Motor conocimiento obsidian; 12 · Ciclo de vida de un proyecto con cliente; Calidad gobierno; Comunicaciones estados; 07 · Motor de conocimiento con Obsidian (y 23 más)

### 12 · claude/habilidades · Ingeniero de plataforma y operaciones (DevOps/SRE) y Diseñador de producto y experiencia (UX)

Cohesión 0.11 · 25 nodos: Ingeniero de plataforma y operaciones (DevOps/SRE); Diseñador de producto y experiencia (UX); Plataforma y operaciones; Diseño y experiencia; Ingeniero de plataforma y operaciones (DevOps/SRE); ISO-27001 · ISO/IEC 27001:2022 (transición desde 2013 terminada el 31/10/2025); LEY-ACCESIBILIDAD-11-2023 · Ley 11/2023 (accesibilidad de productos y servicios, transpone la Directiva (UE) 2019/882); Diseñador de producto y experiencia (UX) (y 17 más)

### 13 · precedents/oficina · Acta de protección de la IA y examen de 50 casos y Conversaciones con IA y evaluación

Cohesión 0.23 · 22 nodos: Acta de protección de la IA y examen de 50 casos; L2 (puerta técnica); Conversaciones con IA y evaluación; Reunión: IA y evaluación y Seguridad; Conversaciones con CEO digital; Conversaciones con Registro de decisiones; Conversaciones con Plan y seguimiento; Conversaciones con Bibliotecario (y 14 más)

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

- **¿Por qué «Registro de fuentes» conecta la comunidad 2 con las comunidades 0, 3, 4, 5?**
  _Intermediación alta (0.134): es un puente entre temas._
- **¿Por qué «Trabajo nocturno de Claude» conecta la comunidad 0 con las comunidades 2, 3, 4, 5?**
  _Intermediación alta (0.073): es un puente entre temas._
- **¿Por qué «Registro de decisiones» conecta la comunidad 0 con las comunidades 2, 3, 4, 5?**
  _Intermediación alta (0.055): es un puente entre temas._
- **¿Se aprueba D-033 · Identidad: Keycloak autoalojado para el piloto; los roles siguen en la base de Varios? Sigue en propuesta y la citan 27 secciones.**
  _Una decisión en propuesta que ya sostiene mucho contenido._
- **¿Se aprueba D-019 · Calidad exigente, todo pasa por un socio y cada rechazo se rehace aprendiendo? Sigue en propuesta y la citan 25 secciones.**
  _Una decisión en propuesta que ya sostiene mucho contenido._
- **¿Se aprueba D-027 · Cada proceso tiene un nivel de autonomía A0–A4 con techo y criterio? Sigue en propuesta y la citan 22 secciones.**
  _Una decisión en propuesta que ya sostiene mucho contenido._
- **¿Deberían enlazarse «docs/fuentes/Guia_de_Arranque_Proyecto_v1.4_Diseno_Cerrado.md» y «processes/catalog/P22-gestion-de-errores-y-reintentos.md»?**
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
