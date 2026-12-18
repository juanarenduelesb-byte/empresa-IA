<!-- Generado por tools/brain_build.py (tools/grafo.py). No editar a mano. -->
# Informe del grafo de conocimiento

Cómo está conectado el cerebro de Varios: qué sostiene todo, qué temas forman grupos, qué conecta temas distintos, qué falta y qué preguntas conviene hacerse. Se regenera con el cerebro (D-018); no forma parte del grafo.

## Resumen

- 9235 nodos: seccion 8171, documento 666, fuente 154, habilidad 65, decision 54, proceso 38, especialista 34, agente 34, puerta 12, departamento 7.
- 13859 relaciones: 52 % EXTRACTADAS (escritas en la fuente), 46 % INFERIDAS (temas compartidos, con puntuación) y 356 AMBIGUAS (para revisar).
- 21 comunidades de temas.

## Nodos centrales

Lo que más cosas conecta. Si cambia, cambia mucho.

1. **Registro de fuentes** (`knowledge/fuentes/registro.md`) · 288 conexiones
2. **Trabajo nocturno de Claude** (`docs/21-trabajo-nocturno.md`) · 245 conexiones
3. **Registro de decisiones** (`DECISIONS.md`) · 209 conexiones
4. **L2 (puerta técnica)** · 144 conexiones
5. **D-011 · Construir primero, clientes desde el 15/02/2027** · 131 conexiones
6. **Índice del conocimiento de Varios** (`knowledge/INDEX.md`) · 127 conexiones
7. **Fase 1 del mandato de agentes · Informe de cierre** (`docs/34-fase1-informe.md`) · 103 conexiones
8. **Estudios** (`knowledge/estudios/README.md`) · 88 conexiones
9. **Guia de Arranque Proyecto v1.4 Diseno Cerrado** (`docs/fuentes/Guia_de_Arranque_Proyecto_v1.4_Diseno_Cerrado.md`) · 85 conexiones
10. **Catálogo de procesos P01–P38** (`processes/catalog/README.md`) · 85 conexiones
11. **Varios · empresa-ia** (`CLAUDE.md`) · 79 conexiones
12. **P22 · Gestión de errores y reintentos** · 76 conexiones

## Puentes entre temas

Nodos por los que pasa el camino entre comunidades distintas (intermediación).

- **Registro de fuentes** · intermediación 0.074 · une la comunidad 3 con 0, 1, 2, 5, 6, 7
- **Trabajo nocturno de Claude** · intermediación 0.044 · une la comunidad 0 con 1, 2, 3, 5, 6, 8
- **Registro de decisiones** · intermediación 0.033 · une la comunidad 0 con 1, 2, 3, 5, 6, 7
- **L2 (puerta técnica)** · intermediación 0.026 · une la comunidad 11 con 0, 1, 2, 3, 5, 6
- **Habilidades de los agentes** · intermediación 0.021 · une la comunidad 1 con 0, 2, 4, 5, 6, 7
- **D-011 · Construir primero, clientes desde el 15/02/2027** · intermediación 0.02 · une la comunidad 13 con 0, 1, 2, 3, 5, 6
- **Índice del conocimiento de Varios** · intermediación 0.008 · une la comunidad 2 con 0, 1, 3, 5, 7, 8
- **Arquitecto de procesos** · intermediación 0.007 · une la comunidad 15 con 0, 1, 2, 3, 4, 5
- **Fase 1 del mandato de agentes · Informe de cierre** · intermediación 0.006 · une la comunidad 13 con 0, 1, 2, 3, 5, 6
- **Guia de Arranque Proyecto v1.4 Diseno Cerrado** · intermediación 0.006 · une la comunidad 8 con 0, 1, 2, 5, 9, 10

## Conexiones sorprendentes

Secciones de carpetas y comunidades distintas que tratan lo mismo y no se enlazan. Relación INFERIDA: compruébala.

- `DECISIONS.md` › D-005 — Aislamiento multi-cliente  ↔  `docs/06-seguridad-y-gobierno.md` › Multi-tenancy  [INFERIDA 0.85]
- `docs/fuentes/Guia_de_Arranque_Proyecto_v1.4_Diseno_Cerrado.md` › 4.1 Reintentos y operaciones duplicadas  ↔  `processes/catalog/P22-gestion-de-errores-y-reintentos.md` › 9. Entradas y salidas de cada tarea  [INFERIDA 0.85]
- `governance/legal/borradores/05-matriz-aprobaciones.md` › 4. Reglas de la aprobación  ↔  `knowledge/fuentes/registro.md` › ZAPIER-HITL  [INFERIDA 0.85]
- `governance/legal/borradores/06-politica-uso-ia.md` › 8. Alfabetización en IA (art. 4)  ↔  `knowledge/fuentes/registro.md` › RIA-ART4-ALFABETIZACION  [INFERIDA 0.85]
- `knowledge/agentes/seg.md` › Catálogo de excepciones · ejemplo con datos inventados  ↔  `processes/examenes-puestos/seg/salidas/c2-A.md` › Caso 3 · Choque de dos coches con solo daños materiales: listo con cambios  [INFERIDA 0.85]
- `knowledge/estudios/2026-11-26-prospectos-pymes-alvaro/README.md` › Lista completa  ↔  `negocio/_texto/negocio/finanzas/modelos/2026-12-06-seleccion-mercado-y-plan.xlsx.md` › Hoja «Clientes»  [INFERIDA 0.85]
- `knowledge/identidad/manifiesto.md` › Quiénes somos  ↔  `web/varios/MAPA.md` › Nosotros (`nosotros.html`)  [INFERIDA 0.85]
- `knowledge/plantillas/entregables/02-informe-diagnostico.md` › 3.5 Riesgo  ↔  `processes/templates/proceso-cliente.md` › 4. Riesgo  [INFERIDA 0.85]
- `precedents/oficina/chats/jefe-comercial.md` › 1.4 Campos de las 8 preguntas  ↔  `processes/referencia-seguros-apertura-siniestros/README.md` › Preguntas para la validación  [INFERIDA 0.85]
- `precedents/oficina/chats/jefe-comercial.md` › 3. Las 8 preguntas  ↔  `processes/referencia-seguros-apertura-siniestros/README.md` › Preguntas para la validación  [INFERIDA 0.85]

## Comunidades

### 0 · servicios/clinicas-y-centros · Trabajo nocturno de Claude y Registro de decisiones

Cohesión 0.08 · 150 nodos: Trabajo nocturno de Claude; Registro de decisiones; Programa de Clínicas y centros; Lista de terminado: Oficios; Plan de noches: los 17 programas del catálogo, familia a familia; Lista de terminado: Clínicas y centros; Informe de la mañana · 05/12/2026; Base de datos (D-023, propuesta) (y 142 más)

### 1 · processes/examenes-puestos · Jefe comercial y Varios · empresa-ia

Cohesión 0.06 · 107 nodos: Jefe comercial; Varios · empresa-ia; Habilidades de los agentes; Éxito de cliente; Plan y seguimiento; Propuestas; Métricas; Bibliotecario (y 99 más)

### 2 · docs · Auditoría de agentes y habilidades frente a los procesos (M-040) y 2026-12-06-seleccion-mercado-y-plan.xlsx

Cohesión 0.14 · 89 nodos: Auditoría de agentes y habilidades frente a los procesos (M-040); 2026-12-06-seleccion-mercado-y-plan.xlsx; Índice del conocimiento de Varios; Catálogo de procesos P01–P38; Dependencias entre procesos; Mapa de autonomía por proceso, A0–A4 (M-045); P32 · Descubrimiento de procesos; P31 · Calificación de oportunidad (y 81 más)

### 3 · processes/examenes-puestos · Registro de fuentes y Coordinación sectorial y seguros

Cohesión 0.07 · 81 nodos: Registro de fuentes; Coordinación sectorial y seguros; Catálogo de excepciones al abrir un siniestro; Normas para abrir un siniestro en una correduría; Finanzas: forma jurídica, facturación, precio y caja (D2); Seguros · Apertura de siniestros en corredurías (proceso de referencia); Paquete de dominio · seguros y corredurías; Borradores legales para abogado (D1) (y 73 más)

### 4 · claude/habilidades · Legal y privacidad y Arquitecto de procesos

Cohesión 0.12 · 73 nodos: Legal y privacidad; Arquitecto de procesos; Jefe comercial; Seguridad; Director financiero; Separar hecho, hipótesis y propuesta; Coordinación sectorial · Seguros; IA y evaluación (y 65 más)

### 5 · processes/examenes-puestos · Administración y Director financiero

Cohesión 0.08 · 70 nodos: Administración; Director financiero; Contabilidad y facturación; P29 · Gestión de costes y capacidad; Experto en asesorías, gestorías y despachos; D-047 · Umbrales iniciales para todas las métricas de los puestos; Especialista en contabilidad y facturación; D-046 · El Director financiero es el jefe de Administración (y 62 más)

### 6 · precedents/oficina · Propuesta de proceso de referencia: siniestros en corredurías y Conversaciones con Coordinación sectorial · Seguros

Cohesión 0.14 · 59 nodos: Propuesta de proceso de referencia: siniestros en corredurías; Conversaciones con Coordinación sectorial · Seguros; Conversaciones con Arquitecto de procesos; Guion de validación semanal: apertura de siniestros; Memoria de la oficina; Línea base y fichas de métricas · Atalaya; CCS · Consorcio de Compensación de Seguros: riesgos extraordinarios; AS-IS de apertura de siniestros · Atalaya (y 51 más)

### 7 · processes/examenes-puestos · Experto en asesorías y despachos y Experto en servicios financieros

Cohesión 0.13 · 47 nodos: Experto en asesorías y despachos; Experto en servicios financieros; Experto en industria; Experto en sanidad privada; Experto en logística; Coordinación sectorial · Seguros; Experto en sanidad privada; Experto en servicios financieros no bancarios (y 39 más)

### 8 · docs/atlas · Guia de Arranque Proyecto v1.4 Diseno Cerrado y Inventario documental

Cohesión 0.22 · 46 nodos: Guia de Arranque Proyecto v1.4 Diseno Cerrado; Inventario documental; Varios — repositorio maestro; Ejecucion agentes; Flujo ceo; Marco Integral Legal Ciberseguridad IA Espana UE 2026-11-16; Motor conocimiento obsidian; 08 · Seguridad, identidad y aislamiento de clientes (y 38 más)

### 9 · processes/catalog · P22 · Gestión de errores y reintentos y P28 · Gestión de incidentes

Cohesión 0.32 · 46 nodos: P22 · Gestión de errores y reintentos; P28 · Gestión de incidentes; P22 · Gestión de errores y reintentos; P33 · Diseño y validación TO-BE; P05 · Diseño del plan; P32 · Descubrimiento de procesos; P11 · Entrega y cierre; P12 · Gestión de cambios (y 38 más)

### 10 · processes/examenes-puestos · Backend y Plataforma y operaciones

Cohesión 0.09 · 46 nodos: Backend; Plataforma y operaciones; Arquitecto técnico; Seguridad; Ingeniero de plataforma y operaciones (DevOps/SRE); Expedientes de siniestro abiertos: tabla, migración, endpoint y pruebas; Plan de copias y restauración · base de datos del piloto; Expedientes de siniestro abiertos: tabla, migración, endpoint y pruebas (y 38 más)

### 11 · processes/examenes-puestos · Acta de protección de la IA y examen de 50 casos y Conversaciones con IA y evaluación

Cohesión 0.12 · 42 nodos: L2 (puerta técnica); Acta de protección de la IA y examen de 50 casos; Conversaciones con IA y evaluación; Proveedores; Reunión: IA y evaluación y Seguridad; Plan de construcción · 18/11/2026 → 12/02/2027; Conversaciones con CEO digital; Conversaciones con Registro de decisiones (y 34 más)

### 12 · knowledge/ingenieria · CEO digital y IA y evaluación

Cohesión 0.12 · 39 nodos: CEO digital; IA y evaluación; CEO digital; Especialista en ciberseguridad; Especialista backend; Arquitecto de datos e IA; Biblioteca de precedentes; Especialista en calidad y riesgos (y 31 más)

### 13 · knowledge/comercial · D-011 · Construir primero, clientes desde el 15/02/2027 y Fase 1 · Mejoras y examen a ciegas de los puestos

Cohesión 0.18 · 35 nodos: D-011 · Construir primero, clientes desde el 15/02/2027; Fase 1 · Mejoras y examen a ciegas de los puestos; D-026 · Cada agente sirve a un proceso medido: de 34 se quedan 22; Fase 1 del mandato de agentes · Informe de cierre; Objeciones: qué hay detrás y cómo responder sin presionar; D-006 · Primer proceso piloto; D-055 · Los siete puestos en reserva se completan y se activan; Kit para la primera conversación con clientes (y 27 más)

### 14 · knowledge/plantillas · Mapa de la web de Varios (W1) y Matriz de aprobaciones · BORRADOR

Cohesión 0.18 · 32 nodos: G6 (puerta de cliente); L0 (puerta técnica); Mapa de la web de Varios (W1); Matriz de aprobaciones · BORRADOR; Plantillas de entregables al cliente (E1); Rúbrica de calidad de entregables y listas de comprobación (C3); Web para clientes: estudio de referencias, estructura y textos (F2); Propuesta de diagnóstico · [Cliente] (y 24 más)

### 15 · processes/examenes-puestos · Arquitecto de procesos y Arquitecto de procesos

Cohesión 0.16 · 26 nodos: Arquitecto de procesos; Arquitecto de procesos; G1 (puerta de cliente); INT-ATLAS · Atlas Evolución v1.1 · modelo operativo, procesos y despliegue; D-027 · Cada proceso tiene un nivel de autonomía A0–A4 con techo y criterio; G2 (puerta de cliente); Responsable de implantación de clientes; Mapa AS-IS · Apertura de siniestros · Correduría Ejemplo (inventada) (y 18 más)

### 16 · processes/examenes-puestos · Legal y privacidad y Responsable de cumplimiento normativo

Cohesión 0.18 · 25 nodos: Legal y privacidad; Responsable de cumplimiento normativo; Especialista legal y privacidad; ¿Es de alto riesgo el sistema de apertura de siniestros? · Correduría Ejemplo, S.L.; Cumplimiento normativo; ¿Es de alto riesgo el sistema de apertura de siniestros? Respuesta razonada para revisar con el abogado; Registro de actividades de tratamiento · Apertura de siniestros con Correduría Ejemplo, S.L. (inventada); Borrador de entrada del registro de tratamientos: piloto de apertura de siniestros con Correduría Ejemplo (y 17 más)

### 17 · processes/examenes-puestos · Diseño y experiencia y Diseñador de producto y experiencia (UX)

Cohesión 0.2 · 19 nodos: Diseño y experiencia; Diseñador de producto y experiencia (UX); Flujo y pantallas: revisar el parte prellenado y decidir si se envía a la aseguradora; Revisión y envío del parte prellenado: flujo y pantallas (borrador para la demo); Panel de aprobación de partes: propuesta para aprobar más rápido sin que se envíe nada solo; Panel de aprobación · respuesta al encargo de envío automático y aviso de excepciones; LEY-ACCESIBILIDAD-11-2023 · Ley 11/2023 (accesibilidad de productos y servicios, transpone la Directiva (UE) 2019/882); Diseñador de producto y experiencia (UX) (y 11 más)

### 18 · negocio/comercial · Estudios y Obsidian: el cerebro abierto en tu equipo

Cohesión 0.25 · 16 nodos: Estudios; Obsidian: el cerebro abierto en tu equipo; Negocio: finanzas y comercial; Estudio de prospectos: automatización para pymes (Álvaro, noviembre de 2026); Integraciones; Inicio · cerebro de Varios; Mercado; D-021 · El cerebro se abre en Obsidian: el repositorio es el vault (y 8 más)

### 19 · processes/examenes-puestos · Integraciones y Ficha de integración · Buzón de siniestros (Microsoft 365) · borrador

Cohesión 0.68 · 12 nodos: Integraciones; L3 (puerta técnica); Ficha de integración · Buzón de siniestros (Microsoft 365) · borrador; Conector del portal de la aseguradora: respuesta al encargo; Integraciones (int) · Respuesta al encargo: credencial del portal y envío directo de partes; Ficha de integración: buzón de siniestros (Microsoft 365), solo lectura; Propuesta · Parte en el portal de una aseguradora sin API; Propuesta: el parte en el portal de una aseguradora sin API (y 4 más)

### 20 · processes/examenes-puestos · Resultados del examen de extracción: por qué no suma y Examen de extracción: por qué no cuadran las cifras

Cohesión 1.0 · 2 nodos: Resultados del examen de extracción: por qué no suma; Examen de extracción: por qué no cuadran las cifras

## Huecos

- **Documentos sin ninguna relación** (2): `precedents/projects/2026-11-oficina-de-agentes.md`; `precedents/solutions/busqueda-texto-cerebro.md`
- **Decisiones que no cita ninguna sección** (1): D-008
- **Procesos sin especialista responsable** (0): ninguno
- **Fuentes registradas que nadie cita** (0): ninguna
- **Referencias rotas** (se citan pero no existen): D-044 ×22, P41 ×1, P42 ×1, P43 ×1, P84 ×1, P83 ×1, P87 ×1, P50 ×1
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

- **¿Por qué «Registro de fuentes» conecta la comunidad 3 con las comunidades 0, 1, 2, 5?**
  _Intermediación alta (0.074): es un puente entre temas._
- **¿Por qué «Trabajo nocturno de Claude» conecta la comunidad 0 con las comunidades 1, 2, 3, 5?**
  _Intermediación alta (0.044): es un puente entre temas._
- **¿Por qué «Registro de decisiones» conecta la comunidad 0 con las comunidades 1, 2, 3, 5?**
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
- **¿Qué es D-044? Se menciona 22 veces pero no existe en el registro.**
  _Referencia rota._
- **¿Qué es P41? Se menciona 1 veces pero no existe en el registro.**
  _Referencia rota._

## Cómo usarlo

- En la oficina, cada agente recibe las secciones que encajan con su encargo **y lo conectado a ellas** (decisiones, procesos, fuentes y secciones relacionadas), con la etiqueta de confianza de cada relación.
- En local: `python3 tools/grafo.py consulta "pregunta"`, `camino "A" "B"` y `explica "X"`.
- Las relaciones INFERIDAS son pistas, no hechos: si una es buena, conviértela en un enlace en el documento y pasará a EXTRACTADA.
