<!-- Generado por tools/brain_build.py (tools/grafo.py). No editar a mano. -->
# Informe del grafo de conocimiento

Cómo está conectado el cerebro de Varios: qué sostiene todo, qué temas forman grupos, qué conecta temas distintos, qué falta y qué preguntas conviene hacerse. Se regenera con el cerebro (D-018); no forma parte del grafo.

## Resumen

- 5330 nodos: seccion 4556, documento 396, fuente 151, habilidad 65, proceso 38, decision 37, especialista 34, agente 34, puerta 12, departamento 7.
- 7867 relaciones: 64 % EXTRACTADAS (escritas en la fuente), 35 % INFERIDAS (temas compartidos, con puntuación) y 83 AMBIGUAS (para revisar).
- 14 comunidades de temas.

## Nodos centrales

Lo que más cosas conecta. Si cambia, cambia mucho.

1. **Registro de fuentes** (`knowledge/fuentes/registro.md`) · 258 conexiones
2. **Registro de decisiones** (`DECISIONS.md`) · 151 conexiones
3. **Trabajo nocturno de Claude** (`docs/21-trabajo-nocturno.md`) · 129 conexiones
4. **Índice del conocimiento de Varios** (`knowledge/INDEX.md`) · 123 conexiones
5. **Guia de Arranque Proyecto v1.4 Diseno Cerrado** (`docs/fuentes/Guia_de_Arranque_Proyecto_v1.4_Diseno_Cerrado.md`) · 87 conexiones
6. **Catálogo de procesos P01–P38** (`processes/catalog/README.md`) · 84 conexiones
7. **L2 (puerta técnica)** · 76 conexiones
8. **Varios · empresa-ia** (`CLAUDE.md`) · 71 conexiones
9. **Habilidades de los agentes** (`claude/habilidades/README.md`) · 70 conexiones
10. **P22 · Gestión de errores y reintentos** · 67 conexiones
11. **Mapa de autonomía por proceso, A0–A4 (M-045)** (`docs/29-autonomia.md`) · 67 conexiones
12. **Auditoría de agentes y habilidades frente a los procesos (M-040)** (`docs/28-auditoria-agentes.md`) · 64 conexiones

## Puentes entre temas

Nodos por los que pasa el camino entre comunidades distintas (intermediación).

- **Registro de fuentes** · intermediación 0.151 · une la comunidad 1 con 2, 3, 4, 5, 6, 7
- **Registro de decisiones** · intermediación 0.049 · une la comunidad 3 con 1, 2, 4, 5, 6, 7
- **Habilidades de los agentes** · intermediación 0.048 · une la comunidad 2 con 0, 3, 4, 5, 6, 7
- **Trabajo nocturno de Claude** · intermediación 0.043 · une la comunidad 3 con 1, 2, 4, 5, 6, 7
- **L2 (puerta técnica)** · intermediación 0.025 · une la comunidad 12 con 1, 2, 3, 4, 5, 6
- **Índice del conocimiento de Varios** · intermediación 0.017 · une la comunidad 6 con 1, 2, 3, 4, 5, 7
- **Guia de Arranque Proyecto v1.4 Diseno Cerrado** · intermediación 0.015 · une la comunidad 10 con 2, 3, 4, 6, 7, 8
- **D-011 · Construir primero, clientes desde el 15/02/2027** · intermediación 0.012 · une la comunidad 5 con 1, 2, 3, 4, 6, 7
- **Estudios** · intermediación 0.009 · une la comunidad 13 con 1, 2, 3, 4, 5, 6
- **Experto en asesorías y despachos** · intermediación 0.008 · une la comunidad 2 con 0, 1, 7, 10, 11, 12

## Conexiones sorprendentes

Secciones de carpetas y comunidades distintas que tratan lo mismo y no se enlazan. Relación INFERIDA: compruébala.

- `knowledge/plantillas/entregables/02-informe-diagnostico.md` › 3.5 Riesgo  ↔  `processes/templates/proceso-cliente.md` › 4. Riesgo  [INFERIDA 0.85]
- `docs/26-web-clientes.md` › 4. Requisitos legales de la web  ↔  `knowledge/fuentes/registro.md` › LSSI-34-2002  [INFERIDA 0.85]
- `docs/28-auditoria-agentes.md` › Criterio  ↔  `knowledge/fuentes/registro.md` › ANTHROPIC-AGENTES  [INFERIDA 0.85]
- `docs/29-autonomia.md` › Niveles  ↔  `knowledge/fuentes/registro.md` › KNIGHT-NIVELES-AUTONOMIA  [INFERIDA 0.85]
- `docs/fuentes/Guia_de_Arranque_Proyecto_v1.4_Diseno_Cerrado.md` › 4.1 Reintentos y operaciones duplicadas  ↔  `processes/catalog/P22-gestion-de-errores-y-reintentos.md` › 4. Actividades y tareas  [INFERIDA 0.75]
- `docs/fuentes/Guia_de_Arranque_Proyecto_v1.4_Diseno_Cerrado.md` › 4.1 Reintentos y operaciones duplicadas  ↔  `processes/catalog/P22-gestion-de-errores-y-reintentos.md` › 9. Entradas y salidas de cada tarea  [INFERIDA 0.75]
- `docs/fuentes/Marco_Integral_Legal_Ciberseguridad_IA_Espana_UE_2026-11-16.md` › 2.5 Encargados y subencargados  ↔  `governance/legal/borradores/02-encargo-tratamiento.md` › 7. Comprobación del art. 28.3 RGPD  [INFERIDA 0.75]
- `docs/fuentes/Marco_Integral_Legal_Ciberseguridad_IA_Espana_UE_2026-11-16.md` › 8.1 LSSI-CE, web y comercio electrónico  ↔  `knowledge/fuentes/registro.md` › LSSI-34-2002  [INFERIDA 0.75]
- `governance/legal/borradores/01-contrato-marco-servicios.md` › Anexo 1 · Modelo de pedido (resumen)  ↔  `knowledge/plantillas/entregables/01-propuesta-diagnostico.md` › 7. Condiciones, fuentes y anexos  [INFERIDA 0.75]
- `governance/legal/borradores/03-acuerdo-confidencialidad.md` › Acuerdo de confidencialidad (mutuo) · BORRADOR PARA ABOGADO  ↔  `knowledge/plantillas/entregables/01-propuesta-diagnostico.md` › 6. Siguientes pasos  [INFERIDA 0.75]

## Comunidades

### 0 · claude/habilidades · Legal y privacidad y Arquitecto de procesos

Cohesión 0.05 · 108 nodos: Legal y privacidad; Arquitecto de procesos; Seguridad; Coordinación sectorial · Seguros; Director financiero; Jefe comercial; Separar hecho, hipótesis y propuesta; Arquitecto técnico (y 100 más)

### 1 · knowledge/sectores · Registro de fuentes y Coordinación sectorial y seguros

Cohesión 0.06 · 103 nodos: Registro de fuentes; Coordinación sectorial y seguros; Responsable de cumplimiento normativo; Experto en sanidad privada; Experto en servicios financieros no bancarios; Especialista legal y privacidad; P33 · Diseño y validación TO-BE; Catálogo de excepciones al abrir un siniestro (y 95 más)

### 2 · claude/habilidades · Habilidades de los agentes y Administración

Cohesión 0.1 · 97 nodos: Habilidades de los agentes; Administración; Experto en asesorías y despachos; Backend; Arquitecto de procesos; Agentes de la oficina; Jefe comercial; Director financiero (y 89 más)

### 3 · docs · Trabajo nocturno de Claude y Registro de decisiones

Cohesión 0.08 · 91 nodos: Trabajo nocturno de Claude; Registro de decisiones; Base de datos (D-023, propuesta); Informe de la mañana · 27/11/2026; Informe de la mañana · 28/11/2026; Identidad y roles: opciones para los socios y, más adelante, los clientes (S3a); Plan maestro: la empresa completa, sin que se escape nada; Informe de la mañana · 26/11/2026 (y 83 más)

### 4 · processes/runbooks · Auditoría de agentes y habilidades frente a los procesos (M-040) y Dependencias entre procesos

Cohesión 0.19 · 61 nodos: Auditoría de agentes y habilidades frente a los procesos (M-040); Dependencias entre procesos; Mapa de autonomía por proceso, A0–A4 (M-045); Procesos y estados; P02 · Clasificación y triaje; P10 · Aprobación humana; P19 · Política de uso y límites; P29 · Gestión de costes y capacidad (y 53 más)

### 5 · precedents/oficina · Propuesta de proceso de referencia: siniestros en corredurías y Conversaciones con Coordinación sectorial · Seguros

Cohesión 0.15 · 58 nodos: Propuesta de proceso de referencia: siniestros en corredurías; Conversaciones con Coordinación sectorial · Seguros; D-011 · Construir primero, clientes desde el 15/02/2027; Guion de validación semanal: apertura de siniestros; Conversaciones con Arquitecto de procesos; Memoria de la oficina; Línea base y fichas de métricas · Atalaya; CCS · Consorcio de Compensación de Seguros: riesgos extraordinarios (y 50 más)

### 6 · processes/catalog · Índice del conocimiento de Varios y Arquitecto de procesos

Cohesión 0.16 · 49 nodos: Índice del conocimiento de Varios; Arquitecto de procesos; P32 · Descubrimiento de procesos; P38 · Gestión de despliegue por cliente; P31 · Calificación de oportunidad; P33 · Diseño y validación TO-BE; Director comercial; Atlas Evolucion v1.1 Modelo Operativo Procesos y Despliegue (y 41 más)

### 7 · knowledge/ingenieria · Varios · empresa-ia y CEO digital

Cohesión 0.13 · 44 nodos: Varios · empresa-ia; CEO digital; Especialista en ciberseguridad; Ingeniero de plataforma y operaciones (DevOps/SRE); Responsable de decisiones y seguimiento; Arquitecto de datos e IA; Bibliotecario / responsable de conocimiento; Biblioteca de precedentes (y 36 más)

### 8 · processes/catalog · P22 · Gestión de errores y reintentos y Catálogo de procesos P01–P38

Cohesión 0.47 · 38 nodos: P22 · Gestión de errores y reintentos; Catálogo de procesos P01–P38; P28 · Gestión de incidentes; P22 · Gestión de errores y reintentos; P27 · Gestión de proveedores y dependencias; P13 · Aprendizaje y actualización de la wiki; P05 · Diseño del plan; P11 · Entrega y cierre (y 30 más)

### 9 · knowledge/plantillas · Matriz de aprobaciones · BORRADOR y Plantillas de entregables al cliente (E1)

Cohesión 0.21 · 33 nodos: G0 (puerta de cliente); L0 (puerta técnica); Matriz de aprobaciones · BORRADOR; Plantillas de entregables al cliente (E1); G2 (puerta de cliente); Propuesta de diagnóstico · Atalaya Correduría de Seguros (FICTICIA); G6 (puerta de cliente); Rúbrica de calidad de entregables y listas de comprobación (C3) (y 25 más)

### 10 · docs/atlas · Guia de Arranque Proyecto v1.4 Diseno Cerrado y Flujo ceo

Cohesión 0.37 · 32 nodos: Guia de Arranque Proyecto v1.4 Diseno Cerrado; Flujo ceo; Ejecucion agentes; Motor conocimiento obsidian; Marco Integral Legal Ciberseguridad IA Espana UE 2026-11-16; 12 · Ciclo de vida de un proyecto con cliente; Comunicaciones estados; 08 · Seguridad, identidad y aislamiento de clientes (y 24 más)

### 11 · knowledge/administracion-finanzas · Experto en asesorías, gestorías y despachos y Especialista en contabilidad y facturación

Cohesión 0.19 · 31 nodos: Experto en asesorías, gestorías y despachos; Especialista en contabilidad y facturación; Director financiero (CFO); Especialista administrativo; Finanzas: forma jurídica, facturación, precio y caja (D2); Especialista financiero; VERIFACTU-RDL43 · Real Decreto-ley 43/2026: aplazamiento de la adaptación de los sistemas informáticos de facturación (Verifactu); Experto en asesorías, gestorías y despachos (y 23 más)

### 12 · precedents/oficina · Acta de protección de la IA y examen de 50 casos y Conversaciones con IA y evaluación

Cohesión 0.29 · 19 nodos: Acta de protección de la IA y examen de 50 casos; L2 (puerta técnica); Conversaciones con IA y evaluación; Reunión: IA y evaluación y Seguridad; Conversaciones con CEO digital; Conversaciones con Registro de decisiones; Conversaciones con Bibliotecario; Plan de construcción · 18/11/2026 → 12/02/2027 (y 11 más)

### 13 · knowledge/estudios · Estudios y Integraciones

Cohesión 0.43 · 8 nodos: Estudios; Integraciones; Motor de conocimiento; Contratos de datos; Estudio de prospectos: automatización para pymes (Álvaro, noviembre de 2026); Pruebas de integración; Conocimiento; Conectores

## Huecos

- **Documentos sin ninguna relación** (2): `precedents/projects/2026-11-oficina-de-agentes.md`; `precedents/solutions/busqueda-texto-cerebro.md`
- **Decisiones que no cita ninguna sección** (2): D-008, D-034
- **Procesos sin especialista responsable** (0): ninguno
- **Fuentes registradas que nadie cita** (0): ninguna
- **Referencias rotas** (se citan pero no existen): ninguna
- **Enlaces ambiguos** (un nombre de archivo con varios destinos): 20
  - `knowledge/estudios/README.md` → `README.md`
  - `knowledge/estudios/README.md` → `claude/habilidades/README.md`
  - `knowledge/estudios/README.md` → `docs/atlas/README.md`
  - `knowledge/estudios/README.md` → `docs/informes/README.md`
  - `knowledge/estudios/README.md` → `governance/README.md`
  - `knowledge/estudios/README.md` → `governance/legal/borradores/README.md`
  - `knowledge/estudios/README.md` → `governance/socios/README.md`
  - `knowledge/estudios/README.md` → `integrations/README.md`
  - `knowledge/estudios/README.md` → `integrations/catalog/README.md`
  - `knowledge/estudios/README.md` → `integrations/connectors/README.md`

## Preguntas sugeridas

_Preguntas que este grafo ayuda a responder o que conviene decidir:_

- **¿Por qué «Registro de fuentes» conecta la comunidad 1 con las comunidades 2, 3, 4, 5?**
  _Intermediación alta (0.151): es un puente entre temas._
- **¿Por qué «Registro de decisiones» conecta la comunidad 3 con las comunidades 1, 2, 4, 5?**
  _Intermediación alta (0.049): es un puente entre temas._
- **¿Por qué «Habilidades de los agentes» conecta la comunidad 2 con las comunidades 0, 3, 4, 5?**
  _Intermediación alta (0.048): es un puente entre temas._
- **¿Se aprueba D-019 · Calidad exigente, todo pasa por un socio y cada rechazo se rehace aprendiendo? Sigue en propuesta y la citan 24 secciones.**
  _Una decisión en propuesta que ya sostiene mucho contenido._
- **¿Se aprueba D-033 · Identidad: Keycloak autoalojado para el piloto; los roles siguen en la base de Varios? Sigue en propuesta y la citan 22 secciones.**
  _Una decisión en propuesta que ya sostiene mucho contenido._
- **¿Se aprueba D-030 · La oficina mejora evolucionando sus instrucciones contra un examen, no sus modelos? Sigue en propuesta y la citan 20 secciones.**
  _Una decisión en propuesta que ya sostiene mucho contenido._
- **¿Deberían enlazarse «knowledge/plantillas/entregables/02-informe-diagnostico.md» y «processes/templates/proceso-cliente.md»?**
  _Tratan lo mismo (relación INFERIDA 0.85) pero no se citan._
- **¿Deberían enlazarse «docs/26-web-clientes.md» y «knowledge/fuentes/registro.md»?**
  _Tratan lo mismo (relación INFERIDA 0.85) pero no se citan._
- **¿Siguen vigentes D-008, D-034? Ningún documento las cita.**
  _Decisiones que nadie menciona._

## Cómo usarlo

- En la oficina, cada agente recibe las secciones que encajan con su encargo **y lo conectado a ellas** (decisiones, procesos, fuentes y secciones relacionadas), con la etiqueta de confianza de cada relación.
- En local: `python3 tools/grafo.py consulta "pregunta"`, `camino "A" "B"` y `explica "X"`.
- Las relaciones INFERIDAS son pistas, no hechos: si una es buena, conviértela en un enlace en el documento y pasará a EXTRACTADA.
