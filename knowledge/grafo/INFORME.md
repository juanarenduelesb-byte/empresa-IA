<!-- Generado por tools/brain_build.py (tools/grafo.py). No editar a mano. -->
# Informe del grafo de conocimiento

Cómo está conectado el cerebro de Varios: qué sostiene todo, qué temas forman grupos, qué conecta temas distintos, qué falta y qué preguntas conviene hacerse. Se regenera con el cerebro (D-018); no forma parte del grafo.

## Resumen

- 7480 nodos: seccion 6532, documento 558, fuente 153, habilidad 65, decision 47, proceso 38, especialista 34, agente 34, puerta 12, departamento 7.
- 10799 relaciones: 57 % EXTRACTADAS (escritas en la fuente), 41 % INFERIDAS (temas compartidos, con puntuación) y 233 AMBIGUAS (para revisar).
- 19 comunidades de temas.

## Nodos centrales

Lo que más cosas conecta. Si cambia, cambia mucho.

1. **Registro de fuentes** (`knowledge/fuentes/registro.md`) · 268 conexiones
2. **Trabajo nocturno de Claude** (`docs/21-trabajo-nocturno.md`) · 192 conexiones
3. **Registro de decisiones** (`DECISIONS.md`) · 189 conexiones
4. **Índice del conocimiento de Varios** (`knowledge/INDEX.md`) · 127 conexiones
5. **L2 (puerta técnica)** · 118 conexiones
6. **Fase 1 del mandato de agentes · Informe de cierre** (`docs/34-fase1-informe.md`) · 97 conexiones
7. **D-011 · Construir primero, clientes desde el 15/02/2027** · 96 conexiones
8. **Guia de Arranque Proyecto v1.4 Diseno Cerrado** (`docs/fuentes/Guia_de_Arranque_Proyecto_v1.4_Diseno_Cerrado.md`) · 85 conexiones
9. **Catálogo de procesos P01–P38** (`processes/catalog/README.md`) · 85 conexiones
10. **Estudios** (`knowledge/estudios/README.md`) · 82 conexiones
11. **P22 · Gestión de errores y reintentos** · 72 conexiones
12. **Varios · empresa-ia** (`CLAUDE.md`) · 72 conexiones

## Puentes entre temas

Nodos por los que pasa el camino entre comunidades distintas (intermediación).

- **Registro de fuentes** · intermediación 0.077 · une la comunidad 1 con 0, 2, 4, 5, 6, 7
- **Registro de decisiones** · intermediación 0.038 · une la comunidad 0 con 1, 2, 4, 5, 6, 7
- **Trabajo nocturno de Claude** · intermediación 0.038 · une la comunidad 0 con 1, 2, 4, 5, 6, 7
- **L2 (puerta técnica)** · intermediación 0.024 · une la comunidad 11 con 0, 1, 2, 4, 5, 6
- **Habilidades de los agentes** · intermediación 0.023 · une la comunidad 2 con 0, 1, 3, 4, 5, 6
- **D-011 · Construir primero, clientes desde el 15/02/2027** · intermediación 0.016 · une la comunidad 5 con 0, 1, 2, 4, 6, 7
- **Índice del conocimiento de Varios** · intermediación 0.01 · une la comunidad 4 con 0, 1, 2, 5, 6, 7
- **Fase 1 del mandato de agentes · Informe de cierre** · intermediación 0.009 · une la comunidad 9 con 0, 1, 2, 4, 5, 6
- **Guia de Arranque Proyecto v1.4 Diseno Cerrado** · intermediación 0.008 · une la comunidad 10 con 0, 1, 2, 4, 6, 7
- **Estudios** · intermediación 0.008 · une la comunidad 0 con 1, 2, 4, 5, 6, 7

## Conexiones sorprendentes

Secciones de carpetas y comunidades distintas que tratan lo mismo y no se enlazan. Relación INFERIDA: compruébala.

- `DECISIONS.md` › D-005 — Aislamiento multi-cliente  ↔  `docs/06-seguridad-y-gobierno.md` › Multi-tenancy  [INFERIDA 0.85]
- `docs/fuentes/Guia_de_Arranque_Proyecto_v1.4_Diseno_Cerrado.md` › 4.1 Reintentos y operaciones duplicadas  ↔  `processes/catalog/P22-gestion-de-errores-y-reintentos.md` › 9. Entradas y salidas de cada tarea  [INFERIDA 0.85]
- `governance/legal/borradores/05-matriz-aprobaciones.md` › 4. Reglas de la aprobación  ↔  `knowledge/fuentes/registro.md` › ZAPIER-HITL  [INFERIDA 0.85]
- `knowledge/agentes/comj.md` › Antes de una conversación de descubrimiento  ↔  `processes/examenes-puestos/comj/salidas/c2-B.md` › Comprobación del guion  [INFERIDA 0.85]
- `knowledge/plantillas/entregables/02-informe-diagnostico.md` › 3.5 Riesgo  ↔  `processes/templates/proceso-cliente.md` › 4. Riesgo  [INFERIDA 0.85]
- `docs/26-web-clientes.md` › 4. Requisitos legales de la web  ↔  `knowledge/fuentes/registro.md` › LSSI-34-2002  [INFERIDA 0.85]
- `docs/28-auditoria-agentes.md` › Criterio  ↔  `knowledge/fuentes/registro.md` › ANTHROPIC-AGENTES  [INFERIDA 0.85]
- `docs/29-autonomia.md` › Niveles  ↔  `knowledge/fuentes/registro.md` › KNIGHT-NIVELES-AUTONOMIA  [INFERIDA 0.85]
- `claude/habilidades/acta-reunion.md` › Resultado  ↔  `precedents/oficina/encargos/2026-11/2026-11-17-reunion-ia-y-evaluacion-y-seguridad-zyn2w.md` › Contrato de tarea del CEO  [INFERIDA 0.85]
- `claude/habilidades/adr.md` › Pasos  ↔  `knowledge/agentes/ingj.md` › ADR  [INFERIDA 0.85]

## Comunidades

### 0 · servicios/clinicas-y-centros · Trabajo nocturno de Claude y Registro de decisiones

Cohesión 0.07 · 134 nodos: Trabajo nocturno de Claude; Registro de decisiones; Programa de Clínicas y centros; Base de datos (D-023, propuesta); Informe de la mañana · 29/11/2026; Informe de la mañana · 28/11/2026; Informe de la mañana · 05/12/2026; Informe de la mañana · 27/11/2026 (y 126 más)

### 1 · knowledge/sectores · Registro de fuentes y Legal y privacidad

Cohesión 0.06 · 118 nodos: Registro de fuentes; Legal y privacidad; Coordinación sectorial y seguros; Responsable de cumplimiento normativo; Experto en sanidad privada; Catálogo de excepciones al abrir un siniestro; Especialista legal y privacidad; Experto en servicios financieros no bancarios (y 110 más)

### 2 · claude/habilidades · Jefe comercial y Habilidades de los agentes

Cohesión 0.06 · 96 nodos: Jefe comercial; Habilidades de los agentes; Éxito de cliente; Plan y seguimiento; Experto en asesorías, gestorías y despachos; Coordinación sectorial · Seguros; Administración; Experto en asesorías y despachos (y 88 más)

### 3 · claude/habilidades · Legal y privacidad y Arquitecto de procesos

Cohesión 0.09 · 81 nodos: Legal y privacidad; Arquitecto de procesos; Jefe comercial; Director financiero; IA y evaluación; Seguridad; Plan y seguimiento; Arquitecto técnico (y 73 más)

### 4 · docs · Auditoría de agentes y habilidades frente a los procesos (M-040) y Índice del conocimiento de Varios

Cohesión 0.15 · 80 nodos: Auditoría de agentes y habilidades frente a los procesos (M-040); Índice del conocimiento de Varios; Dependencias entre procesos; Mapa de autonomía por proceso, A0–A4 (M-045); P32 · Descubrimiento de procesos; Procesos y estados; P10 · Aprobación humana; P02 · Clasificación y triaje (y 72 más)

### 5 · precedents/oficina · D-011 · Construir primero, clientes desde el 15/02/2027 y Propuesta de proceso de referencia: siniestros en corredurías

Cohesión 0.13 · 67 nodos: D-011 · Construir primero, clientes desde el 15/02/2027; Propuesta de proceso de referencia: siniestros en corredurías; Conversaciones con Coordinación sectorial · Seguros; Conversaciones con Arquitecto de procesos; Guion de validación semanal: apertura de siniestros; Memoria de la oficina; Línea base y fichas de métricas · Atalaya; CCS · Consorcio de Compensación de Seguros: riesgos extraordinarios (y 59 más)

### 6 · processes/examenes-puestos · Backend y Plataforma y operaciones

Cohesión 0.08 · 63 nodos: Backend; Plataforma y operaciones; Integraciones; Arquitecto técnico; IA y evaluación; Especialista en ciberseguridad; Ingeniero de plataforma y operaciones (DevOps/SRE); Seguridad (y 55 más)

### 7 · processes/catalog · P22 · Gestión de errores y reintentos y Catálogo de procesos P01–P38

Cohesión 0.32 · 50 nodos: P22 · Gestión de errores y reintentos; Catálogo de procesos P01–P38; P28 · Gestión de incidentes; P22 · Gestión de errores y reintentos; Director comercial; P33 · Diseño y validación TO-BE; P32 · Descubrimiento de procesos; P13 · Aprendizaje y actualización de la wiki (y 42 más)

### 8 · knowledge/plantillas · Varios · empresa-ia y Bibliotecario

Cohesión 0.11 · 49 nodos: Varios · empresa-ia; Bibliotecario; Calidad y riesgo; Bibliotecario / responsable de conocimiento; L0 (puerta técnica); Matriz de aprobaciones · BORRADOR; Plantillas de entregables al cliente (E1); G6 (puerta de cliente) (y 41 más)

### 9 · processes/examenes-puestos · Director financiero y D-026 · Cada agente sirve a un proceso medido: de 34 se quedan 22

Cohesión 0.11 · 47 nodos: Director financiero; D-026 · Cada agente sirve a un proceso medido: de 34 se quedan 22; Fase 1 del mandato de agentes · Informe de cierre; P29 · Gestión de costes y capacidad; Fase 1 · Mejoras y examen a ciegas de los puestos; D-047 · Umbrales iniciales para todas las métricas de los puestos; Director financiero (CFO); Finanzas: forma jurídica, facturación, precio y caja (D2) (y 39 más)

### 10 · docs/atlas · Guia de Arranque Proyecto v1.4 Diseno Cerrado y Inventario documental

Cohesión 0.26 · 41 nodos: Guia de Arranque Proyecto v1.4 Diseno Cerrado; Inventario documental; Varios — repositorio maestro; Ejecucion agentes; Flujo ceo; Marco Integral Legal Ciberseguridad IA Espana UE 2026-11-16; Motor conocimiento obsidian; 12 · Ciclo de vida de un proyecto con cliente (y 33 más)

### 11 · processes/examenes-puestos · Acta de protección de la IA y examen de 50 casos y Conversaciones con IA y evaluación

Cohesión 0.16 · 34 nodos: L2 (puerta técnica); Acta de protección de la IA y examen de 50 casos; Conversaciones con IA y evaluación; Reunión: IA y evaluación y Seguridad; Conversaciones con CEO digital; Plan de construcción · 18/11/2026 → 12/02/2027; D-012 · Las propuestas de cambios de Claude se aceptan solas; Conversaciones con Registro de decisiones (y 26 más)

### 12 · processes/examenes-puestos · Arquitecto de procesos y Arquitecto de procesos

Cohesión 0.16 · 26 nodos: Arquitecto de procesos; Arquitecto de procesos; INT-ATLAS · Atlas Evolución v1.1 · modelo operativo, procesos y despliegue; G1 (puerta de cliente); Responsable de implantación de clientes; G2 (puerta de cliente); Mapa AS-IS · Apertura de siniestros · Correduría Ejemplo (inventada); Plantilla · Ficha de cliente (y 18 más)

### 13 · processes/examenes-puestos · Métricas y Propuestas

Cohesión 0.19 · 21 nodos: Métricas; Propuestas; Especialista en propuestas y licitaciones; Especialista en métricas; Tiempo de apertura en el piloto: informe de valor (borrador); Ficha de métrica: tiempo de apertura de siniestro (versión 0, borrador); Caso de negocio del piloto: Correduría Ejemplo (borrador para Juan); Caso de negocio (y 13 más)

### 14 · claude/habilidades · CEO digital y CEO digital

Cohesión 0.2 · 14 nodos: CEO digital; CEO digital; Responsable de decisiones y seguimiento; Especialista en calidad y riesgos; INT-GUIA · Guía de Arranque v1.4 (diseño cerrado); Demo de seguros: decisión del CEO; Protocolo: consultar el histórico antes de empezar; Demo de seguros: 3 fallos y qué hacer antes de esta tarde (y 6 más)

### 15 · claude/habilidades · Diseño y experiencia y Diseñador de producto y experiencia (UX)

Cohesión 0.26 · 12 nodos: Diseño y experiencia; Diseñador de producto y experiencia (UX); LEY-ACCESIBILIDAD-11-2023 · Ley 11/2023 (accesibilidad de productos y servicios, transpone la Directiva (UE) 2019/882); Diseñador de producto y experiencia (UX); Revisión de accesibilidad; NNG-HEURISTICAS · 10 heurísticas de usabilidad (Jakob Nielsen); W3C-WCAG22 · Web Content Accessibility Guidelines (WCAG) 2.2; Flujo y pantallas de una tarea (y 4 más)

### 16 · processes/examenes-puestos · Expedientes de siniestro abiertos: tabla, migración, endpoint y pruebas y Expedientes de siniestro abiertos: tabla, migración, endpoint y pruebas

Cohesión 0.47 · 6 nodos: Expedientes de siniestro abiertos: tabla, migración, endpoint y pruebas; Expedientes de siniestro abiertos: tabla, migración, endpoint y pruebas; Partes duplicados en el portal simulado: arreglo y qué hacer con los duplicados; Partes duplicados al registrar en el portal de la aseguradora; No salto la prueba: es una fuga real entre clientes, no una prueba inestable; Prueba de aislamiento en rojo: no la salto, y propongo arreglar el fallo antes de la demo

### 17 · processes/examenes-puestos · Entrega del Bibliotecario · Condiciones generales «Hogar Plus» (inventadas) y Ficha y entrada en la wiki: Condiciones generales «Hogar Plus» (Aseguradora Ficticia del Norte)

Cohesión 0.4 · 5 nodos: Entrega del Bibliotecario · Condiciones generales «Hogar Plus» (inventadas); Ficha y entrada en la wiki: Condiciones generales «Hogar Plus» (Aseguradora Ficticia del Norte); Protocolo: guardar el conocimiento; Título; <título>

### 18 · processes/examenes-puestos · Resultados del examen de extracción: por qué no suma y Examen de extracción: por qué no cuadran las cifras

Cohesión 1.0 · 2 nodos: Resultados del examen de extracción: por qué no suma; Examen de extracción: por qué no cuadran las cifras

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

- **¿Por qué «Registro de fuentes» conecta la comunidad 1 con las comunidades 0, 2, 4, 5?**
  _Intermediación alta (0.077): es un puente entre temas._
- **¿Por qué «Registro de decisiones» conecta la comunidad 0 con las comunidades 1, 2, 4, 5?**
  _Intermediación alta (0.038): es un puente entre temas._
- **¿Por qué «Trabajo nocturno de Claude» conecta la comunidad 0 con las comunidades 1, 2, 4, 5?**
  _Intermediación alta (0.038): es un puente entre temas._
- **¿Se aprueba D-027 · Cada proceso tiene un nivel de autonomía A0–A4 con techo y criterio? Sigue en propuesta y la citan 38 secciones.**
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
