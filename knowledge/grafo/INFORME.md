<!-- Generado por tools/brain_build.py (tools/grafo.py). No editar a mano. -->
# Informe del grafo de conocimiento

Cómo está conectado el cerebro de Esclusa: qué sostiene todo, qué temas forman grupos, qué conecta temas distintos, qué falta y qué preguntas conviene hacerse. Se regenera con el cerebro (D-018); no forma parte del grafo.

## Resumen

- 7471 nodos: seccion 6511, documento 541, fuente 162, decision 67, habilidad 65, proceso 38, especialista 34, agente 34, puerta 12, departamento 7.
- 11922 relaciones: 58 % EXTRACTADAS (escritas en la fuente), 38 % INFERIDAS (temas compartidos, con puntuación) y 452 AMBIGUAS (para revisar).
- 16 comunidades de temas.

## Nodos centrales

Lo que más cosas conecta. Si cambia, cambia mucho.

1. **Trabajo nocturno de Claude** (`docs/21-trabajo-nocturno.md`) · 292 conexiones
2. **Registro de fuentes** (`knowledge/fuentes/registro.md`) · 290 conexiones
3. **Registro de decisiones** (`DECISIONS.md`) · 224 conexiones
4. **Índice del conocimiento de Esclusa** (`knowledge/INDEX.md`) · 125 conexiones
5. **Fase 1 del mandato de agentes · Informe de cierre** (`docs/34-fase1-informe.md`) · 105 conexiones
6. **Estudios** (`knowledge/estudios/README.md`) · 89 conexiones
7. **Guia de Arranque Proyecto v1.4 Diseno Cerrado** (`docs/fuentes/Guia_de_Arranque_Proyecto_v1.4_Diseno_Cerrado.md`) · 86 conexiones
8. **L2 (puerta técnica)** · 85 conexiones
9. **Catálogo de procesos P01–P38** (`processes/catalog/README.md`) · 85 conexiones
10. **D-011 · Construir primero, clientes desde el 15/02/2027** · 83 conexiones
11. **Esclusa · empresa-IA** (`CLAUDE.md`) · 83 conexiones
12. **P22 · Gestión de errores y reintentos** · 72 conexiones

## Puentes entre temas

Nodos por los que pasa el camino entre comunidades distintas (intermediación).

- **Registro de fuentes** · intermediación 0.087 · une la comunidad 7 con 0, 2, 3, 4, 5, 6
- **Trabajo nocturno de Claude** · intermediación 0.069 · une la comunidad 0 con 2, 3, 4, 5, 6, 7
- **Registro de decisiones** · intermediación 0.043 · une la comunidad 2 con 0, 3, 4, 5, 6, 7
- **Habilidades de los agentes** · intermediación 0.024 · une la comunidad 3 con 0, 1, 2, 4, 5, 6
- **L2 (puerta técnica)** · intermediación 0.01 · une la comunidad 14 con 0, 2, 3, 4, 5, 6
- **D-011 · Construir primero, clientes desde el 15/02/2027** · intermediación 0.009 · une la comunidad 8 con 0, 2, 3, 4, 6, 7
- **Guia de Arranque Proyecto v1.4 Diseno Cerrado** · intermediación 0.007 · une la comunidad 12 con 0, 2, 3, 4, 5, 6
- **Índice del conocimiento de Esclusa** · intermediación 0.007 · une la comunidad 11 con 0, 2, 3, 4, 5, 6
- **Fase 1 del mandato de agentes · Informe de cierre** · intermediación 0.007 · une la comunidad 2 con 0, 3, 4, 5, 6, 7
- **Legal y privacidad** · intermediación 0.005 · une la comunidad 6 con 1, 2, 3, 4, 5, 7

## Conexiones sorprendentes

Secciones de carpetas y comunidades distintas que tratan lo mismo y no se enlazan. Relación INFERIDA: compruébala.

- `DECISIONS.md` › D-005 — Aislamiento multi-cliente  ↔  `docs/06-seguridad-y-gobierno.md` › Multi-tenancy  [INFERIDA 0.85]
- `docs/37-catalogo-herramientas.md` › Resumen  ↔  `servicios/00-analisis-competidor.md` › 2. El catálogo de programas  [INFERIDA 0.85]
- `docs/37-catalogo-herramientas.md` › Clínicas y centros  ↔  `servicios/00-analisis-competidor.md` › 2. El catálogo de programas  [INFERIDA 0.85]
- `docs/40-esclusa-y-empresa-ia.md` › Diseño  ↔  `servicios/clinicas-y-centros/ESTILO.md` › Identidad  [INFERIDA 0.85]
- `docs/fuentes/Guia_de_Arranque_Proyecto_v1.4_Diseno_Cerrado.md` › 4.1 Reintentos y operaciones duplicadas  ↔  `processes/catalog/P22-gestion-de-errores-y-reintentos.md` › 9. Entradas y salidas de cada tarea  [INFERIDA 0.85]
- `governance/legal/borradores/05-matriz-aprobaciones.md` › 4. Reglas de la aprobación  ↔  `knowledge/fuentes/registro.md` › ZAPIER-HITL  [INFERIDA 0.85]
- `governance/legal/borradores/06-politica-uso-ia.md` › 8. Alfabetización en IA (art. 4)  ↔  `knowledge/fuentes/registro.md` › RIA-ART4-ALFABETIZACION  [INFERIDA 0.85]
- `knowledge/estudios/2026-11-26-prospectos-pymes-alvaro/README.md` › Lista completa  ↔  `negocio/_texto/negocio/finanzas/modelos/2026-12-06-seleccion-mercado-y-plan.xlsx.md` › Hoja «Clientes»  [INFERIDA 0.85]
- `knowledge/identidad/manifiesto.md` › Quiénes somos  ↔  `web/varios/MAPA.md` › Nosotros (`nosotros.html`)  [INFERIDA 0.85]
- `knowledge/plantillas/entregables/02-informe-diagnostico.md` › 3.5 Riesgo  ↔  `processes/templates/proceso-cliente.md` › 4. Riesgo  [INFERIDA 0.85]

## Comunidades

### 0 · servicios/clinicas-y-centros · Trabajo nocturno de Claude y Programa de Clínicas y centros

Cohesión 0.12 · 114 nodos: Trabajo nocturno de Claude; Programa de Clínicas y centros; Lista de terminado: Oficios; Plan de noches: los 17 programas del catálogo, familia a familia; Catálogo de herramientas de Esclusa; Lista de terminado: Clínicas y centros; Informe de la mañana · 05/12/2026; Informe de la mañana · 07/12/2026 (y 106 más)

### 1 · claude/habilidades · Legal y privacidad y Arquitecto de procesos

Cohesión 0.07 · 92 nodos: Legal y privacidad; Arquitecto de procesos; Jefe comercial; Director financiero; IA y evaluación; Seguridad; Arquitecto técnico; Plan y seguimiento (y 84 más)

### 2 · docs · Registro de decisiones y D-026 · Cada agente sirve a un proceso medido: de 34 se quedan 22

Cohesión 0.06 · 87 nodos: Registro de decisiones; D-026 · Cada agente sirve a un proceso medido: de 34 se quedan 22; Base de datos (D-023, propuesta); Fase 1 del mandato de agentes · Informe de cierre; Informe de la mañana · 29/11/2026; Informe de la mañana · 27/11/2026; Informe de la mañana · 28/11/2026; Identidad y roles: opciones para los socios y, más adelante, los clientes (S3a) (y 79 más)

### 3 · claude/habilidades · CEO digital y Habilidades de los agentes

Cohesión 0.06 · 85 nodos: CEO digital; Habilidades de los agentes; Jefe comercial; Éxito de cliente; CEO digital; Propuestas; Plan y seguimiento; Director comercial (y 77 más)

### 4 · docs · Auditoría de agentes y habilidades frente a los procesos (M-040) y 2026-12-06-seleccion-mercado-y-plan.xlsx

Cohesión 0.16 · 74 nodos: Auditoría de agentes y habilidades frente a los procesos (M-040); 2026-12-06-seleccion-mercado-y-plan.xlsx; Dependencias entre procesos; Mapa de autonomía por proceso, A0–A4 (M-045); P32 · Descubrimiento de procesos; P31 · Calificación de oportunidad; Procesos y estados; P19 · Política de uso y límites (y 66 más)

### 5 · knowledge/agentes · Experto en asesorías, gestorías y despachos y Director financiero

Cohesión 0.1 · 62 nodos: Experto en asesorías, gestorías y despachos; Director financiero; Administración; P29 · Gestión de costes y capacidad; Experto en asesorías y despachos; Coordinación sectorial · Seguros; Especialista en contabilidad y facturación; Proveedores (y 54 más)

### 6 · knowledge/sectores · Coordinación sectorial y seguros y Legal y privacidad

Cohesión 0.11 · 61 nodos: Coordinación sectorial y seguros; Legal y privacidad; Responsable de cumplimiento normativo; Experto en sanidad privada; Arquitecto de procesos; Arquitecto de procesos; Especialista legal y privacidad; Experto en servicios financieros no bancarios (y 53 más)

### 7 · knowledge/sectores · Registro de fuentes y Catálogo de excepciones al abrir un siniestro

Cohesión 0.08 · 60 nodos: Registro de fuentes; Catálogo de excepciones al abrir un siniestro; Normas para abrir un siniestro en una correduría; Finanzas: forma jurídica, facturación, precio y caja (D2); Textos del BOE: facturación, marca y seguro; Paquete de dominio · seguros y corredurías; Glosario de siniestros; Coordinación sectorial y seguros (y 52 más)

### 8 · precedents/oficina · Propuesta de proceso de referencia: siniestros en corredurías y D-011 · Construir primero, clientes desde el 15/02/2027

Cohesión 0.16 · 59 nodos: Propuesta de proceso de referencia: siniestros en corredurías; D-011 · Construir primero, clientes desde el 15/02/2027; Conversaciones con Coordinación sectorial · Seguros; Conversaciones con Arquitecto de procesos; Guion de validación semanal: apertura de siniestros; Memoria de la oficina; Línea base y fichas de métricas · Atalaya; CCS · Consorcio de Compensación de Seguros: riesgos extraordinarios (y 51 más)

### 9 · knowledge/plantillas · Esclusa · empresa-IA y Plan maestro: la empresa completa, sin que se escape nada

Cohesión 0.14 · 54 nodos: Esclusa · empresa-IA; Plan maestro: la empresa completa, sin que se escape nada; Política de uso de inteligencia artificial de Varios · BORRADOR PARA ABOGADO; G0 (puerta de cliente); Servicios a medida; G6 (puerta de cliente); L0 (puerta técnica); Lista de servicios a medida (y 46 más)

### 10 · claude/habilidades · Backend y Especialista en ciberseguridad

Cohesión 0.1 · 51 nodos: Backend; Especialista en ciberseguridad; Plataforma y operaciones; Arquitecto técnico; IA y evaluación; Ingeniero de plataforma y operaciones (DevOps/SRE); Integraciones; Arquitecto de datos e IA (y 43 más)

### 11 · processes/catalog · Índice del conocimiento de Esclusa y P22 · Gestión de errores y reintentos

Cohesión 0.29 · 49 nodos: Índice del conocimiento de Esclusa; P22 · Gestión de errores y reintentos; Catálogo de procesos P01–P38; P28 · Gestión de incidentes; P22 · Gestión de errores y reintentos; Especialista en calidad y riesgos; P11 · Entrega y cierre; P12 · Gestión de cambios (y 41 más)

### 12 · docs/atlas · Guia de Arranque Proyecto v1.4 Diseno Cerrado y Inventario documental

Cohesión 0.24 · 43 nodos: Guia de Arranque Proyecto v1.4 Diseno Cerrado; Inventario documental; Esclusa · empresa-IA, repositorio maestro; Ejecucion agentes; Flujo ceo; Motor conocimiento obsidian; Marco Integral Legal Ciberseguridad IA Espana UE 2026-11-16; Comunicaciones estados (y 35 más)

### 13 · negocio/comercial · Estudios y Objeciones: qué hay detrás y cómo responder sin presionar

Cohesión 0.14 · 42 nodos: Estudios; Objeciones: qué hay detrás y cómo responder sin presionar; Kit para la primera conversación con clientes; Guía de voz; Plantillas; Diagnóstico rápido: una hora en el negocio; Hojas de una página; Propuesta de una página (taller o centro) (y 34 más)

### 14 · precedents/oficina · Acta de protección de la IA y examen de 50 casos y Conversaciones con IA y evaluación

Cohesión 0.26 · 21 nodos: Acta de protección de la IA y examen de 50 casos; L2 (puerta técnica); Conversaciones con IA y evaluación; Reunión: IA y evaluación y Seguridad; 17 · Cerebro, conocimiento y procesos: auditoría e informe; Conversaciones con CEO digital; Conversaciones con Registro de decisiones; Conversaciones con Plan y seguimiento (y 13 más)

### 15 · negocio/_texto · hoja-taller.pdf y hoja-peluqueria.pdf

Cohesión 1.0 · 4 nodos: hoja-taller.pdf; hoja-peluqueria.pdf; hoja-bar.pdf; hoja-visita.pdf

## Huecos

- **Documentos sin ninguna relación** (2): `precedents/projects/2026-11-oficina-de-agentes.md`; `precedents/solutions/busqueda-texto-cerebro.md`
- **Decisiones que no cita ninguna sección** (5): D-008, D-055, D-060, D-064, D-065
- **Procesos sin especialista responsable** (0): ninguno
- **Fuentes registradas que nadie cita** (0): ninguna
- **Referencias rotas** (se citan pero no existen): D-044 ×35, P83 ×2, P84 ×2, P41 ×1, P42 ×1, P43 ×1, P87 ×1, P50 ×1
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

- **¿Por qué «Registro de fuentes» conecta la comunidad 7 con las comunidades 0, 2, 3, 4?**
  _Intermediación alta (0.087): es un puente entre temas._
- **¿Por qué «Trabajo nocturno de Claude» conecta la comunidad 0 con las comunidades 2, 3, 4, 5?**
  _Intermediación alta (0.069): es un puente entre temas._
- **¿Por qué «Registro de decisiones» conecta la comunidad 2 con las comunidades 0, 3, 4, 5?**
  _Intermediación alta (0.043): es un puente entre temas._
- **¿Se aprueba D-019 · Calidad exigente, todo pasa por un socio y cada rechazo se rehace aprendiendo? Sigue en propuesta y la citan 27 secciones.**
  _Una decisión en propuesta que ya sostiene mucho contenido._
- **¿Se aprueba D-033 · Identidad: Keycloak autoalojado para el piloto; los roles siguen en la base de Varios? Sigue en propuesta y la citan 27 secciones.**
  _Una decisión en propuesta que ya sostiene mucho contenido._
- **¿Se aprueba D-027 · Cada proceso tiene un nivel de autonomía A0–A4 con techo y criterio? Sigue en propuesta y la citan 26 secciones.**
  _Una decisión en propuesta que ya sostiene mucho contenido._
- **¿Deberían enlazarse «DECISIONS.md» y «docs/06-seguridad-y-gobierno.md»?**
  _Tratan lo mismo (relación INFERIDA 0.85) pero no se citan._
- **¿Deberían enlazarse «docs/37-catalogo-herramientas.md» y «servicios/00-analisis-competidor.md»?**
  _Tratan lo mismo (relación INFERIDA 0.85) pero no se citan._
- **¿Siguen vigentes D-008, D-055, D-060, D-064? Ningún documento las cita.**
  _Decisiones que nadie menciona._
- **¿Qué es D-044? Se menciona 35 veces pero no existe en el registro.**
  _Referencia rota._
- **¿Qué es P83? Se menciona 2 veces pero no existe en el registro.**
  _Referencia rota._

## Cómo usarlo

- En la oficina, cada agente recibe las secciones que encajan con su encargo **y lo conectado a ellas** (decisiones, procesos, fuentes y secciones relacionadas), con la etiqueta de confianza de cada relación.
- En local: `python3 tools/grafo.py consulta "pregunta"`, `camino "A" "B"` y `explica "X"`.
- Las relaciones INFERIDAS son pistas, no hechos: si una es buena, conviértela en un enlace en el documento y pasará a EXTRACTADA.
