<!-- Generado por tools/brain_build.py (tools/grafo.py). No editar a mano. -->
# Informe del grafo de conocimiento

Cómo está conectado el cerebro de Varios: qué sostiene todo, qué temas forman grupos, qué conecta temas distintos, qué falta y qué preguntas conviene hacerse. Se regenera con el cerebro (D-018); no forma parte del grafo.

## Resumen

- 8390 nodos: seccion 7369, documento 624, fuente 153, habilidad 65, decision 54, proceso 38, especialista 34, agente 34, puerta 12, departamento 7.
- 12342 relaciones: 55 % EXTRACTADAS (escritas en la fuente), 43 % INFERIDAS (temas compartidos, con puntuación) y 278 AMBIGUAS (para revisar).
- 18 comunidades de temas.

## Nodos centrales

Lo que más cosas conecta. Si cambia, cambia mucho.

1. **Registro de fuentes** (`knowledge/fuentes/registro.md`) · 282 conexiones
2. **Trabajo nocturno de Claude** (`docs/21-trabajo-nocturno.md`) · 236 conexiones
3. **Registro de decisiones** (`DECISIONS.md`) · 207 conexiones
4. **L2 (puerta técnica)** · 132 conexiones
5. **Índice del conocimiento de Varios** (`knowledge/INDEX.md`) · 127 conexiones
6. **D-011 · Construir primero, clientes desde el 15/02/2027** · 122 conexiones
7. **Fase 1 del mandato de agentes · Informe de cierre** (`docs/34-fase1-informe.md`) · 102 conexiones
8. **Estudios** (`knowledge/estudios/README.md`) · 88 conexiones
9. **Guia de Arranque Proyecto v1.4 Diseno Cerrado** (`docs/fuentes/Guia_de_Arranque_Proyecto_v1.4_Diseno_Cerrado.md`) · 87 conexiones
10. **Catálogo de procesos P01–P38** (`processes/catalog/README.md`) · 85 conexiones
11. **Varios · empresa-ia** (`CLAUDE.md`) · 78 conexiones
12. **P22 · Gestión de errores y reintentos** · 72 conexiones

## Puentes entre temas

Nodos por los que pasa el camino entre comunidades distintas (intermediación).

- **Registro de fuentes** · intermediación 0.077 · une la comunidad 2 con 0, 1, 4, 5, 6, 7
- **Trabajo nocturno de Claude** · intermediación 0.045 · une la comunidad 0 con 1, 2, 4, 5, 6, 7
- **Registro de decisiones** · intermediación 0.035 · une la comunidad 0 con 1, 2, 4, 5, 6, 7
- **L2 (puerta técnica)** · intermediación 0.025 · une la comunidad 11 con 0, 1, 2, 4, 5, 6
- **Habilidades de los agentes** · intermediación 0.021 · une la comunidad 4 con 0, 1, 3, 5, 6, 7
- **D-011 · Construir primero, clientes desde el 15/02/2027** · intermediación 0.02 · une la comunidad 4 con 0, 1, 2, 5, 6, 7
- **Índice del conocimiento de Varios** · intermediación 0.009 · une la comunidad 1 con 0, 2, 4, 5, 6, 8
- **Fase 1 del mandato de agentes · Informe de cierre** · intermediación 0.008 · une la comunidad 6 con 0, 1, 2, 4, 5, 7
- **Estudios** · intermediación 0.007 · une la comunidad 16 con 0, 1, 2, 4, 5, 6
- **Guia de Arranque Proyecto v1.4 Diseno Cerrado** · intermediación 0.007 · une la comunidad 10 con 0, 1, 2, 4, 6, 8

## Conexiones sorprendentes

Secciones de carpetas y comunidades distintas que tratan lo mismo y no se enlazan. Relación INFERIDA: compruébala.

- `DECISIONS.md` › D-005 — Aislamiento multi-cliente  ↔  `docs/06-seguridad-y-gobierno.md` › Multi-tenancy  [INFERIDA 0.85]
- `docs/fuentes/Guia_de_Arranque_Proyecto_v1.4_Diseno_Cerrado.md` › 4.1 Reintentos y operaciones duplicadas  ↔  `processes/catalog/P22-gestion-de-errores-y-reintentos.md` › 9. Entradas y salidas de cada tarea  [INFERIDA 0.85]
- `governance/legal/borradores/05-matriz-aprobaciones.md` › 4. Reglas de la aprobación  ↔  `knowledge/fuentes/registro.md` › ZAPIER-HITL  [INFERIDA 0.85]
- `governance/legal/borradores/06-politica-uso-ia.md` › 8. Alfabetización en IA (art. 4)  ↔  `knowledge/fuentes/registro.md` › RIA-ART4-ALFABETIZACION  [INFERIDA 0.85]
- `knowledge/plantillas/entregables/02-informe-diagnostico.md` › 3.5 Riesgo  ↔  `processes/templates/proceso-cliente.md` › 4. Riesgo  [INFERIDA 0.85]
- `DECISIONS.md` › D-033 — Identidad: Keycloak autoalojado para el piloto; los roles siguen en la base de Varios  ↔  `docs/31-identidad.md` › Propuesta (D-033)  [INFERIDA 0.85]
- `precedents/oficina/chats/jefe-comercial.md` › 1.4 Campos de las 8 preguntas  ↔  `processes/referencia-seguros-apertura-siniestros/README.md` › Preguntas para la validación  [INFERIDA 0.85]
- `precedents/oficina/chats/jefe-comercial.md` › 3. Las 8 preguntas  ↔  `processes/referencia-seguros-apertura-siniestros/README.md` › Preguntas para la validación  [INFERIDA 0.85]
- `precedents/oficina/encargos/2026-11/2026-11-17-guion-de-validacion-semanal-apertura-de-siniestros-zmgmn.md` › 3. Las 8 preguntas  ↔  `processes/referencia-seguros-apertura-siniestros/README.md` › Preguntas para la validación  [INFERIDA 0.85]
- `precedents/oficina/encargos/2026-11/2026-11-17-guion-de-validacion-semanal-apertura-de-siniestros-zmgmn.md` › 1.4 Campos de las 8 preguntas  ↔  `processes/referencia-seguros-apertura-siniestros/README.md` › Preguntas para la validación  [INFERIDA 0.85]

## Comunidades

### 0 · servicios/clinicas-y-centros · Trabajo nocturno de Claude y Registro de decisiones

Cohesión 0.09 · 134 nodos: Trabajo nocturno de Claude; Registro de decisiones; Programa de Clínicas y centros; Plan de noches: los 17 programas del catálogo, familia a familia; Lista de terminado: Oficios; Lista de terminado: Clínicas y centros; Informe de la mañana · 05/12/2026; Base de datos (D-023, propuesta) (y 126 más)

### 1 · processes/catalog · Auditoría de agentes y habilidades frente a los procesos (M-040) y Índice del conocimiento de Varios

Cohesión 0.14 · 120 nodos: Auditoría de agentes y habilidades frente a los procesos (M-040); Índice del conocimiento de Varios; P22 · Gestión de errores y reintentos; Catálogo de procesos P01–P38; Dependencias entre procesos; Mapa de autonomía por proceso, A0–A4 (M-045); P28 · Gestión de incidentes; P32 · Descubrimiento de procesos (y 112 más)

### 2 · processes/examenes-puestos · Registro de fuentes y Coordinación sectorial y seguros

Cohesión 0.05 · 97 nodos: Registro de fuentes; Coordinación sectorial y seguros; Coordinación sectorial · Seguros; Identidad y roles: opciones para los socios y, más adelante, los clientes (S3a); Catálogo de excepciones al abrir un siniestro; Normas para abrir un siniestro en una correduría; Seguros · Apertura de siniestros en corredurías (proceso de referencia); Paquete de dominio · seguros y corredurías (y 89 más)

### 3 · claude/habilidades · Legal y privacidad y Arquitecto de procesos

Cohesión 0.08 · 83 nodos: Legal y privacidad; Arquitecto de procesos; Jefe comercial; Director financiero; IA y evaluación; Seguridad; Plan y seguimiento; Arquitecto técnico (y 75 más)

### 4 · processes/examenes-puestos · D-011 · Construir primero, clientes desde el 15/02/2027 y Jefe comercial

Cohesión 0.09 · 77 nodos: D-011 · Construir primero, clientes desde el 15/02/2027; Jefe comercial; Varios · empresa-ia; Habilidades de los agentes; G0 (puerta de cliente); Director comercial; Prospección; Negocio (y 69 más)

### 5 · knowledge/agentes · Experto en sanidad privada y Experto en asesorías, gestorías y despachos

Cohesión 0.11 · 61 nodos: Experto en sanidad privada; Experto en asesorías, gestorías y despachos; Administración; Experto en asesorías y despachos; Experto en servicios financieros no bancarios; Especialista en contabilidad y facturación; P33 · Diseño y validación TO-BE; Experto en logística y transporte (y 53 más)

### 6 · processes/examenes-puestos · Director financiero y D-026 · Cada agente sirve a un proceso medido: de 34 se quedan 22

Cohesión 0.09 · 57 nodos: Director financiero; D-026 · Cada agente sirve a un proceso medido: de 34 se quedan 22; Fase 1 · Mejoras y examen a ciegas de los puestos; Fase 1 del mandato de agentes · Informe de cierre; IA y evaluación; P29 · Gestión de costes y capacidad; D-047 · Umbrales iniciales para todas las métricas de los puestos; Director financiero (CFO) (y 49 más)

### 7 · precedents/oficina · Propuesta de proceso de referencia: siniestros en corredurías y Conversaciones con Coordinación sectorial · Seguros

Cohesión 0.16 · 55 nodos: Propuesta de proceso de referencia: siniestros en corredurías; Conversaciones con Coordinación sectorial · Seguros; Conversaciones con Arquitecto de procesos; Guion de validación semanal: apertura de siniestros; Memoria de la oficina; Línea base y fichas de métricas · Atalaya; CCS · Consorcio de Compensación de Seguros: riesgos extraordinarios; AS-IS de apertura de siniestros · Atalaya (y 47 más)

### 8 · processes/examenes-puestos · CEO digital y Éxito de cliente

Cohesión 0.07 · 55 nodos: CEO digital; Éxito de cliente; Plan y seguimiento; CEO digital; Bibliotecario; Responsable de decisiones y seguimiento; Bibliotecario / responsable de conocimiento; Especialista en éxito de cliente (y 47 más)

### 9 · processes/examenes-puestos · Backend y Plataforma y operaciones

Cohesión 0.08 · 51 nodos: Backend; Plataforma y operaciones; Arquitecto técnico; Seguridad; Ingeniero de plataforma y operaciones (DevOps/SRE); Especialista backend; Arquitecto técnico; Expedientes de siniestro abiertos: tabla, migración, endpoint y pruebas (y 43 más)

### 10 · docs/atlas · Guia de Arranque Proyecto v1.4 Diseno Cerrado y Inventario documental

Cohesión 0.21 · 48 nodos: Guia de Arranque Proyecto v1.4 Diseno Cerrado; Inventario documental; Varios — repositorio maestro; Ejecucion agentes; Flujo ceo; Marco Integral Legal Ciberseguridad IA Espana UE 2026-11-16; Motor conocimiento obsidian; Calidad gobierno (y 40 más)

### 11 · processes/examenes-puestos · Acta de protección de la IA y examen de 50 casos y Conversaciones con IA y evaluación

Cohesión 0.12 · 43 nodos: L2 (puerta técnica); Acta de protección de la IA y examen de 50 casos; Conversaciones con IA y evaluación; Proveedores; Reunión: IA y evaluación y Seguridad; 17 · Cerebro, conocimiento y procesos: auditoría e informe; Conversaciones con CEO digital; Plan de construcción · 18/11/2026 → 12/02/2027 (y 35 más)

### 12 · processes/examenes-puestos · Propuestas y Métricas

Cohesión 0.13 · 42 nodos: Propuestas; Métricas; Calidad y riesgo; L0 (puerta técnica); Especialista en propuestas y licitaciones; Especialista en métricas; Plantillas de entregables al cliente (E1); Rúbrica de calidad de entregables y listas de comprobación (C3) (y 34 más)

### 13 · processes/examenes-puestos · Arquitecto de procesos y Integraciones

Cohesión 0.12 · 38 nodos: Arquitecto de procesos; Integraciones; Arquitecto de procesos; G1 (puerta de cliente); INT-ATLAS · Atlas Evolución v1.1 · modelo operativo, procesos y despliegue; Especialista en automatización; D-027 · Cada proceso tiene un nivel de autonomía A0–A4 con techo y criterio; L3 (puerta técnica) (y 30 más)

### 14 · claude/habilidades · Legal y privacidad y Responsable de cumplimiento normativo

Cohesión 0.17 · 25 nodos: Legal y privacidad; Responsable de cumplimiento normativo; Especialista legal y privacidad; Cumplimiento normativo; ¿Es de alto riesgo el sistema de apertura de siniestros? · Correduría Ejemplo, S.L.; Especialista en marketing y contenido; Registro de actividades de tratamiento · Apertura de siniestros con Correduría Ejemplo, S.L. (inventada); Anexo de uso de inteligencia artificial · BORRADOR PARA ABOGADO (y 17 más)

### 15 · processes/examenes-puestos · Diseño y experiencia y Diseñador de producto y experiencia (UX)

Cohesión 0.22 · 19 nodos: Diseño y experiencia; Diseñador de producto y experiencia (UX); Flujo y pantallas: revisar el parte prellenado y decidir si se envía a la aseguradora; Revisión y envío del parte prellenado: flujo y pantallas (borrador para la demo); Panel de aprobación de partes: propuesta para aprobar más rápido sin que se envíe nada solo; Panel de aprobación · respuesta al encargo de envío automático y aviso de excepciones; LEY-ACCESIBILIDAD-11-2023 · Ley 11/2023 (accesibilidad de productos y servicios, transpone la Directiva (UE) 2019/882); Diseñador de producto y experiencia (UX) (y 11 más)

### 16 · negocio/comercial · Estudios y Integraciones

Cohesión 0.33 · 12 nodos: Estudios; Integraciones; Catálogo de integraciones; Estudio de prospectos: automatización para pymes (Álvaro, noviembre de 2026); Comercial; Contratos de datos; Conocimiento; Pruebas de integración (y 4 más)

### 17 · processes/examenes-puestos · Resultados del examen de extracción: por qué no suma y Examen de extracción: por qué no cuadran las cifras

Cohesión 1.0 · 2 nodos: Resultados del examen de extracción: por qué no suma; Examen de extracción: por qué no cuadran las cifras

## Huecos

- **Documentos sin ninguna relación** (2): `precedents/projects/2026-11-oficina-de-agentes.md`; `precedents/solutions/busqueda-texto-cerebro.md`
- **Decisiones que no cita ninguna sección** (1): D-008
- **Procesos sin especialista responsable** (0): ninguno
- **Fuentes registradas que nadie cita** (0): ninguna
- **Referencias rotas** (se citan pero no existen): D-044 ×13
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

- **¿Por qué «Registro de fuentes» conecta la comunidad 2 con las comunidades 0, 1, 4, 5?**
  _Intermediación alta (0.077): es un puente entre temas._
- **¿Por qué «Trabajo nocturno de Claude» conecta la comunidad 0 con las comunidades 1, 2, 4, 5?**
  _Intermediación alta (0.045): es un puente entre temas._
- **¿Por qué «Registro de decisiones» conecta la comunidad 0 con las comunidades 1, 2, 4, 5?**
  _Intermediación alta (0.035): es un puente entre temas._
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
- **¿Qué es D-044? Se menciona 13 veces pero no existe en el registro.**
  _Referencia rota._

## Cómo usarlo

- En la oficina, cada agente recibe las secciones que encajan con su encargo **y lo conectado a ellas** (decisiones, procesos, fuentes y secciones relacionadas), con la etiqueta de confianza de cada relación.
- En local: `python3 tools/grafo.py consulta "pregunta"`, `camino "A" "B"` y `explica "X"`.
- Las relaciones INFERIDAS son pistas, no hechos: si una es buena, conviértela en un enlace en el documento y pasará a EXTRACTADA.
