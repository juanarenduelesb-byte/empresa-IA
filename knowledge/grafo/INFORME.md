<!-- Generado por tools/brain_build.py (tools/grafo.py). No editar a mano. -->
# Informe del grafo de conocimiento

Cómo está conectado el cerebro de Varios: qué sostiene todo, qué temas forman grupos, qué conecta temas distintos, qué falta y qué preguntas conviene hacerse. Se regenera con el cerebro (D-018); no forma parte del grafo.

## Resumen

- 9788 nodos: seccion 8676, documento 708, fuente 158, habilidad 65, decision 56, proceso 38, especialista 34, agente 34, puerta 12, departamento 7.
- 14834 relaciones: 50 % EXTRACTADAS (escritas en la fuente), 48 % INFERIDAS (temas compartidos, con puntuación) y 412 AMBIGUAS (para revisar).
- 21 comunidades de temas.

## Nodos centrales

Lo que más cosas conecta. Si cambia, cambia mucho.

1. **Registro de fuentes** (`knowledge/fuentes/registro.md`) · 298 conexiones
2. **Trabajo nocturno de Claude** (`docs/21-trabajo-nocturno.md`) · 263 conexiones
3. **Registro de decisiones** (`DECISIONS.md`) · 212 conexiones
4. **L2 (puerta técnica)** · 160 conexiones
5. **D-011 · Construir primero, clientes desde el 15/02/2027** · 135 conexiones
6. **Índice del conocimiento de Varios** (`knowledge/INDEX.md`) · 127 conexiones
7. **Fase 1 del mandato de agentes · Informe de cierre** (`docs/34-fase1-informe.md`) · 104 conexiones
8. **Estudios** (`knowledge/estudios/README.md`) · 89 conexiones
9. **Catálogo de procesos P01–P38** (`processes/catalog/README.md`) · 85 conexiones
10. **Guia de Arranque Proyecto v1.4 Diseno Cerrado** (`docs/fuentes/Guia_de_Arranque_Proyecto_v1.4_Diseno_Cerrado.md`) · 84 conexiones
11. **Varios · empresa-ia** (`CLAUDE.md`) · 81 conexiones
12. **P22 · Gestión de errores y reintentos** · 77 conexiones

## Puentes entre temas

Nodos por los que pasa el camino entre comunidades distintas (intermediación).

- **Registro de fuentes** · intermediación 0.073 · une la comunidad 1 con 0, 2, 3, 5, 6, 7
- **Trabajo nocturno de Claude** · intermediación 0.049 · une la comunidad 3 con 0, 1, 2, 5, 6, 7
- **L2 (puerta técnica)** · intermediación 0.033 · une la comunidad 13 con 0, 1, 2, 3, 5, 6
- **Registro de decisiones** · intermediación 0.03 · une la comunidad 5 con 0, 1, 2, 3, 6, 7
- **Habilidades de los agentes** · intermediación 0.02 · une la comunidad 2 con 0, 3, 4, 6, 7, 8
- **D-011 · Construir primero, clientes desde el 15/02/2027** · intermediación 0.019 · une la comunidad 9 con 0, 1, 2, 3, 5, 6
- **Índice del conocimiento de Varios** · intermediación 0.007 · une la comunidad 0 con 1, 2, 3, 5, 7, 8
- **Fase 1 del mandato de agentes · Informe de cierre** · intermediación 0.007 · une la comunidad 9 con 0, 1, 2, 3, 5, 6
- **Estudios** · intermediación 0.006 · une la comunidad 19 con 0, 1, 2, 3, 5, 6
- **Legal y privacidad** · intermediación 0.006 · une la comunidad 15 con 0, 1, 2, 4, 6, 7

## Conexiones sorprendentes

Secciones de carpetas y comunidades distintas que tratan lo mismo y no se enlazan. Relación INFERIDA: compruébala.

- `DECISIONS.md` › D-005 — Aislamiento multi-cliente  ↔  `docs/06-seguridad-y-gobierno.md` › Multi-tenancy  [INFERIDA 0.85]
- `docs/fuentes/Guia_de_Arranque_Proyecto_v1.4_Diseno_Cerrado.md` › 4.1 Reintentos y operaciones duplicadas  ↔  `processes/catalog/P22-gestion-de-errores-y-reintentos.md` › 9. Entradas y salidas de cada tarea  [INFERIDA 0.85]
- `governance/legal/borradores/05-matriz-aprobaciones.md` › 4. Reglas de la aprobación  ↔  `knowledge/fuentes/registro.md` › ZAPIER-HITL  [INFERIDA 0.85]
- `governance/legal/borradores/06-politica-uso-ia.md` › 8. Alfabetización en IA (art. 4)  ↔  `knowledge/fuentes/registro.md` › RIA-ART4-ALFABETIZACION  [INFERIDA 0.85]
- `knowledge/agentes/seg.md` › Catálogo de excepciones · ejemplo con datos inventados  ↔  `processes/examenes-puestos/seg/salidas/c2-A.md` › Caso 3 · Choque de dos coches con solo daños materiales: listo con cambios  [INFERIDA 0.85]
- `knowledge/plantillas/entregables/02-informe-diagnostico.md` › 3.5 Riesgo  ↔  `processes/templates/proceso-cliente.md` › 4. Riesgo  [INFERIDA 0.85]
- `precedents/oficina/chats/jefe-comercial.md` › 1.4 Campos de las 8 preguntas  ↔  `processes/referencia-seguros-apertura-siniestros/README.md` › Preguntas para la validación  [INFERIDA 0.85]
- `precedents/oficina/chats/jefe-comercial.md` › 3. Las 8 preguntas  ↔  `processes/referencia-seguros-apertura-siniestros/README.md` › Preguntas para la validación  [INFERIDA 0.85]
- `precedents/oficina/encargos/2026-11/2026-11-17-guion-de-validacion-semanal-apertura-de-siniestros-zmgmn.md` › 3. Las 8 preguntas  ↔  `processes/referencia-seguros-apertura-siniestros/README.md` › Preguntas para la validación  [INFERIDA 0.85]
- `precedents/oficina/encargos/2026-11/2026-11-17-guion-de-validacion-semanal-apertura-de-siniestros-zmgmn.md` › 1.4 Campos de las 8 preguntas  ↔  `processes/referencia-seguros-apertura-siniestros/README.md` › Preguntas para la validación  [INFERIDA 0.85]

## Comunidades

### 0 · processes/catalog · Auditoría de agentes y habilidades frente a los procesos (M-040) y P22 · Gestión de errores y reintentos

Cohesión 0.14 · 122 nodos: Auditoría de agentes y habilidades frente a los procesos (M-040); P22 · Gestión de errores y reintentos; Índice del conocimiento de Varios; Catálogo de procesos P01–P38; Dependencias entre procesos; Mapa de autonomía por proceso, A0–A4 (M-045); P28 · Gestión de incidentes; CEO digital (y 114 más)

### 1 · knowledge/sectores · Registro de fuentes y Coordinación sectorial y seguros

Cohesión 0.06 · 111 nodos: Registro de fuentes; Coordinación sectorial y seguros; Experto en asesorías, gestorías y despachos; Experto en sanidad privada; Catálogo de excepciones al abrir un siniestro; Experto en servicios financieros no bancarios; Experto en industria manufacturera; 17 · Cerebro, conocimiento y procesos: auditoría e informe (y 103 más)

### 2 · processes/examenes-puestos · Varios · empresa-ia y Jefe comercial

Cohesión 0.06 · 110 nodos: Varios · empresa-ia; Jefe comercial; Éxito de cliente; Habilidades de los agentes; Plan y seguimiento; CEO digital; Propuestas; Métricas (y 102 más)

### 3 · servicios/clinicas-y-centros · Trabajo nocturno de Claude y Programa de Clínicas y centros

Cohesión 0.13 · 108 nodos: Trabajo nocturno de Claude; Programa de Clínicas y centros; Lista de terminado: Oficios; Plan de noches: los 17 programas del catálogo, familia a familia; Catálogo de herramientas de Varios; Lista de terminado: Clínicas y centros; Informe de la mañana · 05/12/2026; Informe de la mañana · 07/12/2026 (y 100 más)

### 4 · claude/habilidades · Legal y privacidad y Arquitecto de procesos

Cohesión 0.09 · 84 nodos: Legal y privacidad; Arquitecto de procesos; Jefe comercial; Seguridad; Director financiero; Separar hecho, hipótesis y propuesta; Coordinación sectorial · Seguros; IA y evaluación (y 76 más)

### 5 · docs · Registro de decisiones y Base de datos (D-023, propuesta)

Cohesión 0.07 · 61 nodos: Registro de decisiones; Base de datos (D-023, propuesta); Informe de la mañana · 27/11/2026; Identidad y roles: opciones para los socios y, más adelante, los clientes (S3a); Plan maestro: la empresa completa, sin que se escape nada; Informe de la mañana · 26/11/2026; Servicios a medida; Plan de trabajo diario · 26/11/2026 → 28/02/2027 (y 53 más)

### 6 · precedents/oficina · Propuesta de proceso de referencia: siniestros en corredurías y Conversaciones con Coordinación sectorial · Seguros

Cohesión 0.14 · 60 nodos: Propuesta de proceso de referencia: siniestros en corredurías; Conversaciones con Coordinación sectorial · Seguros; Conversaciones con Arquitecto de procesos; Guion de validación semanal: apertura de siniestros; Memoria de la oficina; Línea base y fichas de métricas · Atalaya; AS-IS de apertura de siniestros · Atalaya; CCS · Consorcio de Compensación de Seguros: riesgos extraordinarios (y 52 más)

### 7 · processes/examenes-puestos · Director financiero y Contabilidad y facturación

Cohesión 0.09 · 49 nodos: Director financiero; Contabilidad y facturación; P29 · Gestión de costes y capacidad; D-047 · Umbrales iniciales para todas las métricas de los puestos; Especialista en contabilidad y facturación; Director financiero (CFO); Especialista en costes y proveedores; Margen del diagnóstico para Correduría Ejemplo, S.L. (inventada) (y 41 más)

### 8 · processes/examenes-puestos · Experto en asesorías y despachos y Experto en industria

Cohesión 0.12 · 49 nodos: Experto en asesorías y despachos; Experto en industria; Experto en sanidad privada; Experto en logística; Coordinación sectorial · Seguros; P31 · Calificación de oportunidad; Guía de descubrimiento: no conformidades en Metalúrgica Ejemplo, S.A.; Contexto del sector para el descubrimiento de citas y recordatorios: Clínica Dental Ejemplo (inventada) (y 41 más)

### 9 · processes/examenes-puestos · D-011 · Construir primero, clientes desde el 15/02/2027 y Fase 1 · Mejoras y examen a ciegas de los puestos

Cohesión 0.13 · 48 nodos: D-011 · Construir primero, clientes desde el 15/02/2027; Fase 1 · Mejoras y examen a ciegas de los puestos; Administración; D-026 · Cada agente sirve a un proceso medido: de 34 se quedan 22; Fase 1 del mandato de agentes · Informe de cierre; Examen a ciegas de los 22 puestos (X7); Forma jurídica: trámites, orden, responsables y preguntas al gestor; D-046 · El Director financiero es el jefe de Administración (y 40 más)

### 10 · processes/examenes-puestos · Backend y Plataforma y operaciones

Cohesión 0.09 · 45 nodos: Backend; Plataforma y operaciones; Arquitecto técnico; Seguridad; Ingeniero de plataforma y operaciones (DevOps/SRE); Expedientes de siniestro abiertos: tabla, migración, endpoint y pruebas; Expedientes de siniestro abiertos: tabla, migración, endpoint y pruebas; Plan de copias y restauración · base de datos del piloto (y 37 más)

### 11 · docs/atlas · Guia de Arranque Proyecto v1.4 Diseno Cerrado y Inventario documental

Cohesión 0.25 · 44 nodos: Guia de Arranque Proyecto v1.4 Diseno Cerrado; Inventario documental; Varios — repositorio maestro; Atlas Evolucion v1.1 Modelo Operativo Procesos y Despliegue; Ejecucion agentes; Flujo ceo; Marco Integral Legal Ciberseguridad IA Espana UE 2026-11-16; Motor conocimiento obsidian (y 36 más)

### 12 · knowledge/plantillas · Bibliotecario y Calidad y riesgo

Cohesión 0.14 · 40 nodos: Bibliotecario; Calidad y riesgo; Bibliotecario / responsable de conocimiento; G6 (puerta de cliente); L0 (puerta técnica); Matriz de aprobaciones · BORRADOR; Plantillas de entregables al cliente (E1); Rúbrica de calidad de entregables y listas de comprobación (C3) (y 32 más)

### 13 · processes/examenes-puestos · Acta de protección de la IA y examen de 50 casos y Conversaciones con IA y evaluación

Cohesión 0.13 · 40 nodos: L2 (puerta técnica); Acta de protección de la IA y examen de 50 casos; Conversaciones con IA y evaluación; Proveedores; Reunión: IA y evaluación y Seguridad; Conversaciones con CEO digital; Plan de construcción · 18/11/2026 → 12/02/2027; D-012 · Las propuestas de cambios de Claude se aceptan solas (y 32 más)

### 14 · processes/catalog · P32 · Descubrimiento de procesos y Arquitecto de procesos

Cohesión 0.21 · 31 nodos: P32 · Descubrimiento de procesos; Arquitecto de procesos; P33 · Diseño y validación TO-BE; Arquitecto de procesos; G1 (puerta de cliente); INT-ATLAS · Atlas Evolución v1.1 · modelo operativo, procesos y despliegue; P33 · Diseño y validación TO-BE; D-027 · Cada proceso tiene un nivel de autonomía A0–A4 con techo y criterio (y 23 más)

### 15 · processes/examenes-puestos · Legal y privacidad y Responsable de cumplimiento normativo

Cohesión 0.18 · 26 nodos: Legal y privacidad; Responsable de cumplimiento normativo; Especialista legal y privacidad; Política de uso de inteligencia artificial de Varios · BORRADOR PARA ABOGADO; ¿Es de alto riesgo el sistema de apertura de siniestros? · Correduría Ejemplo, S.L.; Cumplimiento normativo; ¿Es de alto riesgo el sistema de apertura de siniestros? Respuesta razonada para revisar con el abogado; Registro de actividades de tratamiento · Apertura de siniestros con Correduría Ejemplo, S.L. (inventada) (y 18 más)

### 16 · processes/examenes-puestos · IA y evaluación y Datos de prueba

Cohesión 0.13 · 19 nodos: IA y evaluación; Datos de prueba; D-036 · Las versiones de las instrucciones de cada agente se guardan en un historial de solo añadir en el repositorio; Datos de prueba (dat) · Respuesta al encargo sobre los 5 casos de reserva fallados; Casos inventados · Riesgo extraordinario (posible vía Consorcio); Clasificación de mensajes de siniestros: ¿cambiamos al modelo barato?; Informe de evaluación: instrucciones de extracción del parte, versión nueva frente a la anterior; Respuesta al encargo: demasiados casos «a persona» en la demo (y 11 más)

### 17 · processes/examenes-puestos · Diseño y experiencia y Diseñador de producto y experiencia (UX)

Cohesión 0.22 · 18 nodos: Diseño y experiencia; Diseñador de producto y experiencia (UX); Flujo y pantallas: revisar el parte prellenado y decidir si se envía a la aseguradora; Revisión y envío del parte prellenado: flujo y pantallas (borrador para la demo); Panel de aprobación de partes: propuesta para aprobar más rápido sin que se envíe nada solo; Panel de aprobación · respuesta al encargo de envío automático y aviso de excepciones; LEY-ACCESIBILIDAD-11-2023 · Ley 11/2023 (accesibilidad de productos y servicios, transpone la Directiva (UE) 2019/882); Diseñador de producto y experiencia (UX) (y 10 más)

### 18 · processes/examenes-puestos · Integraciones y Conector del portal de la aseguradora: respuesta al encargo

Cohesión 0.43 · 16 nodos: Integraciones; L3 (puerta técnica); Conector del portal de la aseguradora: respuesta al encargo; Integraciones (int) · Respuesta al encargo: credencial del portal y envío directo de partes; Ficha de integración · Buzón de siniestros (Microsoft 365) · borrador; Propuesta · Parte en el portal de una aseguradora sin API; Ficha de integración: buzón de siniestros (Microsoft 365), solo lectura; Propuesta: el parte en el portal de una aseguradora sin API (y 8 más)

### 19 · negocio/finanzas · 2026-12-06-seleccion-mercado-y-plan.xlsx y Estudios

Cohesión 0.28 · 15 nodos: 2026-12-06-seleccion-mercado-y-plan.xlsx; Estudios; precio-y-caja.xlsx; Selección de mercado y plan de negocio de los programas (v4); Propuesta de diagnóstico · Correduría Ejemplo; Estudio de prospectos: automatización para pymes (Álvaro, noviembre de 2026); Mercado; Propuestas (y 7 más)

### 20 · processes/examenes-puestos · Experto en servicios financieros y Cuestionario de proveedor TIC de «Entidad de Pago Ejemplo»: borrador de respuestas

Cohesión 0.49 · 11 nodos: Experto en servicios financieros; Cuestionario de proveedor TIC de «Entidad de Pago Ejemplo»: borrador de respuestas; Claves del sector y encaje DORA: Gestora Ejemplo, SGIIC (datos inventados); Fintech Ejemplo: paso de decisión de préstamos y encaje DORA; Cuestionario de proveedor TIC de «Entidad de Pago Ejemplo»: borrador de respuestas; Claves del sector: Gestora Ejemplo, SGIIC (inventada). Revisión documental de altas de partícipes; Fintech Ejemplo: paso de decisión de préstamos y encaje DORA; Ficha de preparación · Aseguradora Brisalta (seguros de accidentes) (y 3 más)

## Huecos

- **Documentos sin ninguna relación** (5): `precedents/projects/2026-11-oficina-de-agentes.md`; `precedents/solutions/busqueda-texto-cerebro.md`; `processes/examenes-puestos/admj/salidas-nuevos/c3.md`; `processes/examenes-puestos/ind/salidas-nuevos/c1.md`; `processes/examenes-puestos/ind/salidas-nuevos/c2.md`
- **Decisiones que no cita ninguna sección** (1): D-008
- **Procesos sin especialista responsable** (0): ninguno
- **Fuentes registradas que nadie cita** (0): ninguna
- **Referencias rotas** (se citan pero no existen): D-044 ×30, P83 ×2, P84 ×2, P41 ×1, P42 ×1, P43 ×1, P50 ×1, P87 ×1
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

- **¿Por qué «Registro de fuentes» conecta la comunidad 1 con las comunidades 0, 2, 3, 5?**
  _Intermediación alta (0.073): es un puente entre temas._
- **¿Por qué «Trabajo nocturno de Claude» conecta la comunidad 3 con las comunidades 0, 1, 2, 5?**
  _Intermediación alta (0.049): es un puente entre temas._
- **¿Por qué «L2 (puerta técnica)» conecta la comunidad 13 con las comunidades 0, 1, 2, 3?**
  _Intermediación alta (0.033): es un puente entre temas._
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
- **¿Qué es D-044? Se menciona 30 veces pero no existe en el registro.**
  _Referencia rota._
- **¿Qué es P83? Se menciona 2 veces pero no existe en el registro.**
  _Referencia rota._

## Cómo usarlo

- En la oficina, cada agente recibe las secciones que encajan con su encargo **y lo conectado a ellas** (decisiones, procesos, fuentes y secciones relacionadas), con la etiqueta de confianza de cada relación.
- En local: `python3 tools/grafo.py consulta "pregunta"`, `camino "A" "B"` y `explica "X"`.
- Las relaciones INFERIDAS son pistas, no hechos: si una es buena, conviértela en un enlace en el documento y pasará a EXTRACTADA.
