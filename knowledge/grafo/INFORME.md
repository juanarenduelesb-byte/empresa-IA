<!-- Generado por tools/brain_build.py (tools/grafo.py). No editar a mano. -->
# Informe del grafo de conocimiento

Cómo está conectado el cerebro de Varios: qué sostiene todo, qué temas forman grupos, qué conecta temas distintos, qué falta y qué preguntas conviene hacerse. Se regenera con el cerebro (D-018); no forma parte del grafo.

## Resumen

- 7669 nodos: seccion 6705, documento 574, fuente 153, habilidad 65, decision 47, proceso 38, especialista 34, agente 34, puerta 12, departamento 7.
- 11115 relaciones: 56 % EXTRACTADAS (escritas en la fuente), 42 % INFERIDAS (temas compartidos, con puntuación) y 233 AMBIGUAS (para revisar).
- 21 comunidades de temas.

## Nodos centrales

Lo que más cosas conecta. Si cambia, cambia mucho.

1. **Registro de fuentes** (`knowledge/fuentes/registro.md`) · 270 conexiones
2. **Trabajo nocturno de Claude** (`docs/21-trabajo-nocturno.md`) · 197 conexiones
3. **Registro de decisiones** (`DECISIONS.md`) · 192 conexiones
4. **Índice del conocimiento de Varios** (`knowledge/INDEX.md`) · 127 conexiones
5. **L2 (puerta técnica)** · 126 conexiones
6. **D-011 · Construir primero, clientes desde el 15/02/2027** · 106 conexiones
7. **Fase 1 del mandato de agentes · Informe de cierre** (`docs/34-fase1-informe.md`) · 96 conexiones
8. **Guia de Arranque Proyecto v1.4 Diseno Cerrado** (`docs/fuentes/Guia_de_Arranque_Proyecto_v1.4_Diseno_Cerrado.md`) · 87 conexiones
9. **Catálogo de procesos P01–P38** (`processes/catalog/README.md`) · 85 conexiones
10. **Estudios** (`knowledge/estudios/README.md`) · 82 conexiones
11. **Varios · empresa-ia** (`CLAUDE.md`) · 73 conexiones
12. **P22 · Gestión de errores y reintentos** · 72 conexiones

## Puentes entre temas

Nodos por los que pasa el camino entre comunidades distintas (intermediación).

- **Registro de fuentes** · intermediación 0.078 · une la comunidad 0 con 1, 3, 4, 5, 6, 7
- **Trabajo nocturno de Claude** · intermediación 0.042 · une la comunidad 3 con 0, 1, 4, 5, 6, 7
- **Registro de decisiones** · intermediación 0.035 · une la comunidad 3 con 0, 1, 4, 5, 6, 7
- **L2 (puerta técnica)** · intermediación 0.028 · une la comunidad 13 con 0, 1, 3, 4, 5, 7
- **Habilidades de los agentes** · intermediación 0.022 · une la comunidad 1 con 2, 3, 4, 5, 6, 7
- **D-011 · Construir primero, clientes desde el 15/02/2027** · intermediación 0.018 · une la comunidad 5 con 0, 1, 3, 4, 6, 7
- **Índice del conocimiento de Varios** · intermediación 0.009 · une la comunidad 8 con 0, 1, 3, 4, 5, 6
- **Fase 1 del mandato de agentes · Informe de cierre** · intermediación 0.008 · une la comunidad 10 con 0, 1, 3, 4, 5, 6
- **Guia de Arranque Proyecto v1.4 Diseno Cerrado** · intermediación 0.008 · une la comunidad 12 con 1, 3, 4, 6, 7, 8
- **Estudios** · intermediación 0.007 · une la comunidad 6 con 0, 1, 3, 4, 5, 8

## Conexiones sorprendentes

Secciones de carpetas y comunidades distintas que tratan lo mismo y no se enlazan. Relación INFERIDA: compruébala.

- `DECISIONS.md` › D-005 — Aislamiento multi-cliente  ↔  `docs/06-seguridad-y-gobierno.md` › Multi-tenancy  [INFERIDA 0.85]
- `docs/fuentes/Guia_de_Arranque_Proyecto_v1.4_Diseno_Cerrado.md` › 4.1 Reintentos y operaciones duplicadas  ↔  `processes/catalog/P22-gestion-de-errores-y-reintentos.md` › 9. Entradas y salidas de cada tarea  [INFERIDA 0.85]
- `governance/legal/borradores/05-matriz-aprobaciones.md` › 4. Reglas de la aprobación  ↔  `knowledge/fuentes/registro.md` › ZAPIER-HITL  [INFERIDA 0.85]
- `governance/legal/borradores/06-politica-uso-ia.md` › 8. Alfabetización en IA (art. 4)  ↔  `knowledge/fuentes/registro.md` › RIA-ART4-ALFABETIZACION  [INFERIDA 0.85]
- `knowledge/agentes/comj.md` › Antes de una conversación de descubrimiento  ↔  `processes/examenes-puestos/comj/salidas/c2-B.md` › Comprobación del guion  [INFERIDA 0.85]
- `knowledge/plantillas/entregables/02-informe-diagnostico.md` › 3.5 Riesgo  ↔  `processes/templates/proceso-cliente.md` › 4. Riesgo  [INFERIDA 0.85]
- `precedents/oficina/chats/jefe-comercial.md` › 1.4 Campos de las 8 preguntas  ↔  `processes/referencia-seguros-apertura-siniestros/README.md` › Preguntas para la validación  [INFERIDA 0.85]
- `precedents/oficina/chats/jefe-comercial.md` › 3. Las 8 preguntas  ↔  `processes/referencia-seguros-apertura-siniestros/README.md` › Preguntas para la validación  [INFERIDA 0.85]
- `precedents/oficina/encargos/2026-11/2026-11-17-guion-de-validacion-semanal-apertura-de-siniestros-zmgmn.md` › 3. Las 8 preguntas  ↔  `processes/referencia-seguros-apertura-siniestros/README.md` › Preguntas para la validación  [INFERIDA 0.85]
- `precedents/oficina/encargos/2026-11/2026-11-17-guion-de-validacion-semanal-apertura-de-siniestros-zmgmn.md` › 1.4 Campos de las 8 preguntas  ↔  `processes/referencia-seguros-apertura-siniestros/README.md` › Preguntas para la validación  [INFERIDA 0.85]

## Comunidades

### 0 · knowledge/sectores · Registro de fuentes y Coordinación sectorial y seguros

Cohesión 0.06 · 95 nodos: Registro de fuentes; Coordinación sectorial y seguros; Experto en sanidad privada; Catálogo de excepciones al abrir un siniestro; Experto en servicios financieros no bancarios; Experto en logística y transporte; Experto en industria manufacturera; Biblioteca de precedentes (y 87 más)

### 1 · claude/habilidades · Jefe comercial y Habilidades de los agentes

Cohesión 0.07 · 85 nodos: Jefe comercial; Habilidades de los agentes; Plan y seguimiento; Experto en asesorías, gestorías y despachos; Coordinación sectorial · Seguros; Administración; Experto en asesorías y despachos; Especialista en contabilidad y facturación (y 77 más)

### 2 · claude/habilidades · Legal y privacidad y Arquitecto de procesos

Cohesión 0.09 · 82 nodos: Legal y privacidad; Arquitecto de procesos; Jefe comercial; Director financiero; IA y evaluación; Seguridad; Plan y seguimiento; Arquitecto técnico (y 74 más)

### 3 · docs · Trabajo nocturno de Claude y Registro de decisiones

Cohesión 0.09 · 77 nodos: Trabajo nocturno de Claude; Registro de decisiones; Base de datos (D-023, propuesta); Informe de la mañana · 28/11/2026; Informe de la mañana · 27/11/2026; Informe de la mañana · 29/11/2026; Identidad y roles: opciones para los socios y, más adelante, los clientes (S3a); Plan maestro: la empresa completa, sin que se escape nada (y 69 más)

### 4 · processes/runbooks · Auditoría de agentes y habilidades frente a los procesos (M-040) y Catálogo de procesos P01–P38

Cohesión 0.16 · 74 nodos: Auditoría de agentes y habilidades frente a los procesos (M-040); Catálogo de procesos P01–P38; Dependencias entre procesos; Mapa de autonomía por proceso, A0–A4 (M-045); P32 · Descubrimiento de procesos; Procesos y estados; P10 · Aprobación humana; P02 · Clasificación y triaje (y 66 más)

### 5 · precedents/oficina · D-011 · Construir primero, clientes desde el 15/02/2027 y Propuesta de proceso de referencia: siniestros en corredurías

Cohesión 0.13 · 65 nodos: D-011 · Construir primero, clientes desde el 15/02/2027; Propuesta de proceso de referencia: siniestros en corredurías; Conversaciones con Coordinación sectorial · Seguros; Conversaciones con Arquitecto de procesos; Guion de validación semanal: apertura de siniestros; Memoria de la oficina; Línea base y fichas de métricas · Atalaya; CCS · Consorcio de Compensación de Seguros: riesgos extraordinarios (y 57 más)

### 6 · servicios/clinicas-y-centros · Programa de Clínicas y centros y Informe de la mañana · 05/12/2026

Cohesión 0.16 · 63 nodos: Programa de Clínicas y centros; Informe de la mañana · 05/12/2026; Lista de terminado: Clínicas y centros; Informe de la mañana · 04/12/2026; Informe de la mañana · 07/12/2026; Informe de la mañana · 03/12/2026; Estudios; Plan de noches: los 17 programas del catálogo, familia a familia (y 55 más)

### 7 · processes/examenes-puestos · Arquitecto de procesos y Éxito de cliente

Cohesión 0.09 · 55 nodos: Arquitecto de procesos; Éxito de cliente; Arquitecto de procesos; Propuestas; Métricas; INT-ATLAS · Atlas Evolución v1.1 · modelo operativo, procesos y despliegue; Especialista en éxito de cliente; Especialista en propuestas y licitaciones (y 47 más)

### 8 · processes/catalog · Índice del conocimiento de Varios y P22 · Gestión de errores y reintentos

Cohesión 0.32 · 50 nodos: Índice del conocimiento de Varios; P22 · Gestión de errores y reintentos; P28 · Gestión de incidentes; Especialista en ciberseguridad; P22 · Gestión de errores y reintentos; P33 · Diseño y validación TO-BE; Director comercial; Especialista en calidad y riesgos (y 42 más)

### 9 · knowledge/plantillas · Varios · empresa-ia y Bibliotecario

Cohesión 0.11 · 50 nodos: Varios · empresa-ia; Bibliotecario; Calidad y riesgo; Bibliotecario / responsable de conocimiento; L0 (puerta técnica); Matriz de aprobaciones · BORRADOR; Plantillas de entregables al cliente (E1); G6 (puerta de cliente) (y 42 más)

### 10 · processes/examenes-puestos · Director financiero y D-026 · Cada agente sirve a un proceso medido: de 34 se quedan 22

Cohesión 0.11 · 47 nodos: Director financiero; D-026 · Cada agente sirve a un proceso medido: de 34 se quedan 22; Fase 1 del mandato de agentes · Informe de cierre; P29 · Gestión de costes y capacidad; Fase 1 · Mejoras y examen a ciegas de los puestos; D-047 · Umbrales iniciales para todas las métricas de los puestos; Director financiero (CFO); Finanzas: forma jurídica, facturación, precio y caja (D2) (y 39 más)

### 11 · processes/examenes-puestos · Backend y Plataforma y operaciones

Cohesión 0.09 · 43 nodos: Backend; Plataforma y operaciones; Arquitecto técnico; Ingeniero de plataforma y operaciones (DevOps/SRE); Seguridad; Especialista backend; Arquitecto técnico; Expedientes de siniestro abiertos: tabla, migración, endpoint y pruebas (y 35 más)

### 12 · docs/atlas · Guia de Arranque Proyecto v1.4 Diseno Cerrado y Inventario documental

Cohesión 0.26 · 41 nodos: Guia de Arranque Proyecto v1.4 Diseno Cerrado; Inventario documental; Varios — repositorio maestro; Ejecucion agentes; Flujo ceo; Motor conocimiento obsidian; Marco Integral Legal Ciberseguridad IA Espana UE 2026-11-16; 12 · Ciclo de vida de un proyecto con cliente (y 33 más)

### 13 · processes/examenes-puestos · Acta de protección de la IA y examen de 50 casos y Conversaciones con IA y evaluación

Cohesión 0.14 · 37 nodos: L2 (puerta técnica); Acta de protección de la IA y examen de 50 casos; Conversaciones con IA y evaluación; Proveedores; Reunión: IA y evaluación y Seguridad; 17 · Cerebro, conocimiento y procesos: auditoría e informe; Conversaciones con CEO digital; Plan de construcción · 18/11/2026 → 12/02/2027 (y 29 más)

### 14 · processes/examenes-puestos · Legal y privacidad y Responsable de cumplimiento normativo

Cohesión 0.16 · 26 nodos: Legal y privacidad; Responsable de cumplimiento normativo; Especialista legal y privacidad; Cumplimiento normativo; Negocio; Manifiesto; ¿Es de alto riesgo el sistema de apertura de siniestros? · Correduría Ejemplo, S.L.; Anexo de uso de inteligencia artificial · BORRADOR PARA ABOGADO (y 18 más)

### 15 · processes/examenes-puestos · Integraciones y Especialista en automatización

Cohesión 0.21 · 22 nodos: Integraciones; Especialista en automatización; Especialista en costes y proveedores; L3 (puerta técnica); Especialista en integraciones; Ficha de integración · Buzón de siniestros (Microsoft 365) · borrador; Integraciones (int) · Respuesta al encargo: credencial del portal y envío directo de partes; Propuesta · Parte en el portal de una aseguradora sin API (y 14 más)

### 16 · processes/examenes-puestos · IA y evaluación y Arquitecto de datos e IA

Cohesión 0.15 · 18 nodos: IA y evaluación; Arquitecto de datos e IA; Datos de prueba; Arquitecto de datos e IA; Datos de prueba (dat) · Respuesta al encargo sobre los 5 casos de reserva fallados; Informe de evaluación: instrucciones de extracción del parte, versión nueva frente a la anterior; Casos inventados · Riesgo extraordinario (posible vía Consorcio); Casos de prueba: riesgo extraordinario (posible Consorcio) (y 10 más)

### 17 · claude/habilidades · CEO digital y CEO digital

Cohesión 0.21 · 13 nodos: CEO digital; CEO digital; Responsable de decisiones y seguimiento; INT-GUIA · Guía de Arranque v1.4 (diseño cerrado); Demo de seguros: decisión del CEO; Protocolo: consultar el histórico antes de empezar; Demo de seguros: 3 fallos y qué hacer antes de esta tarde; Las cinco decisiones del CEO (y 5 más)

### 18 · claude/habilidades · Diseño y experiencia y Diseñador de producto y experiencia (UX)

Cohesión 0.26 · 12 nodos: Diseño y experiencia; Diseñador de producto y experiencia (UX); LEY-ACCESIBILIDAD-11-2023 · Ley 11/2023 (accesibilidad de productos y servicios, transpone la Directiva (UE) 2019/882); Diseñador de producto y experiencia (UX); Revisión de accesibilidad; NNG-HEURISTICAS · 10 heurísticas de usabilidad (Jakob Nielsen); W3C-WCAG22 · Web Content Accessibility Guidelines (WCAG) 2.2; Flujo y pantallas de una tarea (y 4 más)

### 19 · processes/examenes-puestos · Entrega del Bibliotecario · Condiciones generales «Hogar Plus» (inventadas) y Ficha y entrada en la wiki: Condiciones generales «Hogar Plus» (Aseguradora Ficticia del Norte)

Cohesión 0.4 · 5 nodos: Entrega del Bibliotecario · Condiciones generales «Hogar Plus» (inventadas); Ficha y entrada en la wiki: Condiciones generales «Hogar Plus» (Aseguradora Ficticia del Norte); Protocolo: guardar el conocimiento; Título; <título>

### 20 · processes/examenes-puestos · Resultados del examen de extracción: por qué no suma y Examen de extracción: por qué no cuadran las cifras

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

- **¿Por qué «Registro de fuentes» conecta la comunidad 0 con las comunidades 1, 3, 4, 5?**
  _Intermediación alta (0.078): es un puente entre temas._
- **¿Por qué «Trabajo nocturno de Claude» conecta la comunidad 3 con las comunidades 0, 1, 4, 5?**
  _Intermediación alta (0.042): es un puente entre temas._
- **¿Por qué «Registro de decisiones» conecta la comunidad 3 con las comunidades 0, 1, 4, 5?**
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
- **¿Qué es D-044? Se menciona 2 veces pero no existe en el registro.**
  _Referencia rota._

## Cómo usarlo

- En la oficina, cada agente recibe las secciones que encajan con su encargo **y lo conectado a ellas** (decisiones, procesos, fuentes y secciones relacionadas), con la etiqueta de confianza de cada relación.
- En local: `python3 tools/grafo.py consulta "pregunta"`, `camino "A" "B"` y `explica "X"`.
- Las relaciones INFERIDAS son pistas, no hechos: si una es buena, conviértela en un enlace en el documento y pasará a EXTRACTADA.
