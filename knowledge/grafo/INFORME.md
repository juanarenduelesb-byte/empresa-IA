<!-- Generado por tools/brain_build.py (tools/grafo.py). No editar a mano. -->
# Informe del grafo de conocimiento

Cómo está conectado el cerebro de Varios: qué sostiene todo, qué temas forman grupos, qué conecta temas distintos, qué falta y qué preguntas conviene hacerse. Se regenera con el cerebro (D-018); no forma parte del grafo.

## Resumen

- 8567 nodos: seccion 7545, documento 624, fuente 154, habilidad 65, decision 54, proceso 38, especialista 34, agente 34, puerta 12, departamento 7.
- 12807 relaciones: 54 % EXTRACTADAS (escritas en la fuente), 43 % INFERIDAS (temas compartidos, con puntuación) y 296 AMBIGUAS (para revisar).
- 21 comunidades de temas.

## Nodos centrales

Lo que más cosas conecta. Si cambia, cambia mucho.

1. **Registro de fuentes** (`knowledge/fuentes/registro.md`) · 286 conexiones
2. **Trabajo nocturno de Claude** (`docs/21-trabajo-nocturno.md`) · 238 conexiones
3. **Registro de decisiones** (`DECISIONS.md`) · 206 conexiones
4. **L2 (puerta técnica)** · 132 conexiones
5. **Índice del conocimiento de Varios** (`knowledge/INDEX.md`) · 127 conexiones
6. **D-011 · Construir primero, clientes desde el 15/02/2027** · 123 conexiones
7. **Fase 1 del mandato de agentes · Informe de cierre** (`docs/34-fase1-informe.md`) · 102 conexiones
8. **Estudios** (`knowledge/estudios/README.md`) · 88 conexiones
9. **Catálogo de procesos P01–P38** (`processes/catalog/README.md`) · 85 conexiones
10. **Guia de Arranque Proyecto v1.4 Diseno Cerrado** (`docs/fuentes/Guia_de_Arranque_Proyecto_v1.4_Diseno_Cerrado.md`) · 84 conexiones
11. **Varios · empresa-ia** (`CLAUDE.md`) · 77 conexiones
12. **P22 · Gestión de errores y reintentos** · 74 conexiones

## Puentes entre temas

Nodos por los que pasa el camino entre comunidades distintas (intermediación).

- **Registro de fuentes** · intermediación 0.077 · une la comunidad 4 con 0, 1, 2, 5, 6, 7
- **Trabajo nocturno de Claude** · intermediación 0.046 · une la comunidad 0 con 1, 2, 4, 5, 6, 7
- **Registro de decisiones** · intermediación 0.033 · une la comunidad 0 con 1, 2, 4, 5, 6, 7
- **L2 (puerta técnica)** · intermediación 0.024 · une la comunidad 12 con 0, 1, 2, 4, 5, 6
- **Habilidades de los agentes** · intermediación 0.021 · une la comunidad 6 con 0, 1, 2, 5, 7, 8
- **D-011 · Construir primero, clientes desde el 15/02/2027** · intermediación 0.02 · une la comunidad 2 con 0, 1, 4, 5, 6, 7
- **Índice del conocimiento de Varios** · intermediación 0.009 · une la comunidad 1 con 0, 2, 4, 5, 6, 8
- **Fase 1 del mandato de agentes · Informe de cierre** · intermediación 0.007 · une la comunidad 5 con 0, 1, 2, 4, 6, 7
- **Estudios** · intermediación 0.007 · une la comunidad 18 con 0, 1, 2, 4, 5, 6
- **Arquitecto de procesos** · intermediación 0.007 · une la comunidad 13 con 0, 1, 2, 3, 4, 5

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

### 0 · servicios/clinicas-y-centros · Trabajo nocturno de Claude y Registro de decisiones

Cohesión 0.08 · 144 nodos: Trabajo nocturno de Claude; Registro de decisiones; Programa de Clínicas y centros; Plan de noches: los 17 programas del catálogo, familia a familia; Lista de terminado: Oficios; Lista de terminado: Clínicas y centros; Informe de la mañana · 05/12/2026; Base de datos (D-023, propuesta) (y 136 más)

### 1 · processes/catalog · Auditoría de agentes y habilidades frente a los procesos (M-040) y Índice del conocimiento de Varios

Cohesión 0.16 · 111 nodos: Auditoría de agentes y habilidades frente a los procesos (M-040); Índice del conocimiento de Varios; P22 · Gestión de errores y reintentos; Catálogo de procesos P01–P38; Dependencias entre procesos; Mapa de autonomía por proceso, A0–A4 (M-045); P28 · Gestión de incidentes; P02 · Clasificación y triaje (y 103 más)

### 2 · processes/examenes-puestos · D-011 · Construir primero, clientes desde el 15/02/2027 y Jefe comercial

Cohesión 0.09 · 76 nodos: D-011 · Construir primero, clientes desde el 15/02/2027; Jefe comercial; Varios · empresa-ia; P31 · Calificación de oportunidad; G0 (puerta de cliente); Prospección; Director comercial; Negocio (y 68 más)

### 3 · Agentes de la oficina · Legal y privacidad y Arquitecto de procesos

Cohesión 0.12 · 74 nodos: Legal y privacidad; Arquitecto de procesos; Jefe comercial; Seguridad; Director financiero; Separar hecho, hipótesis y propuesta; Coordinación sectorial · Seguros; IA y evaluación (y 66 más)

### 4 · processes/examenes-puestos · Registro de fuentes y Coordinación sectorial y seguros

Cohesión 0.07 · 73 nodos: Registro de fuentes; Coordinación sectorial y seguros; Catálogo de excepciones al abrir un siniestro; Normas para abrir un siniestro en una correduría; Seguros · Apertura de siniestros en corredurías (proceso de referencia); Paquete de dominio · seguros y corredurías; Borradores legales para abogado (D1); Glosario de siniestros (y 65 más)

### 5 · claude/habilidades · Fase 1 · Mejoras y examen a ciegas de los puestos y Director financiero

Cohesión 0.08 · 66 nodos: Fase 1 · Mejoras y examen a ciegas de los puestos; Director financiero; D-026 · Cada agente sirve a un proceso medido: de 34 se quedan 22; Administración; Fase 1 del mandato de agentes · Informe de cierre; Contabilidad y facturación; D-047 · Umbrales iniciales para todas las métricas de los puestos; Especialista en contabilidad y facturación (y 58 más)

### 6 · claude/habilidades · CEO digital y Habilidades de los agentes

Cohesión 0.07 · 58 nodos: CEO digital; Habilidades de los agentes; Éxito de cliente; Plan y seguimiento; CEO digital; Bibliotecario; Bibliotecario / responsable de conocimiento; Responsable de decisiones y seguimiento (y 50 más)

### 7 · precedents/oficina · Propuesta de proceso de referencia: siniestros en corredurías y Conversaciones con Coordinación sectorial · Seguros

Cohesión 0.16 · 55 nodos: Propuesta de proceso de referencia: siniestros en corredurías; Conversaciones con Coordinación sectorial · Seguros; Conversaciones con Arquitecto de procesos; Guion de validación semanal: apertura de siniestros; Memoria de la oficina; Línea base y fichas de métricas · Atalaya; CCS · Consorcio de Compensación de Seguros: riesgos extraordinarios; AS-IS de apertura de siniestros · Atalaya (y 47 más)

### 8 · processes/examenes-puestos · Backend y Plataforma y operaciones

Cohesión 0.08 · 51 nodos: Backend; Plataforma y operaciones; Arquitecto técnico; Especialista en ciberseguridad; Seguridad; Ingeniero de plataforma y operaciones (DevOps/SRE); Especialista backend; Arquitecto técnico (y 43 más)

### 9 · docs/atlas · Guia de Arranque Proyecto v1.4 Diseno Cerrado y Inventario documental

Cohesión 0.23 · 45 nodos: Guia de Arranque Proyecto v1.4 Diseno Cerrado; Inventario documental; Varios — repositorio maestro; Atlas Evolucion v1.1 Modelo Operativo Procesos y Despliegue; Ejecucion agentes; Flujo ceo; Marco Integral Legal Ciberseguridad IA Espana UE 2026-11-16; Motor conocimiento obsidian (y 37 más)

### 10 · processes/examenes-puestos · Propuestas y Métricas

Cohesión 0.1 · 41 nodos: Propuestas; Métricas; Biblioteca de precedentes; Especialista en automatización; Especialista en costes y proveedores; Especialista en propuestas y licitaciones; Especialista en métricas; Plantillas (y 33 más)

### 11 · knowledge/agentes · Experto en asesorías y despachos y Coordinación sectorial · Seguros

Cohesión 0.21 · 41 nodos: Experto en asesorías y despachos; Coordinación sectorial · Seguros; Experto en sanidad privada; P32 · Descubrimiento de procesos; Experto en servicios financieros; Experto en logística; Experto en industria; Experto en sanidad privada (y 33 más)

### 12 · processes/examenes-puestos · Acta de protección de la IA y examen de 50 casos y Conversaciones con IA y evaluación

Cohesión 0.14 · 36 nodos: L2 (puerta técnica); Acta de protección de la IA y examen de 50 casos; Conversaciones con IA y evaluación; Proveedores; Reunión: IA y evaluación y Seguridad; 17 · Cerebro, conocimiento y procesos: auditoría e informe; Conversaciones con CEO digital; Plan de construcción · 18/11/2026 → 12/02/2027 (y 28 más)

### 13 · processes/examenes-puestos · Arquitecto de procesos y Arquitecto de procesos

Cohesión 0.13 · 29 nodos: Arquitecto de procesos; Arquitecto de procesos; G1 (puerta de cliente); INT-ATLAS · Atlas Evolución v1.1 · modelo operativo, procesos y despliegue; D-027 · Cada proceso tiene un nivel de autonomía A0–A4 con techo y criterio; G2 (puerta de cliente); Responsable de implantación de clientes; Mapa AS-IS · Apertura de siniestros · Correduría Ejemplo (inventada) (y 21 más)

### 14 · processes/examenes-puestos · IA y evaluación y Arquitecto de datos e IA

Cohesión 0.11 · 28 nodos: IA y evaluación; Arquitecto de datos e IA; Datos de prueba; Especialista en evaluación de IA; D-036 · Las versiones de las instrucciones de cada agente se guardan en un historial de solo añadir en el repositorio; Arquitecto de datos e IA; Especialista en evaluación de IA; Casos inventados · Riesgo extraordinario (posible vía Consorcio) (y 20 más)

### 15 · claude/habilidades · Legal y privacidad y Responsable de cumplimiento normativo

Cohesión 0.17 · 24 nodos: Legal y privacidad; Responsable de cumplimiento normativo; Especialista legal y privacidad; Cumplimiento normativo; ¿Es de alto riesgo el sistema de apertura de siniestros? · Correduría Ejemplo, S.L.; UE-RIA-OMNIBUS · Reglamento (UE) 2026/1744 (ómnibus digital sobre IA), que modifica el Reglamento (UE) 2024/1689; Responsable de cumplimiento normativo; Anexo de uso de inteligencia artificial · BORRADOR PARA ABOGADO (y 16 más)

### 16 · knowledge/plantillas · Calidad y riesgo y Plantillas de entregables al cliente (E1)

Cohesión 0.31 · 20 nodos: Calidad y riesgo; L0 (puerta técnica); Plantillas de entregables al cliente (E1); Rúbrica de calidad de entregables y listas de comprobación (C3); Propuesta de diagnóstico · Atalaya Correduría de Seguros (FICTICIA); Propuesta de diagnóstico · [Cliente]; Informe de diagnóstico · [Cliente] · [Proceso]; Plan de piloto · [Cliente] · [Proceso] (y 12 más)

### 17 · processes/examenes-puestos · Diseño y experiencia y Diseñador de producto y experiencia (UX)

Cohesión 0.22 · 19 nodos: Diseño y experiencia; Diseñador de producto y experiencia (UX); Flujo y pantallas: revisar el parte prellenado y decidir si se envía a la aseguradora; Revisión y envío del parte prellenado: flujo y pantallas (borrador para la demo); Panel de aprobación de partes: propuesta para aprobar más rápido sin que se envíe nada solo; Panel de aprobación · respuesta al encargo de envío automático y aviso de excepciones; LEY-ACCESIBILIDAD-11-2023 · Ley 11/2023 (accesibilidad de productos y servicios, transpone la Directiva (UE) 2019/882); Diseñador de producto y experiencia (UX) (y 11 más)

### 18 · negocio/comercial · Estudios y Obsidian: el cerebro abierto en tu equipo

Cohesión 0.22 · 18 nodos: Estudios; Obsidian: el cerebro abierto en tu equipo; Negocio: finanzas y comercial; Integraciones; Inicio · cerebro de Varios; Estudio de prospectos: automatización para pymes (Álvaro, noviembre de 2026); D-021 · El cerebro se abre en Obsidian: el repositorio es el vault; Comercial (y 10 más)

### 19 · processes/examenes-puestos · Integraciones y Integraciones (int) · Respuesta al encargo: credencial del portal y envío directo de partes

Cohesión 0.69 · 9 nodos: Integraciones; L3 (puerta técnica); Integraciones (int) · Respuesta al encargo: credencial del portal y envío directo de partes; Ficha de integración · Buzón de siniestros (Microsoft 365) · borrador; Propuesta · Parte en el portal de una aseguradora sin API; Propuesta: rellenar el parte en el portal de la aseguradora (sin API); Conector del portal de la aseguradora: respuesta al encargo; Ficha de integración: lectura del buzón de siniestros (Microsoft 365) (y 1 más)

### 20 · processes/examenes-puestos · Resultados del examen de extracción: por qué no suma y Examen de extracción: por qué no cuadran las cifras

Cohesión 1.0 · 2 nodos: Resultados del examen de extracción: por qué no suma; Examen de extracción: por qué no cuadran las cifras

## Huecos

- **Documentos sin ninguna relación** (2): `precedents/projects/2026-11-oficina-de-agentes.md`; `precedents/solutions/busqueda-texto-cerebro.md`
- **Decisiones que no cita ninguna sección** (1): D-008
- **Procesos sin especialista responsable** (0): ninguno
- **Fuentes registradas que nadie cita** (0): ninguna
- **Referencias rotas** (se citan pero no existen): D-044 ×18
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

- **¿Por qué «Registro de fuentes» conecta la comunidad 4 con las comunidades 0, 1, 2, 5?**
  _Intermediación alta (0.077): es un puente entre temas._
- **¿Por qué «Trabajo nocturno de Claude» conecta la comunidad 0 con las comunidades 1, 2, 4, 5?**
  _Intermediación alta (0.046): es un puente entre temas._
- **¿Por qué «Registro de decisiones» conecta la comunidad 0 con las comunidades 1, 2, 4, 5?**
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
- **¿Qué es D-044? Se menciona 18 veces pero no existe en el registro.**
  _Referencia rota._

## Cómo usarlo

- En la oficina, cada agente recibe las secciones que encajan con su encargo **y lo conectado a ellas** (decisiones, procesos, fuentes y secciones relacionadas), con la etiqueta de confianza de cada relación.
- En local: `python3 tools/grafo.py consulta "pregunta"`, `camino "A" "B"` y `explica "X"`.
- Las relaciones INFERIDAS son pistas, no hechos: si una es buena, conviértela en un enlace en el documento y pasará a EXTRACTADA.
