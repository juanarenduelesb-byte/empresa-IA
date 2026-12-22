<!-- Generado por tools/brain_build.py (tools/grafo.py). No editar a mano. -->
# Informe del grafo de conocimiento

Cómo está conectado el cerebro de Varios: qué sostiene todo, qué temas forman grupos, qué conecta temas distintos, qué falta y qué preguntas conviene hacerse. Se regenera con el cerebro (D-018); no forma parte del grafo.

## Resumen

- 7054 nodos: seccion 6146, documento 508, fuente 154, habilidad 65, decision 56, proceso 38, especialista 34, agente 34, puerta 12, departamento 7.
- 11378 relaciones: 58 % EXTRACTADAS (escritas en la fuente), 39 % INFERIDAS (temas compartidos, con puntuación) y 412 AMBIGUAS (para revisar).
- 15 comunidades de temas.

## Nodos centrales

Lo que más cosas conecta. Si cambia, cambia mucho.

1. **Registro de fuentes** (`knowledge/fuentes/registro.md`) · 279 conexiones
2. **Trabajo nocturno de Claude** (`docs/21-trabajo-nocturno.md`) · 260 conexiones
3. **Registro de decisiones** (`DECISIONS.md`) · 205 conexiones
4. **Índice del conocimiento de Varios** (`knowledge/INDEX.md`) · 125 conexiones
5. **Fase 1 del mandato de agentes · Informe de cierre** (`docs/34-fase1-informe.md`) · 103 conexiones
6. **Estudios** (`knowledge/estudios/README.md`) · 88 conexiones
7. **Guia de Arranque Proyecto v1.4 Diseno Cerrado** (`docs/fuentes/Guia_de_Arranque_Proyecto_v1.4_Diseno_Cerrado.md`) · 87 conexiones
8. **Catálogo de procesos P01–P38** (`processes/catalog/README.md`) · 85 conexiones
9. **D-011 · Construir primero, clientes desde el 15/02/2027** · 81 conexiones
10. **L2 (puerta técnica)** · 81 conexiones
11. **Varios · empresa-ia** (`CLAUDE.md`) · 78 conexiones
12. **P22 · Gestión de errores y reintentos** · 72 conexiones

## Puentes entre temas

Nodos por los que pasa el camino entre comunidades distintas (intermediación).

- **Registro de fuentes** · intermediación 0.086 · une la comunidad 6 con 0, 1, 2, 4, 5, 7
- **Trabajo nocturno de Claude** · intermediación 0.066 · une la comunidad 2 con 0, 1, 4, 5, 6, 7
- **Registro de decisiones** · intermediación 0.036 · une la comunidad 4 con 0, 1, 2, 5, 6, 7
- **Habilidades de los agentes** · intermediación 0.027 · une la comunidad 1 con 0, 2, 3, 4, 7, 8
- **D-011 · Construir primero, clientes desde el 15/02/2027** · intermediación 0.009 · une la comunidad 7 con 0, 1, 2, 4, 5, 6
- **L2 (puerta técnica)** · intermediación 0.009 · une la comunidad 12 con 0, 1, 2, 4, 5, 6
- **Guia de Arranque Proyecto v1.4 Diseno Cerrado** · intermediación 0.009 · une la comunidad 11 con 0, 1, 2, 4, 5, 8
- **Índice del conocimiento de Varios** · intermediación 0.008 · une la comunidad 0 con 1, 2, 4, 5, 6, 7
- **Fase 1 del mandato de agentes · Informe de cierre** · intermediación 0.008 · une la comunidad 4 con 0, 1, 2, 5, 6, 7
- **Plataforma y operaciones** · intermediación 0.007 · une la comunidad 9 con 0, 1, 3, 4, 6, 8

## Conexiones sorprendentes

Secciones de carpetas y comunidades distintas que tratan lo mismo y no se enlazan. Relación INFERIDA: compruébala.

- `DECISIONS.md` › D-005 — Aislamiento multi-cliente  ↔  `docs/06-seguridad-y-gobierno.md` › Multi-tenancy  [INFERIDA 0.85]
- `docs/fuentes/Guia_de_Arranque_Proyecto_v1.4_Diseno_Cerrado.md` › 4.1 Reintentos y operaciones duplicadas  ↔  `processes/catalog/P22-gestion-de-errores-y-reintentos.md` › 9. Entradas y salidas de cada tarea  [INFERIDA 0.85]
- `governance/legal/borradores/05-matriz-aprobaciones.md` › 4. Reglas de la aprobación  ↔  `knowledge/fuentes/registro.md` › ZAPIER-HITL  [INFERIDA 0.85]
- `governance/legal/borradores/06-politica-uso-ia.md` › 8. Alfabetización en IA (art. 4)  ↔  `knowledge/fuentes/registro.md` › RIA-ART4-ALFABETIZACION  [INFERIDA 0.85]
- `knowledge/estudios/2026-11-26-prospectos-pymes-alvaro/README.md` › Lista completa  ↔  `negocio/_texto/negocio/finanzas/modelos/2026-12-06-seleccion-mercado-y-plan.xlsx.md` › Hoja «Clientes»  [INFERIDA 0.85]
- `knowledge/plantillas/entregables/02-informe-diagnostico.md` › 3.5 Riesgo  ↔  `processes/templates/proceso-cliente.md` › 4. Riesgo  [INFERIDA 0.85]
- `DECISIONS.md` › D-056 — El proceso de referencia corre sobre la base de datos con una sola fuente de reglas  ↔  `docs/39-proceso-referencia.md` › P4 · Aprobación que pausa y reanuda, y parada (S6b)  [INFERIDA 0.85]
- `docs/27-finanzas.md` › 4. Modelo de precio y previsión de caja  ↔  `negocio/_texto/knowledge/administracion-finanzas/hojas/precio-y-caja.xlsx.md` › Hoja «Léeme»  [INFERIDA 0.85]
- `docs/28-auditoria-agentes.md` › Criterio  ↔  `knowledge/fuentes/registro.md` › ANTHROPIC-AGENTES  [INFERIDA 0.85]
- `docs/29-autonomia.md` › Niveles  ↔  `knowledge/fuentes/registro.md` › KNIGHT-NIVELES-AUTONOMIA  [INFERIDA 0.85]

## Comunidades

### 0 · processes/catalog · Auditoría de agentes y habilidades frente a los procesos (M-040) y 2026-12-06-seleccion-mercado-y-plan.xlsx

Cohesión 0.14 · 117 nodos: Auditoría de agentes y habilidades frente a los procesos (M-040); 2026-12-06-seleccion-mercado-y-plan.xlsx; Índice del conocimiento de Varios; P22 · Gestión de errores y reintentos; Catálogo de procesos P01–P38; Dependencias entre procesos; Mapa de autonomía por proceso, A0–A4 (M-045); P28 · Gestión de incidentes (y 109 más)

### 1 · claude/habilidades · CEO digital y Habilidades de los agentes

Cohesión 0.07 · 100 nodos: CEO digital; Habilidades de los agentes; Jefe comercial; Experto en asesorías, gestorías y despachos; Éxito de cliente; Administración; Experto en asesorías y despachos; CEO digital (y 92 más)

### 2 · servicios/clinicas-y-centros · Trabajo nocturno de Claude y Programa de Clínicas y centros

Cohesión 0.15 · 100 nodos: Trabajo nocturno de Claude; Programa de Clínicas y centros; Lista de terminado: Oficios; Plan de noches: los 17 programas del catálogo, familia a familia; Catálogo de herramientas de Varios; Lista de terminado: Clínicas y centros; Informe de la mañana · 05/12/2026; Informe de la mañana · 07/12/2026 (y 92 más)

### 3 · claude/habilidades · Legal y privacidad y Arquitecto de procesos

Cohesión 0.08 · 82 nodos: Legal y privacidad; Arquitecto de procesos; Jefe comercial; Director financiero; IA y evaluación; Seguridad; Arquitecto técnico; Plan y seguimiento (y 74 más)

### 4 · docs · Registro de decisiones y D-026 · Cada agente sirve a un proceso medido: de 34 se quedan 22

Cohesión 0.08 · 81 nodos: Registro de decisiones; D-026 · Cada agente sirve a un proceso medido: de 34 se quedan 22; Base de datos (D-023, propuesta); Fase 1 del mandato de agentes · Informe de cierre; Informe de la mañana · 29/11/2026; Informe de la mañana · 27/11/2026; Informe de la mañana · 28/11/2026; Identidad y roles: opciones para los socios y, más adelante, los clientes (S3a) (y 73 más)

### 5 · knowledge/plantillas · Varios · empresa-ia y Política de uso de inteligencia artificial de Varios · BORRADOR PARA ABOGADO

Cohesión 0.09 · 71 nodos: Varios · empresa-ia; Política de uso de inteligencia artificial de Varios · BORRADOR PARA ABOGADO; G0 (puerta de cliente); Servicios a medida; G6 (puerta de cliente); L0 (puerta técnica); Negocio; Lista de servicios a medida (y 63 más)

### 6 · knowledge/sectores · Registro de fuentes y Coordinación sectorial y seguros

Cohesión 0.08 · 65 nodos: Registro de fuentes; Coordinación sectorial y seguros; Catálogo de excepciones al abrir un siniestro; Normas para abrir un siniestro en una correduría; Finanzas: forma jurídica, facturación, precio y caja (D2); Paquete de dominio · seguros y corredurías; Glosario de siniestros; Coordinación sectorial y seguros (y 57 más)

### 7 · precedents/oficina · Propuesta de proceso de referencia: siniestros en corredurías y D-011 · Construir primero, clientes desde el 15/02/2027

Cohesión 0.15 · 62 nodos: Propuesta de proceso de referencia: siniestros en corredurías; D-011 · Construir primero, clientes desde el 15/02/2027; Conversaciones con Coordinación sectorial · Seguros; Guion de validación semanal: apertura de siniestros; Conversaciones con Arquitecto de procesos; Memoria de la oficina; Línea base y fichas de métricas · Atalaya; CCS · Consorcio de Compensación de Seguros: riesgos extraordinarios (y 54 más)

### 8 · claude/habilidades · Legal y privacidad y Responsable de cumplimiento normativo

Cohesión 0.09 · 53 nodos: Legal y privacidad; Responsable de cumplimiento normativo; Director financiero; P29 · Gestión de costes y capacidad; Especialista legal y privacidad; Propuestas; P27 · Gestión de proveedores y dependencias; Director financiero (CFO) (y 45 más)

### 9 · claude/habilidades · Backend y Arquitecto técnico

Cohesión 0.09 · 52 nodos: Backend; Arquitecto técnico; Plataforma y operaciones; IA y evaluación; Ingeniero de plataforma y operaciones (DevOps/SRE); Integraciones; Arquitecto de datos e IA; Especialista backend (y 44 más)

### 10 · processes/catalog · Experto en sanidad privada y Arquitecto de procesos

Cohesión 0.13 · 46 nodos: Experto en sanidad privada; Arquitecto de procesos; Arquitecto de procesos; Experto en servicios financieros no bancarios; Experto en logística y transporte; Experto en industria manufacturera; P33 · Diseño y validación TO-BE; INT-ATLAS · Atlas Evolución v1.1 · modelo operativo, procesos y despliegue (y 38 más)

### 11 · docs/atlas · Guia de Arranque Proyecto v1.4 Diseno Cerrado y Varios — repositorio maestro

Cohesión 0.24 · 42 nodos: Guia de Arranque Proyecto v1.4 Diseno Cerrado; Varios — repositorio maestro; Ejecucion agentes; Flujo ceo; Motor conocimiento obsidian; Marco Integral Legal Ciberseguridad IA Espana UE 2026-11-16; Calidad gobierno; Comunicaciones estados (y 34 más)

### 12 · precedents/oficina · Acta de protección de la IA y examen de 50 casos y Conversaciones con IA y evaluación

Cohesión 0.36 · 17 nodos: Acta de protección de la IA y examen de 50 casos; L2 (puerta técnica); Conversaciones con IA y evaluación; Reunión: IA y evaluación y Seguridad; Conversaciones con CEO digital; Conversaciones con Registro de decisiones; Plan de construcción · 18/11/2026 → 12/02/2027; Conversaciones con Bibliotecario (y 9 más)

### 13 · claude/habilidades · Diseño y experiencia y Diseñador de producto y experiencia (UX)

Cohesión 0.23 · 13 nodos: Diseño y experiencia; Diseñador de producto y experiencia (UX); LEY-ACCESIBILIDAD-11-2023 · Ley 11/2023 (accesibilidad de productos y servicios, transpone la Directiva (UE) 2019/882); Diseñador de producto y experiencia (UX); D-007 · Nombre provisional: Varios; NNG-HEURISTICAS · 10 heurísticas de usabilidad (Jakob Nielsen); W3C-WCAG22 · Web Content Accessibility Guidelines (WCAG) 2.2; Flujo y pantallas de una tarea (y 5 más)

### 14 · negocio/comercial · Estudios y Estudio de prospectos: automatización para pymes (Álvaro, noviembre de 2026)

Cohesión 0.7 · 5 nodos: Estudios; Estudio de prospectos: automatización para pymes (Álvaro, noviembre de 2026); Mercado; Comercial; Pipeline

## Huecos

- **Documentos sin ninguna relación** (2): `precedents/projects/2026-11-oficina-de-agentes.md`; `precedents/solutions/busqueda-texto-cerebro.md`
- **Decisiones que no cita ninguna sección** (2): D-008, D-055
- **Procesos sin especialista responsable** (0): ninguno
- **Fuentes registradas que nadie cita** (0): ninguna
- **Referencias rotas** (se citan pero no existen): D-044 ×30, P83 ×2, P84 ×2, P41 ×1, P42 ×1, P43 ×1, P87 ×1, P50 ×1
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

- **¿Por qué «Registro de fuentes» conecta la comunidad 6 con las comunidades 0, 1, 2, 4?**
  _Intermediación alta (0.086): es un puente entre temas._
- **¿Por qué «Trabajo nocturno de Claude» conecta la comunidad 2 con las comunidades 0, 1, 4, 5?**
  _Intermediación alta (0.066): es un puente entre temas._
- **¿Por qué «Registro de decisiones» conecta la comunidad 4 con las comunidades 0, 1, 2, 5?**
  _Intermediación alta (0.036): es un puente entre temas._
- **¿Se aprueba D-033 · Identidad: Keycloak autoalojado para el piloto; los roles siguen en la base de Varios? Sigue en propuesta y la citan 27 secciones.**
  _Una decisión en propuesta que ya sostiene mucho contenido._
- **¿Se aprueba D-027 · Cada proceso tiene un nivel de autonomía A0–A4 con techo y criterio? Sigue en propuesta y la citan 26 secciones.**
  _Una decisión en propuesta que ya sostiene mucho contenido._
- **¿Se aprueba D-019 · Calidad exigente, todo pasa por un socio y cada rechazo se rehace aprendiendo? Sigue en propuesta y la citan 25 secciones.**
  _Una decisión en propuesta que ya sostiene mucho contenido._
- **¿Deberían enlazarse «DECISIONS.md» y «docs/06-seguridad-y-gobierno.md»?**
  _Tratan lo mismo (relación INFERIDA 0.85) pero no se citan._
- **¿Deberían enlazarse «docs/fuentes/Guia_de_Arranque_Proyecto_v1.4_Diseno_Cerrado.md» y «processes/catalog/P22-gestion-de-errores-y-reintentos.md»?**
  _Tratan lo mismo (relación INFERIDA 0.85) pero no se citan._
- **¿Siguen vigentes D-008, D-055? Ningún documento las cita.**
  _Decisiones que nadie menciona._
- **¿Qué es D-044? Se menciona 30 veces pero no existe en el registro.**
  _Referencia rota._
- **¿Qué es P83? Se menciona 2 veces pero no existe en el registro.**
  _Referencia rota._

## Cómo usarlo

- En la oficina, cada agente recibe las secciones que encajan con su encargo **y lo conectado a ellas** (decisiones, procesos, fuentes y secciones relacionadas), con la etiqueta de confianza de cada relación.
- En local: `python3 tools/grafo.py consulta "pregunta"`, `camino "A" "B"` y `explica "X"`.
- Las relaciones INFERIDAS son pistas, no hechos: si una es buena, conviértela en un enlace en el documento y pasará a EXTRACTADA.
