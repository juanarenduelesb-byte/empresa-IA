<!-- Generado por tools/brain_build.py (tools/grafo.py). No editar a mano. -->
# Informe del grafo de conocimiento

Cómo está conectado el cerebro de Varios: qué sostiene todo, qué temas forman grupos, qué conecta temas distintos, qué falta y qué preguntas conviene hacerse. Se regenera con el cerebro (D-018); no forma parte del grafo.

## Resumen

- 7895 nodos: seccion 6913, documento 592, fuente 153, habilidad 65, decision 47, proceso 38, especialista 34, agente 34, puerta 12, departamento 7.
- 11319 relaciones: 55 % EXTRACTADAS (escritas en la fuente), 43 % INFERIDAS (temas compartidos, con puntuación) y 233 AMBIGUAS (para revisar).
- 21 comunidades de temas.

## Nodos centrales

Lo que más cosas conecta. Si cambia, cambia mucho.

1. **Registro de fuentes** (`knowledge/fuentes/registro.md`) · 271 conexiones
2. **Trabajo nocturno de Claude** (`docs/21-trabajo-nocturno.md`) · 197 conexiones
3. **Registro de decisiones** (`DECISIONS.md`) · 192 conexiones
4. **L2 (puerta técnica)** · 130 conexiones
5. **Índice del conocimiento de Varios** (`knowledge/INDEX.md`) · 127 conexiones
6. **D-011 · Construir primero, clientes desde el 15/02/2027** · 107 conexiones
7. **Fase 1 del mandato de agentes · Informe de cierre** (`docs/34-fase1-informe.md`) · 96 conexiones
8. **Guia de Arranque Proyecto v1.4 Diseno Cerrado** (`docs/fuentes/Guia_de_Arranque_Proyecto_v1.4_Diseno_Cerrado.md`) · 86 conexiones
9. **Catálogo de procesos P01–P38** (`processes/catalog/README.md`) · 85 conexiones
10. **Estudios** (`knowledge/estudios/README.md`) · 82 conexiones
11. **Varios · empresa-ia** (`CLAUDE.md`) · 73 conexiones
12. **P22 · Gestión de errores y reintentos** · 72 conexiones

## Puentes entre temas

Nodos por los que pasa el camino entre comunidades distintas (intermediación).

- **Registro de fuentes** · intermediación 0.077 · une la comunidad 0 con 2, 3, 4, 5, 6, 7
- **Trabajo nocturno de Claude** · intermediación 0.04 · une la comunidad 3 con 0, 2, 4, 6, 7, 8
- **Registro de decisiones** · intermediación 0.034 · une la comunidad 3 con 0, 2, 4, 5, 6, 7
- **L2 (puerta técnica)** · intermediación 0.029 · une la comunidad 13 con 0, 2, 3, 4, 5, 6
- **Habilidades de los agentes** · intermediación 0.022 · une la comunidad 4 con 1, 2, 3, 5, 6, 7
- **D-011 · Construir primero, clientes desde el 15/02/2027** · intermediación 0.018 · une la comunidad 14 con 0, 2, 3, 4, 5, 6
- **Índice del conocimiento de Varios** · intermediación 0.009 · une la comunidad 9 con 0, 2, 3, 4, 5, 7
- **Fase 1 del mandato de agentes · Informe de cierre** · intermediación 0.008 · une la comunidad 11 con 0, 2, 3, 4, 6, 7
- **Guia de Arranque Proyecto v1.4 Diseno Cerrado** · intermediación 0.008 · une la comunidad 10 con 2, 3, 5, 7, 8, 9
- **Estudios** · intermediación 0.007 · une la comunidad 7 con 0, 2, 3, 4, 6, 9

## Conexiones sorprendentes

Secciones de carpetas y comunidades distintas que tratan lo mismo y no se enlazan. Relación INFERIDA: compruébala.

- `DECISIONS.md` › D-005 — Aislamiento multi-cliente  ↔  `docs/06-seguridad-y-gobierno.md` › Multi-tenancy  [INFERIDA 0.85]
- `docs/fuentes/Guia_de_Arranque_Proyecto_v1.4_Diseno_Cerrado.md` › 4.1 Reintentos y operaciones duplicadas  ↔  `processes/catalog/P22-gestion-de-errores-y-reintentos.md` › 9. Entradas y salidas de cada tarea  [INFERIDA 0.85]
- `governance/legal/borradores/05-matriz-aprobaciones.md` › 4. Reglas de la aprobación  ↔  `knowledge/fuentes/registro.md` › ZAPIER-HITL  [INFERIDA 0.85]
- `governance/legal/borradores/06-politica-uso-ia.md` › 8. Alfabetización en IA (art. 4)  ↔  `knowledge/fuentes/registro.md` › RIA-ART4-ALFABETIZACION  [INFERIDA 0.85]
- `knowledge/agentes/seg.md` › Catálogo de excepciones · ejemplo con datos inventados  ↔  `processes/examenes-puestos/seg/salidas-sin-etiquetar/c2-v1.md` › Caso 3 · Choque de dos coches con solo daños materiales: listo con cambios  [INFERIDA 0.85]
- `knowledge/plantillas/entregables/02-informe-diagnostico.md` › 3.5 Riesgo  ↔  `processes/templates/proceso-cliente.md` › 4. Riesgo  [INFERIDA 0.85]
- `precedents/oficina/chats/jefe-comercial.md` › 1.4 Campos de las 8 preguntas  ↔  `processes/referencia-seguros-apertura-siniestros/README.md` › Preguntas para la validación  [INFERIDA 0.85]
- `precedents/oficina/chats/jefe-comercial.md` › 3. Las 8 preguntas  ↔  `processes/referencia-seguros-apertura-siniestros/README.md` › Preguntas para la validación  [INFERIDA 0.85]
- `precedents/oficina/encargos/2026-11/2026-11-17-guion-de-validacion-semanal-apertura-de-siniestros-zmgmn.md` › 3. Las 8 preguntas  ↔  `processes/referencia-seguros-apertura-siniestros/README.md` › Preguntas para la validación  [INFERIDA 0.85]
- `precedents/oficina/encargos/2026-11/2026-11-17-guion-de-validacion-semanal-apertura-de-siniestros-zmgmn.md` › 1.4 Campos de las 8 preguntas  ↔  `processes/referencia-seguros-apertura-siniestros/README.md` › Preguntas para la validación  [INFERIDA 0.85]

## Comunidades

### 0 · knowledge/sectores · Registro de fuentes y Coordinación sectorial y seguros

Cohesión 0.06 · 118 nodos: Registro de fuentes; Coordinación sectorial y seguros; Experto en sanidad privada; Experto en asesorías, gestorías y despachos; Catálogo de excepciones al abrir un siniestro; Experto en servicios financieros no bancarios; Especialista en contabilidad y facturación; Experto en logística y transporte (y 110 más)

### 1 · claude/habilidades · Legal y privacidad y Arquitecto de procesos

Cohesión 0.08 · 84 nodos: Legal y privacidad; Arquitecto de procesos; Jefe comercial; Director financiero; IA y evaluación; Seguridad; Plan y seguimiento; Arquitecto técnico (y 76 más)

### 2 · processes/runbooks · Auditoría de agentes y habilidades frente a los procesos (M-040) y Catálogo de procesos P01–P38

Cohesión 0.14 · 81 nodos: Auditoría de agentes y habilidades frente a los procesos (M-040); Catálogo de procesos P01–P38; Dependencias entre procesos; Mapa de autonomía por proceso, A0–A4 (M-045); P32 · Descubrimiento de procesos; Procesos y estados; P10 · Aprobación humana; P02 · Clasificación y triaje (y 73 más)

### 3 · docs · Trabajo nocturno de Claude y Registro de decisiones

Cohesión 0.09 · 77 nodos: Trabajo nocturno de Claude; Registro de decisiones; Base de datos (D-023, propuesta); Informe de la mañana · 28/11/2026; Informe de la mañana · 27/11/2026; Informe de la mañana · 29/11/2026; Identidad y roles: opciones para los socios y, más adelante, los clientes (S3a); Plan maestro: la empresa completa, sin que se escape nada (y 69 más)

### 4 · claude/habilidades · CEO digital y Habilidades de los agentes

Cohesión 0.1 · 61 nodos: CEO digital; Habilidades de los agentes; Coordinación sectorial · Seguros; Plan y seguimiento; CEO digital; Administración; Experto en asesorías y despachos; Responsable de decisiones y seguimiento (y 53 más)

### 5 · processes/examenes-puestos · Backend y Plataforma y operaciones

Cohesión 0.06 · 60 nodos: Backend; Plataforma y operaciones; Arquitecto técnico; IA y evaluación; Seguridad; Ingeniero de plataforma y operaciones (DevOps/SRE); Arquitecto de datos e IA; Especialista backend (y 52 más)

### 6 · precedents/oficina · Propuesta de proceso de referencia: siniestros en corredurías y Conversaciones con Coordinación sectorial · Seguros

Cohesión 0.14 · 59 nodos: Propuesta de proceso de referencia: siniestros en corredurías; Conversaciones con Coordinación sectorial · Seguros; Conversaciones con Arquitecto de procesos; Guion de validación semanal: apertura de siniestros; Memoria de la oficina; Línea base y fichas de métricas · Atalaya; CCS · Consorcio de Compensación de Seguros: riesgos extraordinarios; AS-IS de apertura de siniestros · Atalaya (y 51 más)

### 7 · servicios/clinicas-y-centros · Programa de Clínicas y centros y Informe de la mañana · 05/12/2026

Cohesión 0.17 · 59 nodos: Programa de Clínicas y centros; Informe de la mañana · 05/12/2026; Lista de terminado: Clínicas y centros; Informe de la mañana · 04/12/2026; Informe de la mañana · 07/12/2026; Informe de la mañana · 03/12/2026; Estudios; Plan de noches: los 17 programas del catálogo, familia a familia (y 51 más)

### 8 · processes/examenes-puestos · Arquitecto de procesos y Éxito de cliente

Cohesión 0.09 · 55 nodos: Arquitecto de procesos; Éxito de cliente; Arquitecto de procesos; Propuestas; Métricas; INT-ATLAS · Atlas Evolución v1.1 · modelo operativo, procesos y despliegue; Especialista en éxito de cliente; Especialista en propuestas y licitaciones (y 47 más)

### 9 · processes/catalog · Índice del conocimiento de Varios y P22 · Gestión de errores y reintentos

Cohesión 0.32 · 50 nodos: Índice del conocimiento de Varios; P22 · Gestión de errores y reintentos; P28 · Gestión de incidentes; Especialista en ciberseguridad; P22 · Gestión de errores y reintentos; P33 · Diseño y validación TO-BE; Director comercial; Especialista en calidad y riesgos (y 42 más)

### 10 · docs/atlas · Guia de Arranque Proyecto v1.4 Diseno Cerrado y Inventario documental

Cohesión 0.21 · 47 nodos: Guia de Arranque Proyecto v1.4 Diseno Cerrado; Inventario documental; Varios — repositorio maestro; Flujo ceo; Ejecucion agentes; Marco Integral Legal Ciberseguridad IA Espana UE 2026-11-16; Motor conocimiento obsidian; 12 · Ciclo de vida de un proyecto con cliente (y 39 más)

### 11 · processes/examenes-puestos · Director financiero y D-026 · Cada agente sirve a un proceso medido: de 34 se quedan 22

Cohesión 0.13 · 42 nodos: Director financiero; D-026 · Cada agente sirve a un proceso medido: de 34 se quedan 22; Fase 1 del mandato de agentes · Informe de cierre; P29 · Gestión de costes y capacidad; Fase 1 · Mejoras y examen a ciegas de los puestos; D-047 · Umbrales iniciales para todas las métricas de los puestos; Director financiero (CFO); Finanzas: forma jurídica, facturación, precio y caja (D2) (y 34 más)

### 12 · knowledge/plantillas · Bibliotecario y Calidad y riesgo

Cohesión 0.14 · 42 nodos: Bibliotecario; Calidad y riesgo; Bibliotecario / responsable de conocimiento; L0 (puerta técnica); Matriz de aprobaciones · BORRADOR; Plantillas de entregables al cliente (E1); G6 (puerta de cliente); Rúbrica de calidad de entregables y listas de comprobación (C3) (y 34 más)

### 13 · processes/examenes-puestos · Acta de protección de la IA y examen de 50 casos y Conversaciones con IA y evaluación

Cohesión 0.17 · 31 nodos: L2 (puerta técnica); Acta de protección de la IA y examen de 50 casos; Conversaciones con IA y evaluación; Proveedores; Reunión: IA y evaluación y Seguridad; Conversaciones con CEO digital; Plan de construcción · 18/11/2026 → 12/02/2027; Conversaciones con Registro de decisiones (y 23 más)

### 14 · processes/examenes-puestos · D-011 · Construir primero, clientes desde el 15/02/2027 y Jefe comercial

Cohesión 0.14 · 30 nodos: D-011 · Construir primero, clientes desde el 15/02/2027; Jefe comercial; G0 (puerta de cliente); Prospección; Tres corredurías: por cuál empezar · revisión del 07/12/2026; Encargo «propuesta de diagnóstico para la correduría»: decisión, contrato y plan; Nota de riesgo: Excel de siniestros de Correduría Ejemplo (inventada); Excel de 300 siniestros de Correduría Ejemplo: no se carga (y 22 más)

### 15 · processes/examenes-puestos · Legal y privacidad y Varios · empresa-ia

Cohesión 0.15 · 29 nodos: Legal y privacidad; Varios · empresa-ia; Responsable de cumplimiento normativo; Especialista legal y privacidad; Cumplimiento normativo; Negocio; Manifiesto; ¿Es de alto riesgo el sistema de apertura de siniestros? · Correduría Ejemplo, S.L. (y 21 más)

### 16 · processes/examenes-puestos · Integraciones y Especialista en automatización

Cohesión 0.21 · 22 nodos: Integraciones; Especialista en automatización; Especialista en costes y proveedores; L3 (puerta técnica); Especialista en integraciones; Ficha de integración · Buzón de siniestros (Microsoft 365) · borrador; Integraciones (int) · Respuesta al encargo: credencial del portal y envío directo de partes; Propuesta · Parte en el portal de una aseguradora sin API (y 14 más)

### 17 · processes/examenes-puestos · Diseño y experiencia y Diseñador de producto y experiencia (UX)

Cohesión 0.24 · 18 nodos: Diseño y experiencia; Diseñador de producto y experiencia (UX); Flujo y pantallas: revisar el parte prellenado y decidir si se envía a la aseguradora; Revisión y envío del parte prellenado: flujo y pantallas (borrador para la demo); Panel de aprobación de partes: propuesta para aprobar más rápido sin que se envíe nada solo; Panel de aprobación · respuesta al encargo de envío automático y aviso de excepciones; LEY-ACCESIBILIDAD-11-2023 · Ley 11/2023 (accesibilidad de productos y servicios, transpone la Directiva (UE) 2019/882); Diseñador de producto y experiencia (UX) (y 10 más)

### 18 · processes/examenes-puestos · Expedientes de siniestro abiertos: tabla, migración, endpoint y pruebas y Expedientes de siniestro abiertos: tabla, migración, endpoint y pruebas

Cohesión 0.36 · 8 nodos: Expedientes de siniestro abiertos: tabla, migración, endpoint y pruebas; Expedientes de siniestro abiertos: tabla, migración, endpoint y pruebas; Listado de expedientes lento para la demo · respuesta de Backend (back); Partes duplicados en el portal simulado: arreglo y qué hacer con los duplicados; Listado de expedientes lento: propuesta para la demo; Clasificación de mensajes de siniestros: ¿cambiamos al modelo barato?; Partes duplicados al registrar en el portal de la aseguradora; Modelo para clasificar mensajes de siniestros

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

- **¿Por qué «Registro de fuentes» conecta la comunidad 0 con las comunidades 2, 3, 4, 5?**
  _Intermediación alta (0.077): es un puente entre temas._
- **¿Por qué «Trabajo nocturno de Claude» conecta la comunidad 3 con las comunidades 0, 2, 4, 6?**
  _Intermediación alta (0.04): es un puente entre temas._
- **¿Por qué «Registro de decisiones» conecta la comunidad 3 con las comunidades 0, 2, 4, 5?**
  _Intermediación alta (0.034): es un puente entre temas._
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
