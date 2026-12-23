<!-- Generado por tools/brain_build.py (tools/grafo.py). No editar a mano. -->
# Informe del grafo de conocimiento

Cómo está conectado el cerebro de Varios: qué sostiene todo, qué temas forman grupos, qué conecta temas distintos, qué falta y qué preguntas conviene hacerse. Se regenera con el cerebro (D-018); no forma parte del grafo.

## Resumen

- 9800 nodos: seccion 8688, documento 708, fuente 158, habilidad 65, decision 56, proceso 38, especialista 34, agente 34, puerta 12, departamento 7.
- 14862 relaciones: 50 % EXTRACTADAS (escritas en la fuente), 48 % INFERIDAS (temas compartidos, con puntuación) y 412 AMBIGUAS (para revisar).
- 21 comunidades de temas.

## Nodos centrales

Lo que más cosas conecta. Si cambia, cambia mucho.

1. **Registro de fuentes** (`knowledge/fuentes/registro.md`) · 298 conexiones
2. **Trabajo nocturno de Claude** (`docs/21-trabajo-nocturno.md`) · 264 conexiones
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

- **Registro de fuentes** · intermediación 0.073 · une la comunidad 1 con 0, 2, 3, 4, 6, 7
- **Trabajo nocturno de Claude** · intermediación 0.049 · une la comunidad 4 con 0, 1, 2, 3, 6, 7
- **L2 (puerta técnica)** · intermediación 0.033 · une la comunidad 11 con 0, 1, 2, 3, 4, 6
- **Registro de decisiones** · intermediación 0.03 · une la comunidad 3 con 0, 1, 2, 4, 6, 7
- **Habilidades de los agentes** · intermediación 0.02 · une la comunidad 2 con 0, 3, 4, 5, 6, 7
- **D-011 · Construir primero, clientes desde el 15/02/2027** · intermediación 0.019 · une la comunidad 10 con 0, 1, 2, 3, 4, 6
- **Índice del conocimiento de Varios** · intermediación 0.007 · une la comunidad 0 con 1, 2, 3, 4, 7, 8
- **Fase 1 del mandato de agentes · Informe de cierre** · intermediación 0.007 · une la comunidad 10 con 0, 1, 2, 3, 4, 6
- **Estudios** · intermediación 0.006 · une la comunidad 16 con 0, 1, 2, 3, 4, 6
- **Legal y privacidad** · intermediación 0.006 · une la comunidad 14 con 0, 1, 2, 3, 5, 6

## Conexiones sorprendentes

Secciones de carpetas y comunidades distintas que tratan lo mismo y no se enlazan. Relación INFERIDA: compruébala.

- `docs/fuentes/Guia_de_Arranque_Proyecto_v1.4_Diseno_Cerrado.md` › 4.1 Reintentos y operaciones duplicadas  ↔  `processes/catalog/P22-gestion-de-errores-y-reintentos.md` › 9. Entradas y salidas de cada tarea  [INFERIDA 0.85]
- `governance/legal/borradores/05-matriz-aprobaciones.md` › 4. Reglas de la aprobación  ↔  `knowledge/fuentes/registro.md` › ZAPIER-HITL  [INFERIDA 0.85]
- `governance/legal/borradores/06-politica-uso-ia.md` › 8. Alfabetización en IA (art. 4)  ↔  `knowledge/fuentes/registro.md` › RIA-ART4-ALFABETIZACION  [INFERIDA 0.85]
- `knowledge/agentes/seg.md` › Catálogo de excepciones · ejemplo con datos inventados  ↔  `processes/examenes-puestos/seg/salidas/c2-A.md` › Caso 3 · Choque de dos coches con solo daños materiales: listo con cambios  [INFERIDA 0.85]
- `knowledge/plantillas/entregables/02-informe-diagnostico.md` › 3.5 Riesgo  ↔  `processes/templates/proceso-cliente.md` › 4. Riesgo  [INFERIDA 0.85]
- `precedents/oficina/chats/jefe-comercial.md` › 1.4 Campos de las 8 preguntas  ↔  `processes/referencia-seguros-apertura-siniestros/README.md` › Preguntas para la validación  [INFERIDA 0.85]
- `precedents/oficina/encargos/2026-11/2026-11-17-guion-de-validacion-semanal-apertura-de-siniestros-zmgmn.md` › 1.4 Campos de las 8 preguntas  ↔  `processes/referencia-seguros-apertura-siniestros/README.md` › Preguntas para la validación  [INFERIDA 0.85]
- `docs/21-trabajo-nocturno.md` › Panel de control  ↔  `tools/panel/README.md` › Página del panel de control  [INFERIDA 0.85]
- `docs/21-trabajo-nocturno.md` › Registro  ↔  `web/varios/README.md` › Repaso de la última tanda web (10/12, 04:20)  [INFERIDA 0.85]
- `docs/26-web-clientes.md` › 4. Requisitos legales de la web  ↔  `knowledge/fuentes/registro.md` › LSSI-34-2002  [INFERIDA 0.85]

## Comunidades

### 0 · processes/catalog · Auditoría de agentes y habilidades frente a los procesos (M-040) y P22 · Gestión de errores y reintentos

Cohesión 0.14 · 124 nodos: Auditoría de agentes y habilidades frente a los procesos (M-040); P22 · Gestión de errores y reintentos; Índice del conocimiento de Varios; Catálogo de procesos P01–P38; Dependencias entre procesos; Mapa de autonomía por proceso, A0–A4 (M-045); P28 · Gestión de incidentes; CEO digital (y 116 más)

### 1 · knowledge/sectores · Registro de fuentes y Coordinación sectorial y seguros

Cohesión 0.06 · 113 nodos: Registro de fuentes; Coordinación sectorial y seguros; Experto en asesorías, gestorías y despachos; Experto en sanidad privada; Catálogo de excepciones al abrir un siniestro; Experto en servicios financieros no bancarios; Experto en industria manufacturera; 17 · Cerebro, conocimiento y procesos: auditoría e informe (y 105 más)

### 2 · processes/examenes-puestos · Jefe comercial y Éxito de cliente

Cohesión 0.05 · 113 nodos: Jefe comercial; Éxito de cliente; Habilidades de los agentes; Plan y seguimiento; P31 · Calificación de oportunidad; CEO digital; Propuestas; Métricas (y 105 más)

### 3 · docs · Registro de decisiones y Varios · empresa-ia

Cohesión 0.06 · 113 nodos: Registro de decisiones; Varios · empresa-ia; Base de datos (D-023, propuesta); Informe de la mañana · 27/11/2026; Identidad y roles: opciones para los socios y, más adelante, los clientes (S3a); Plan maestro: la empresa completa, sin que se escape nada; Inventario documental; Política de uso de inteligencia artificial de Varios · BORRADOR PARA ABOGADO (y 105 más)

### 4 · servicios/clinicas-y-centros · Trabajo nocturno de Claude y Programa de Clínicas y centros

Cohesión 0.12 · 110 nodos: Trabajo nocturno de Claude; Programa de Clínicas y centros; Lista de terminado: Oficios; Plan de noches: los 17 programas del catálogo, familia a familia; Catálogo de herramientas de Varios; Lista de terminado: Clínicas y centros; Informe de la mañana · 05/12/2026; Informe de la mañana · 07/12/2026 (y 102 más)

### 5 · claude/habilidades · Legal y privacidad y Arquitecto de procesos

Cohesión 0.09 · 83 nodos: Legal y privacidad; Arquitecto de procesos; Jefe comercial; Seguridad; Director financiero; Separar hecho, hipótesis y propuesta; Coordinación sectorial · Seguros; IA y evaluación (y 75 más)

### 6 · precedents/oficina · Propuesta de proceso de referencia: siniestros en corredurías y Conversaciones con Coordinación sectorial · Seguros

Cohesión 0.14 · 59 nodos: Propuesta de proceso de referencia: siniestros en corredurías; Conversaciones con Coordinación sectorial · Seguros; Guion de validación semanal: apertura de siniestros; Conversaciones con Arquitecto de procesos; Memoria de la oficina; Línea base y fichas de métricas · Atalaya; AS-IS de apertura de siniestros · Atalaya; CCS · Consorcio de Compensación de Seguros: riesgos extraordinarios (y 51 más)

### 7 · processes/examenes-puestos · Administración y Director financiero

Cohesión 0.08 · 58 nodos: Administración; Director financiero; Contabilidad y facturación; P29 · Gestión de costes y capacidad; D-047 · Umbrales iniciales para todas las métricas de los puestos; Especialista en contabilidad y facturación; Forma jurídica: trámites, orden, responsables y preguntas al gestor; D-046 · El Director financiero es el jefe de Administración (y 50 más)

### 8 · processes/examenes-puestos · Experto en asesorías y despachos y Experto en industria

Cohesión 0.12 · 46 nodos: Experto en asesorías y despachos; Experto en industria; Experto en sanidad privada; Experto en logística; Coordinación sectorial · Seguros; Guía de descubrimiento: no conformidades en Metalúrgica Ejemplo, S.A.; Contexto del sector para el descubrimiento de citas y recordatorios: Clínica Dental Ejemplo (inventada); Claves del sector: Clínica Dental Ejemplo (inventada). Descubrimiento de citas y recordatorios (y 38 más)

### 9 · processes/examenes-puestos · Backend y Plataforma y operaciones

Cohesión 0.09 · 45 nodos: Backend; Plataforma y operaciones; Arquitecto técnico; Seguridad; Ingeniero de plataforma y operaciones (DevOps/SRE); Expedientes de siniestro abiertos: tabla, migración, endpoint y pruebas; Expedientes de siniestro abiertos: tabla, migración, endpoint y pruebas; Plan de copias y restauración · base de datos del piloto (y 37 más)

### 10 · processes/examenes-puestos · D-011 · Construir primero, clientes desde el 15/02/2027 y Fase 1 · Mejoras y examen a ciegas de los puestos

Cohesión 0.14 · 41 nodos: D-011 · Construir primero, clientes desde el 15/02/2027; Fase 1 · Mejoras y examen a ciegas de los puestos; D-026 · Cada agente sirve a un proceso medido: de 34 se quedan 22; Fase 1 del mandato de agentes · Informe de cierre; Examen a ciegas de los 22 puestos (X7); Objeciones: qué hay detrás y cómo responder sin presionar; D-006 · Primer proceso piloto; D-055 · Los siete puestos en reserva se completan y se activan (y 33 más)

### 11 · processes/examenes-puestos · Acta de protección de la IA y examen de 50 casos y Conversaciones con IA y evaluación

Cohesión 0.15 · 34 nodos: L2 (puerta técnica); Acta de protección de la IA y examen de 50 casos; Conversaciones con IA y evaluación; Proveedores; Reunión: IA y evaluación y Seguridad; Conversaciones con CEO digital; Plan de construcción · 18/11/2026 → 12/02/2027; D-012 · Las propuestas de cambios de Claude se aceptan solas (y 26 más)

### 12 · docs/atlas · Guia de Arranque Proyecto v1.4 Diseno Cerrado y Ejecucion agentes

Cohesión 0.38 · 31 nodos: Guia de Arranque Proyecto v1.4 Diseno Cerrado; Ejecucion agentes; Flujo ceo; Motor conocimiento obsidian; Calidad gobierno; 08 · Seguridad, identidad y aislamiento de clientes; Comunicaciones estados; 12 · Ciclo de vida de un proyecto con cliente (y 23 más)

### 13 · processes/catalog · P32 · Descubrimiento de procesos y Arquitecto de procesos

Cohesión 0.24 · 29 nodos: P32 · Descubrimiento de procesos; Arquitecto de procesos; P33 · Diseño y validación TO-BE; Arquitecto de procesos; G1 (puerta de cliente); INT-ATLAS · Atlas Evolución v1.1 · modelo operativo, procesos y despliegue; P33 · Diseño y validación TO-BE; D-027 · Cada proceso tiene un nivel de autonomía A0–A4 con techo y criterio (y 21 más)

### 14 · processes/examenes-puestos · Legal y privacidad y Responsable de cumplimiento normativo

Cohesión 0.21 · 23 nodos: Legal y privacidad; Responsable de cumplimiento normativo; Especialista legal y privacidad; ¿Es de alto riesgo el sistema de apertura de siniestros? · Correduría Ejemplo, S.L.; Cumplimiento normativo; ¿Es de alto riesgo el sistema de apertura de siniestros? Respuesta razonada para revisar con el abogado; Borrador de entrada del registro de tratamientos: piloto de apertura de siniestros con Correduría Ejemplo; Registro de actividades de tratamiento · Apertura de siniestros con Correduría Ejemplo, S.L. (inventada) (y 15 más)

### 15 · processes/examenes-puestos · IA y evaluación y Datos de prueba

Cohesión 0.13 · 19 nodos: IA y evaluación; Datos de prueba; D-036 · Las versiones de las instrucciones de cada agente se guardan en un historial de solo añadir en el repositorio; Datos de prueba (dat) · Respuesta al encargo sobre los 5 casos de reserva fallados; Casos inventados · Riesgo extraordinario (posible vía Consorcio); Clasificación de mensajes de siniestros: ¿cambiamos al modelo barato?; Informe de evaluación: instrucciones de extracción del parte, versión nueva frente a la anterior; Respuesta al encargo: demasiados casos «a persona» en la demo (y 11 más)

### 16 · negocio/finanzas · 2026-12-06-seleccion-mercado-y-plan.xlsx y Estudios

Cohesión 0.22 · 19 nodos: 2026-12-06-seleccion-mercado-y-plan.xlsx; Estudios; precio-y-caja.xlsx; Selección de mercado y plan de negocio de los programas (v4); Estudio de prospectos: automatización para pymes (Álvaro, noviembre de 2026); Propuesta de diagnóstico · Correduría Ejemplo; Integraciones; Mercado (y 11 más)

### 17 · processes/examenes-puestos · Diseño y experiencia y Diseñador de producto y experiencia (UX)

Cohesión 0.22 · 18 nodos: Diseño y experiencia; Diseñador de producto y experiencia (UX); Flujo y pantallas: revisar el parte prellenado y decidir si se envía a la aseguradora; Revisión y envío del parte prellenado: flujo y pantallas (borrador para la demo); Panel de aprobación de partes: propuesta para aprobar más rápido sin que se envíe nada solo; Panel de aprobación · respuesta al encargo de envío automático y aviso de excepciones; LEY-ACCESIBILIDAD-11-2023 · Ley 11/2023 (accesibilidad de productos y servicios, transpone la Directiva (UE) 2019/882); Diseñador de producto y experiencia (UX) (y 10 más)

### 18 · processes/examenes-puestos · Integraciones y Conector del portal de la aseguradora: respuesta al encargo

Cohesión 0.67 · 12 nodos: Integraciones; L3 (puerta técnica); Conector del portal de la aseguradora: respuesta al encargo; Integraciones (int) · Respuesta al encargo: credencial del portal y envío directo de partes; Ficha de integración · Buzón de siniestros (Microsoft 365) · borrador; Propuesta · Parte en el portal de una aseguradora sin API; Ficha de integración: buzón de siniestros (Microsoft 365), solo lectura; Propuesta: el parte en el portal de una aseguradora sin API (y 4 más)

### 19 · processes/examenes-puestos · Experto en servicios financieros y Cuestionario de proveedor TIC de «Entidad de Pago Ejemplo»: borrador de respuestas

Cohesión 0.47 · 11 nodos: Experto en servicios financieros; Cuestionario de proveedor TIC de «Entidad de Pago Ejemplo»: borrador de respuestas; Claves del sector y encaje DORA: Gestora Ejemplo, SGIIC (datos inventados); Fintech Ejemplo: paso de decisión de préstamos y encaje DORA; Cuestionario de proveedor TIC de «Entidad de Pago Ejemplo»: borrador de respuestas; Claves del sector: Gestora Ejemplo, SGIIC (inventada). Revisión documental de altas de partícipes; Fintech Ejemplo: paso de decisión de préstamos y encaje DORA; Policlínica Tresolmos: devoluciones de la aseguradora (y 3 más)

### 20 · processes/examenes-puestos · Diagnóstico de Correduría Ejemplo (inventada): no doy el visto bueno ni lo envío y Veredicto de Calidad · Resumen AS-IS, Correduría Ejemplo Sur (caso inventado)

Cohesión 0.73 · 6 nodos: Diagnóstico de Correduría Ejemplo (inventada): no doy el visto bueno ni lo envío; Veredicto de Calidad · Resumen AS-IS, Correduría Ejemplo Sur (caso inventado); C1-A; Veredicto de revisión: resumen del informe AS-IS de Correduría Ejemplo Sur (inventada); Veredicto de Calidad: diagnóstico para Correduría Ejemplo (inventada), ronda 3 de 4; Diagnóstico de Correduría Ejemplo (inventada): respuesta de Calidad a Álvaro

## Huecos

- **Documentos sin ninguna relación** (5): `precedents/projects/2026-11-oficina-de-agentes.md`; `precedents/solutions/busqueda-texto-cerebro.md`; `processes/examenes-puestos/admj/salidas-nuevos/c3.md`; `processes/examenes-puestos/ind/salidas-nuevos/c1.md`; `processes/examenes-puestos/ind/salidas-nuevos/c2.md`
- **Decisiones que no cita ninguna sección** (1): D-008
- **Procesos sin especialista responsable** (0): ninguno
- **Fuentes registradas que nadie cita** (0): ninguna
- **Referencias rotas** (se citan pero no existen): D-044 ×31, P83 ×2, P84 ×2, D-059 ×1, P41 ×1, P42 ×1, P43 ×1, P50 ×1, P87 ×1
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

- **¿Por qué «Registro de fuentes» conecta la comunidad 1 con las comunidades 0, 2, 3, 4?**
  _Intermediación alta (0.073): es un puente entre temas._
- **¿Por qué «Trabajo nocturno de Claude» conecta la comunidad 4 con las comunidades 0, 1, 2, 3?**
  _Intermediación alta (0.049): es un puente entre temas._
- **¿Por qué «L2 (puerta técnica)» conecta la comunidad 11 con las comunidades 0, 1, 2, 3?**
  _Intermediación alta (0.033): es un puente entre temas._
- **¿Se aprueba D-027 · Cada proceso tiene un nivel de autonomía A0–A4 con techo y criterio? Sigue en propuesta y la citan 38 secciones.**
  _Una decisión en propuesta que ya sostiene mucho contenido._
- **¿Se aprueba D-033 · Identidad: Keycloak autoalojado para el piloto; los roles siguen en la base de Varios? Sigue en propuesta y la citan 27 secciones.**
  _Una decisión en propuesta que ya sostiene mucho contenido._
- **¿Se aprueba D-019 · Calidad exigente, todo pasa por un socio y cada rechazo se rehace aprendiendo? Sigue en propuesta y la citan 25 secciones.**
  _Una decisión en propuesta que ya sostiene mucho contenido._
- **¿Deberían enlazarse «docs/fuentes/Guia_de_Arranque_Proyecto_v1.4_Diseno_Cerrado.md» y «processes/catalog/P22-gestion-de-errores-y-reintentos.md»?**
  _Tratan lo mismo (relación INFERIDA 0.85) pero no se citan._
- **¿Deberían enlazarse «governance/legal/borradores/05-matriz-aprobaciones.md» y «knowledge/fuentes/registro.md»?**
  _Tratan lo mismo (relación INFERIDA 0.85) pero no se citan._
- **¿Siguen vigentes D-008? Ningún documento las cita.**
  _Decisiones que nadie menciona._
- **¿Qué es D-044? Se menciona 31 veces pero no existe en el registro.**
  _Referencia rota._
- **¿Qué es P83? Se menciona 2 veces pero no existe en el registro.**
  _Referencia rota._

## Cómo usarlo

- En la oficina, cada agente recibe las secciones que encajan con su encargo **y lo conectado a ellas** (decisiones, procesos, fuentes y secciones relacionadas), con la etiqueta de confianza de cada relación.
- En local: `python3 tools/grafo.py consulta "pregunta"`, `camino "A" "B"` y `explica "X"`.
- Las relaciones INFERIDAS son pistas, no hechos: si una es buena, conviértela en un enlace en el documento y pasará a EXTRACTADA.
