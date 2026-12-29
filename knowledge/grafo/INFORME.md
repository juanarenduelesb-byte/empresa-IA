<!-- Generado por tools/brain_build.py (tools/grafo.py). No editar a mano. -->
# Informe del grafo de conocimiento

Cómo está conectado el cerebro de Esclusa: qué sostiene todo, qué temas forman grupos, qué conecta temas distintos, qué falta y qué preguntas conviene hacerse. Se regenera con el cerebro (D-018); no forma parte del grafo.

## Resumen

- 7563 nodos: seccion 6595, documento 549, fuente 162, decision 67, habilidad 65, proceso 38, especialista 34, agente 34, puerta 12, departamento 7.
- 12042 relaciones: 58 % EXTRACTADAS (escritas en la fuente), 38 % INFERIDAS (temas compartidos, con puntuación) y 450 AMBIGUAS (para revisar).
- 17 comunidades de temas.

## Nodos centrales

Lo que más cosas conecta. Si cambia, cambia mucho.

1. **Trabajo nocturno de Claude** (`docs/21-trabajo-nocturno.md`) · 304 conexiones
2. **Registro de fuentes** (`knowledge/fuentes/registro.md`) · 290 conexiones
3. **Registro de decisiones** (`DECISIONS.md`) · 227 conexiones
4. **Índice del conocimiento de Esclusa** (`knowledge/INDEX.md`) · 125 conexiones
5. **Fase 1 del mandato de agentes · Informe de cierre** (`docs/34-fase1-informe.md`) · 106 conexiones
6. **Estudios** (`knowledge/estudios/README.md`) · 90 conexiones
7. **Guia de Arranque Proyecto v1.4 Diseno Cerrado** (`docs/fuentes/Guia_de_Arranque_Proyecto_v1.4_Diseno_Cerrado.md`) · 86 conexiones
8. **L2 (puerta técnica)** · 85 conexiones
9. **Catálogo de procesos P01–P38** (`processes/catalog/README.md`) · 85 conexiones
10. **Esclusa · empresa-IA** (`CLAUDE.md`) · 84 conexiones
11. **D-011 · Construir primero, clientes desde el 15/02/2027** · 83 conexiones
12. **P22 · Gestión de errores y reintentos** · 72 conexiones

## Puentes entre temas

Nodos por los que pasa el camino entre comunidades distintas (intermediación).

- **Registro de fuentes** · intermediación 0.084 · une la comunidad 2 con 0, 1, 3, 5, 6, 7
- **Trabajo nocturno de Claude** · intermediación 0.073 · une la comunidad 0 con 1, 2, 3, 5, 6, 7
- **Registro de decisiones** · intermediación 0.04 · une la comunidad 3 con 0, 1, 2, 5, 6, 7
- **Habilidades de los agentes** · intermediación 0.026 · une la comunidad 1 con 0, 3, 4, 5, 6, 8
- **L2 (puerta técnica)** · intermediación 0.009 · une la comunidad 14 con 0, 1, 2, 3, 5, 6
- **D-011 · Construir primero, clientes desde el 15/02/2027** · intermediación 0.009 · une la comunidad 6 con 0, 1, 2, 3, 5, 7
- **Índice del conocimiento de Esclusa** · intermediación 0.008 · une la comunidad 7 con 0, 1, 2, 3, 5, 6
- **Fase 1 del mandato de agentes · Informe de cierre** · intermediación 0.008 · une la comunidad 3 con 0, 1, 2, 5, 6, 7
- **Guia de Arranque Proyecto v1.4 Diseno Cerrado** · intermediación 0.007 · une la comunidad 10 con 0, 1, 2, 3, 5, 7
- **Estudios** · intermediación 0.005 · une la comunidad 9 con 0, 1, 2, 3, 5, 6

## Conexiones sorprendentes

Secciones de carpetas y comunidades distintas que tratan lo mismo y no se enlazan. Relación INFERIDA: compruébala.

- `DECISIONS.md` › D-005 — Aislamiento multi-cliente  ↔  `docs/06-seguridad-y-gobierno.md` › Multi-tenancy  [INFERIDA 0.85]
- `docs/40-esclusa-y-empresa-ia.md` › Diseño  ↔  `servicios/clinicas-y-centros/ESTILO.md` › Identidad  [INFERIDA 0.85]
- `docs/fuentes/Guia_de_Arranque_Proyecto_v1.4_Diseno_Cerrado.md` › 4.1 Reintentos y operaciones duplicadas  ↔  `processes/catalog/P22-gestion-de-errores-y-reintentos.md` › 9. Entradas y salidas de cada tarea  [INFERIDA 0.85]
- `docs/informes/semanas/2026-S6-conversacion.md` › Conversación de validación · para la semana del 4 al 8/01/2027  ↔  `precedents/oficina/encargos/2026-11/2026-11-17-guion-y-8-preguntas-de-validacion-semanal-aq2vk.md` › Encargo  [INFERIDA 0.85]
- `docs/informes/semanas/2026-S6-conversacion.md` › Conversación de validación · para la semana del 4 al 8/01/2027  ↔  `precedents/oficina/encargos/2026-11/2026-11-25-prepara-el-guion-y-las-8-preguntas-clave-para-la-c-lgxmr.md` › Encargo  [INFERIDA 0.85]
- `knowledge/estudios/2026-11-26-prospectos-pymes-alvaro/README.md` › Lista completa  ↔  `negocio/_texto/negocio/finanzas/modelos/2026-12-06-seleccion-mercado-y-plan.xlsx.md` › Hoja «Clientes»  [INFERIDA 0.85]
- `DECISIONS.md` › D-046 — El Director financiero es el jefe de Administración  ↔  `knowledge/agentes/admj.md` › Administración  [INFERIDA 0.85]
- `DECISIONS.md` › D-056 — El proceso de referencia corre sobre la base de datos con una sola fuente de reglas  ↔  `docs/39-proceso-referencia.md` › P4 · Aprobación que pausa y reanuda, y parada (S6b)  [INFERIDA 0.85]
- `docs/27-finanzas.md` › 4. Modelo de precio y previsión de caja  ↔  `negocio/_texto/knowledge/administracion-finanzas/hojas/precio-y-caja.xlsx.md` › Hoja «Léeme»  [INFERIDA 0.85]
- `docs/28-auditoria-agentes.md` › Criterio  ↔  `knowledge/fuentes/registro.md` › ANTHROPIC-AGENTES  [INFERIDA 0.85]

## Comunidades

### 0 · servicios/clinicas-y-centros · Trabajo nocturno de Claude y Programa de Clínicas y centros

Cohesión 0.11 · 119 nodos: Trabajo nocturno de Claude; Programa de Clínicas y centros; Lista de terminado: Oficios; Plan de noches: los 17 programas del catálogo, familia a familia; Catálogo de herramientas de Esclusa; Lista de terminado: Clínicas y centros; Informe de la mañana · 05/12/2026; Informe de la mañana · 07/12/2026 (y 111 más)

### 1 · claude/habilidades · Habilidades de los agentes y Jefe comercial

Cohesión 0.06 · 115 nodos: Habilidades de los agentes; Jefe comercial; Experto en asesorías, gestorías y despachos; Director financiero; Éxito de cliente; Administración; P29 · Gestión de costes y capacidad; Plan y seguimiento (y 107 más)

### 2 · docs · Registro de fuentes y Esclusa · empresa-IA

Cohesión 0.06 · 105 nodos: Registro de fuentes; Esclusa · empresa-IA; Plan maestro: la empresa completa, sin que se escape nada; Catálogo de excepciones al abrir un siniestro; Política de uso de inteligencia artificial de Varios · BORRADOR PARA ABOGADO; Normas para abrir un siniestro en una correduría; G0 (puerta de cliente); Servicios a medida (y 97 más)

### 3 · docs · Registro de decisiones y D-026 · Cada agente sirve a un proceso medido: de 34 se quedan 22

Cohesión 0.06 · 93 nodos: Registro de decisiones; D-026 · Cada agente sirve a un proceso medido: de 34 se quedan 22; Base de datos (D-023, propuesta); Fase 1 del mandato de agentes · Informe de cierre; Informe de la mañana · 27/11/2026; Informe de la mañana · 29/11/2026; Informe de la mañana · 28/11/2026; Identidad y roles: opciones para los socios y, más adelante, los clientes (S3a) (y 85 más)

### 4 · claude/habilidades · Legal y privacidad y Arquitecto de procesos

Cohesión 0.09 · 80 nodos: Legal y privacidad; Arquitecto de procesos; Jefe comercial; Director financiero; IA y evaluación; Seguridad; Arquitecto técnico; Plan y seguimiento (y 72 más)

### 5 · docs · Auditoría de agentes y habilidades frente a los procesos (M-040) y 2026-12-06-seleccion-mercado-y-plan.xlsx

Cohesión 0.17 · 74 nodos: Auditoría de agentes y habilidades frente a los procesos (M-040); 2026-12-06-seleccion-mercado-y-plan.xlsx; Catálogo de procesos P01–P38; Mapa de autonomía por proceso, A0–A4 (M-045); Dependencias entre procesos; P32 · Descubrimiento de procesos; P31 · Calificación de oportunidad; Procesos y estados (y 66 más)

### 6 · precedents/oficina · Propuesta de proceso de referencia: siniestros en corredurías y D-011 · Construir primero, clientes desde el 15/02/2027

Cohesión 0.16 · 60 nodos: Propuesta de proceso de referencia: siniestros en corredurías; D-011 · Construir primero, clientes desde el 15/02/2027; Conversaciones con Coordinación sectorial · Seguros; Guion de validación semanal: apertura de siniestros; Conversaciones con Arquitecto de procesos; Memoria de la oficina; Línea base y fichas de métricas · Atalaya; CCS · Consorcio de Compensación de Seguros: riesgos extraordinarios (y 52 más)

### 7 · processes/catalog · Índice del conocimiento de Esclusa y P22 · Gestión de errores y reintentos

Cohesión 0.28 · 53 nodos: Índice del conocimiento de Esclusa; P22 · Gestión de errores y reintentos; P28 · Gestión de incidentes; P22 · Gestión de errores y reintentos; P33 · Diseño y validación TO-BE; Especialista en calidad y riesgos; P32 · Descubrimiento de procesos; P11 · Entrega y cierre (y 45 más)

### 8 · claude/habilidades · Backend y Especialista en ciberseguridad

Cohesión 0.1 · 51 nodos: Backend; Especialista en ciberseguridad; Plataforma y operaciones; IA y evaluación; Arquitecto técnico; Ingeniero de plataforma y operaciones (DevOps/SRE); Integraciones; Arquitecto de datos e IA (y 43 más)

### 9 · negocio/comercial · Estudios y Objeciones: qué hay detrás y cómo responder sin presionar

Cohesión 0.12 · 49 nodos: Estudios; Objeciones: qué hay detrás y cómo responder sin presionar; Kit para la primera conversación con clientes; Guía de voz; Plantillas; Diagnóstico rápido: una hora en el negocio; Hojas de una página; Propuesta de una página (taller o centro) (y 41 más)

### 10 · docs/atlas · Guia de Arranque Proyecto v1.4 Diseno Cerrado y Inventario documental

Cohesión 0.24 · 44 nodos: Guia de Arranque Proyecto v1.4 Diseno Cerrado; Inventario documental; Esclusa · empresa-IA, repositorio maestro; Ejecucion agentes; Flujo ceo; Motor conocimiento obsidian; Marco Integral Legal Ciberseguridad IA Espana UE 2026-11-16; 12 · Ciclo de vida de un proyecto con cliente (y 36 más)

### 11 · knowledge/sectores · Coordinación sectorial y seguros y Legal y privacidad

Cohesión 0.13 · 43 nodos: Coordinación sectorial y seguros; Legal y privacidad; Responsable de cumplimiento normativo; Experto en sanidad privada; Especialista legal y privacidad; Experto en servicios financieros no bancarios; Experto en industria manufacturera; Experto en logística y transporte (y 35 más)

### 12 · knowledge/plantillas · Arquitecto de procesos y Arquitecto de procesos

Cohesión 0.15 · 32 nodos: Arquitecto de procesos; Arquitecto de procesos; Calidad y riesgo; INT-ATLAS · Atlas Evolución v1.1 · modelo operativo, procesos y despliegue; G2 (puerta de cliente); G1 (puerta de cliente); Responsable de implantación de clientes; Plantillas de entregables al cliente (E1) (y 24 más)

### 13 · claude/habilidades · CEO digital y CEO digital

Cohesión 0.16 · 18 nodos: CEO digital; CEO digital; Bibliotecario; Responsable de decisiones y seguimiento; Bibliotecario / responsable de conocimiento; INT-GUIA · Guía de Arranque v1.4 (diseño cerrado); D-006 · Primer proceso piloto; Las cinco decisiones del CEO (y 10 más)

### 14 · precedents/oficina · Acta de protección de la IA y examen de 50 casos y Conversaciones con IA y evaluación

Cohesión 0.43 · 14 nodos: Acta de protección de la IA y examen de 50 casos; L2 (puerta técnica); Conversaciones con IA y evaluación; Reunión: IA y evaluación y Seguridad; Conversaciones con CEO digital; Plan de construcción · 18/11/2026 → 12/02/2027; Conversaciones con Registro de decisiones; Conversaciones con Plan y seguimiento (y 6 más)

### 15 · claude/habilidades · Diseño y experiencia y Diseñador de producto y experiencia (UX)

Cohesión 0.26 · 12 nodos: Diseño y experiencia; Diseñador de producto y experiencia (UX); LEY-ACCESIBILIDAD-11-2023 · Ley 11/2023 (accesibilidad de productos y servicios, transpone la Directiva (UE) 2019/882); Diseñador de producto y experiencia (UX); NNG-HEURISTICAS · 10 heurísticas de usabilidad (Jakob Nielsen); W3C-WCAG22 · Web Content Accessibility Guidelines (WCAG) 2.2; Flujo y pantallas de una tarea; Prueba de usabilidad (y 4 más)

### 16 · negocio/_texto · hoja-taller.pdf y hoja-peluqueria.pdf

Cohesión 1.0 · 4 nodos: hoja-taller.pdf; hoja-peluqueria.pdf; hoja-bar.pdf; hoja-visita.pdf

## Huecos

- **Documentos sin ninguna relación** (2): `precedents/projects/2026-11-oficina-de-agentes.md`; `precedents/solutions/busqueda-texto-cerebro.md`
- **Decisiones que no cita ninguna sección** (2): D-008, D-055
- **Procesos sin especialista responsable** (0): ninguno
- **Fuentes registradas que nadie cita** (0): ninguna
- **Referencias rotas** (se citan pero no existen): D-044 ×35, P83 ×2, P84 ×2, D-069 ×1, P41 ×1, P42 ×1, P43 ×1, P87 ×1, P50 ×1
- **Enlaces ambiguos** (un nombre de archivo con varios destinos): 20
  - `docs/34-fase1-informe.md` → `README.md`
  - `docs/34-fase1-informe.md` → `claude/habilidades/README.md`
  - `docs/34-fase1-informe.md` → `docs/atlas/README.md`
  - `docs/34-fase1-informe.md` → `docs/fuentes/aeat/README.md`
  - `docs/34-fase1-informe.md` → `docs/fuentes/sepa/README.md`
  - `docs/34-fase1-informe.md` → `docs/informes/README.md`
  - `docs/34-fase1-informe.md` → `docs/informes/semanas/README.md`
  - `docs/34-fase1-informe.md` → `governance/README.md`
  - `docs/34-fase1-informe.md` → `governance/legal/borradores/README.md`
  - `docs/34-fase1-informe.md` → `governance/socios/README.md`

## Preguntas sugeridas

_Preguntas que este grafo ayuda a responder o que conviene decidir:_

- **¿Por qué «Registro de fuentes» conecta la comunidad 2 con las comunidades 0, 1, 3, 5?**
  _Intermediación alta (0.084): es un puente entre temas._
- **¿Por qué «Trabajo nocturno de Claude» conecta la comunidad 0 con las comunidades 1, 2, 3, 5?**
  _Intermediación alta (0.073): es un puente entre temas._
- **¿Por qué «Registro de decisiones» conecta la comunidad 3 con las comunidades 0, 1, 2, 5?**
  _Intermediación alta (0.04): es un puente entre temas._
- **¿Se aprueba D-019 · Calidad exigente, todo pasa por un socio y cada rechazo se rehace aprendiendo? Sigue en propuesta y la citan 28 secciones.**
  _Una decisión en propuesta que ya sostiene mucho contenido._
- **¿Se aprueba D-033 · Identidad: Keycloak autoalojado para el piloto; los roles siguen en la base de Varios? Sigue en propuesta y la citan 28 secciones.**
  _Una decisión en propuesta que ya sostiene mucho contenido._
- **¿Se aprueba D-027 · Cada proceso tiene un nivel de autonomía A0–A4 con techo y criterio? Sigue en propuesta y la citan 27 secciones.**
  _Una decisión en propuesta que ya sostiene mucho contenido._
- **¿Deberían enlazarse «DECISIONS.md» y «docs/06-seguridad-y-gobierno.md»?**
  _Tratan lo mismo (relación INFERIDA 0.85) pero no se citan._
- **¿Deberían enlazarse «docs/40-esclusa-y-empresa-ia.md» y «servicios/clinicas-y-centros/ESTILO.md»?**
  _Tratan lo mismo (relación INFERIDA 0.85) pero no se citan._
- **¿Siguen vigentes D-008, D-055? Ningún documento las cita.**
  _Decisiones que nadie menciona._
- **¿Qué es D-044? Se menciona 35 veces pero no existe en el registro.**
  _Referencia rota._
- **¿Qué es P83? Se menciona 2 veces pero no existe en el registro.**
  _Referencia rota._

## Cómo usarlo

- En la oficina, cada agente recibe las secciones que encajan con su encargo **y lo conectado a ellas** (decisiones, procesos, fuentes y secciones relacionadas), con la etiqueta de confianza de cada relación.
- En local: `python3 tools/grafo.py consulta "pregunta"`, `camino "A" "B"` y `explica "X"`.
- Las relaciones INFERIDAS son pistas, no hechos: si una es buena, conviértela en un enlace en el documento y pasará a EXTRACTADA.
