<!-- Generado por tools/brain_build.py (tools/grafo.py). No editar a mano. -->
# Informe del grafo de conocimiento

Cómo está conectado el cerebro de Esclusa: qué sostiene todo, qué temas forman grupos, qué conecta temas distintos, qué falta y qué preguntas conviene hacerse. Se regenera con el cerebro (D-018); no forma parte del grafo.

## Resumen

- 9904 nodos: seccion 8779, documento 717, fuente 158, habilidad 65, decision 60, proceso 38, especialista 34, agente 34, puerta 12, departamento 7.
- 15054 relaciones: 50 % EXTRACTADAS (escritas en la fuente), 47 % INFERIDAS (temas compartidos, con puntuación) y 411 AMBIGUAS (para revisar).
- 21 comunidades de temas.

## Nodos centrales

Lo que más cosas conecta. Si cambia, cambia mucho.

1. **Registro de fuentes** (`knowledge/fuentes/registro.md`) · 297 conexiones
2. **Trabajo nocturno de Claude** (`docs/21-trabajo-nocturno.md`) · 276 conexiones
3. **Registro de decisiones** (`DECISIONS.md`) · 220 conexiones
4. **L2 (puerta técnica)** · 163 conexiones
5. **D-011 · Construir primero, clientes desde el 15/02/2027** · 136 conexiones
6. **Índice del conocimiento de Esclusa** (`knowledge/INDEX.md`) · 127 conexiones
7. **Fase 1 del mandato de agentes · Informe de cierre** (`docs/34-fase1-informe.md`) · 104 conexiones
8. **Estudios** (`knowledge/estudios/README.md`) · 89 conexiones
9. **Esclusa · empresa-IA** (`CLAUDE.md`) · 86 conexiones
10. **Catálogo de procesos P01–P38** (`processes/catalog/README.md`) · 85 conexiones
11. **Guia de Arranque Proyecto v1.4 Diseno Cerrado** (`docs/fuentes/Guia_de_Arranque_Proyecto_v1.4_Diseno_Cerrado.md`) · 84 conexiones
12. **P22 · Gestión de errores y reintentos** · 77 conexiones

## Puentes entre temas

Nodos por los que pasa el camino entre comunidades distintas (intermediación).

- **Registro de fuentes** · intermediación 0.069 · une la comunidad 3 con 0, 1, 2, 5, 6, 7
- **Trabajo nocturno de Claude** · intermediación 0.053 · une la comunidad 0 con 1, 2, 3, 5, 6, 7
- **L2 (puerta técnica)** · intermediación 0.034 · une la comunidad 11 con 0, 1, 2, 3, 5, 6
- **Registro de decisiones** · intermediación 0.033 · une la comunidad 0 con 1, 2, 3, 5, 6, 7
- **Habilidades de los agentes** · intermediación 0.019 · une la comunidad 2 con 0, 1, 3, 4, 6, 7
- **D-011 · Construir primero, clientes desde el 15/02/2027** · intermediación 0.018 · une la comunidad 9 con 0, 1, 2, 3, 5, 6
- **Índice del conocimiento de Esclusa** · intermediación 0.008 · une la comunidad 1 con 0, 2, 3, 5, 6, 7
- **Arquitecto de procesos** · intermediación 0.006 · une la comunidad 13 con 1, 2, 3, 4, 5, 6
- **Fase 1 del mandato de agentes · Informe de cierre** · intermediación 0.006 · une la comunidad 9 con 0, 1, 2, 3, 5, 6
- **Guia de Arranque Proyecto v1.4 Diseno Cerrado** · intermediación 0.005 · une la comunidad 8 con 0, 1, 2, 5, 10, 12

## Conexiones sorprendentes

Secciones de carpetas y comunidades distintas que tratan lo mismo y no se enlazan. Relación INFERIDA: compruébala.

- `DECISIONS.md` › D-005 — Aislamiento multi-cliente  ↔  `docs/06-seguridad-y-gobierno.md` › Multi-tenancy  [INFERIDA 0.85]
- `docs/fuentes/Guia_de_Arranque_Proyecto_v1.4_Diseno_Cerrado.md` › 4.1 Reintentos y operaciones duplicadas  ↔  `processes/catalog/P22-gestion-de-errores-y-reintentos.md` › 9. Entradas y salidas de cada tarea  [INFERIDA 0.85]
- `governance/legal/borradores/05-matriz-aprobaciones.md` › 4. Reglas de la aprobación  ↔  `knowledge/fuentes/registro.md` › ZAPIER-HITL  [INFERIDA 0.85]
- `governance/legal/borradores/06-politica-uso-ia.md` › 8. Alfabetización en IA (art. 4)  ↔  `knowledge/fuentes/registro.md` › RIA-ART4-ALFABETIZACION  [INFERIDA 0.85]
- `knowledge/agentes/seg.md` › Catálogo de excepciones · ejemplo con datos inventados  ↔  `processes/examenes-puestos/seg/salidas/c2-A.md` › Caso 3 · Choque de dos coches con solo daños materiales: listo con cambios  [INFERIDA 0.85]
- `knowledge/plantillas/entregables/02-informe-diagnostico.md` › 3.5 Riesgo  ↔  `processes/templates/proceso-cliente.md` › 4. Riesgo  [INFERIDA 0.85]
- `docs/21-trabajo-nocturno.md` › Panel de control  ↔  `tools/panel/README.md` › Página del panel de control  [INFERIDA 0.85]
- `docs/21-trabajo-nocturno.md` › Registro  ↔  `web/varios/README.md` › Repaso de la última tanda web (10/12, 04:20)  [INFERIDA 0.85]
- `docs/26-web-clientes.md` › 4. Requisitos legales de la web  ↔  `knowledge/fuentes/registro.md` › LSSI-34-2002  [INFERIDA 0.85]
- `docs/27-finanzas.md` › 4. Modelo de precio y previsión de caja  ↔  `negocio/_texto/knowledge/administracion-finanzas/hojas/precio-y-caja.xlsx.md` › Hoja «Léeme»  [INFERIDA 0.85]

## Comunidades

### 0 · servicios/clinicas-y-centros · Trabajo nocturno de Claude y Registro de decisiones

Cohesión 0.08 · 160 nodos: Trabajo nocturno de Claude; Registro de decisiones; Programa de Clínicas y centros; Lista de terminado: Oficios; Plan de noches: los 17 programas del catálogo, familia a familia; Catálogo de herramientas de Esclusa; Lista de terminado: Clínicas y centros; Base de datos (D-023, propuesta) (y 152 más)

### 1 · processes/catalog · Auditoría de agentes y habilidades frente a los procesos (M-040) y P22 · Gestión de errores y reintentos

Cohesión 0.14 · 128 nodos: Auditoría de agentes y habilidades frente a los procesos (M-040); P22 · Gestión de errores y reintentos; Índice del conocimiento de Esclusa; Catálogo de procesos P01–P38; Dependencias entre procesos; Mapa de autonomía por proceso, A0–A4 (M-045); P28 · Gestión de incidentes; CEO digital (y 120 más)

### 2 · processes/examenes-puestos · Jefe comercial y Éxito de cliente

Cohesión 0.05 · 115 nodos: Jefe comercial; Éxito de cliente; Habilidades de los agentes; P31 · Calificación de oportunidad; Plan y seguimiento; CEO digital; Propuestas; Métricas (y 107 más)

### 3 · processes/examenes-puestos · Registro de fuentes y Contabilidad y facturación

Cohesión 0.07 · 92 nodos: Registro de fuentes; Contabilidad y facturación; Coordinación sectorial y seguros; Experto en asesorías, gestorías y despachos; Catálogo de excepciones al abrir un siniestro; 17 · Cerebro, conocimiento y procesos: auditoría e informe; Especialista en contabilidad y facturación; Normas para abrir un siniestro en una correduría (y 84 más)

### 4 · claude/habilidades · Legal y privacidad y Arquitecto de procesos

Cohesión 0.12 · 72 nodos: Legal y privacidad; Arquitecto de procesos; Jefe comercial; Seguridad; Director financiero; Separar hecho, hipótesis y propuesta; Coordinación sectorial · Seguros; IA y evaluación (y 64 más)

### 5 · knowledge/plantillas · Esclusa · empresa-IA y Plan maestro: la empresa completa, sin que se escape nada

Cohesión 0.09 · 69 nodos: Esclusa · empresa-IA; Plan maestro: la empresa completa, sin que se escape nada; Política de uso de inteligencia artificial de Varios · BORRADOR PARA ABOGADO; Servicios a medida; G6 (puerta de cliente); L0 (puerta técnica); Negocio; D-059 · empresa-IA es la parte de servicios de Esclusa y su oficina oficial (y 61 más)

### 6 · processes/examenes-puestos · Experto en asesorías y despachos y Experto en industria

Cohesión 0.11 · 65 nodos: Experto en asesorías y despachos; Experto en industria; Experto en sanidad privada; P32 · Descubrimiento de procesos; Experto en logística; Coordinación sectorial · Seguros; P33 · Diseño y validación TO-BE; Experto en sanidad privada (y 57 más)

### 7 · precedents/oficina · Propuesta de proceso de referencia: siniestros en corredurías y Conversaciones con Coordinación sectorial · Seguros

Cohesión 0.16 · 56 nodos: Propuesta de proceso de referencia: siniestros en corredurías; Conversaciones con Coordinación sectorial · Seguros; Guion de validación semanal: apertura de siniestros; Conversaciones con Arquitecto de procesos; Memoria de la oficina; Línea base y fichas de métricas · Atalaya; CCS · Consorcio de Compensación de Seguros: riesgos extraordinarios; AS-IS de apertura de siniestros · Atalaya (y 48 más)

### 8 · docs/atlas · Guia de Arranque Proyecto v1.4 Diseno Cerrado y Inventario documental

Cohesión 0.19 · 51 nodos: Guia de Arranque Proyecto v1.4 Diseno Cerrado; Inventario documental; Esclusa · empresa-IA, repositorio maestro; Atlas Evolucion v1.1 Modelo Operativo Procesos y Despliegue; Ejecucion agentes; Flujo ceo; Marco Integral Legal Ciberseguridad IA Espana UE 2026-11-16; Motor conocimiento obsidian (y 43 más)

### 9 · processes/examenes-puestos · D-011 · Construir primero, clientes desde el 15/02/2027 y Fase 1 · Mejoras y examen a ciegas de los puestos

Cohesión 0.14 · 47 nodos: D-011 · Construir primero, clientes desde el 15/02/2027; Fase 1 · Mejoras y examen a ciegas de los puestos; Administración; D-026 · Cada agente sirve a un proceso medido: de 34 se quedan 22; Fase 1 del mandato de agentes · Informe de cierre; Examen a ciegas de los 22 puestos (X7); Forma jurídica: trámites, orden, responsables y preguntas al gestor; D-046 · El Director financiero es el jefe de Administración (y 39 más)

### 10 · processes/examenes-puestos · Backend y Plataforma y operaciones

Cohesión 0.09 · 45 nodos: Backend; Plataforma y operaciones; Arquitecto técnico; Seguridad; Ingeniero de plataforma y operaciones (DevOps/SRE); Expedientes de siniestro abiertos: tabla, migración, endpoint y pruebas; Expedientes de siniestro abiertos: tabla, migración, endpoint y pruebas; Plan de copias y restauración · base de datos del piloto (y 37 más)

### 11 · processes/examenes-puestos · Acta de protección de la IA y examen de 50 casos y Conversaciones con IA y evaluación

Cohesión 0.13 · 40 nodos: L2 (puerta técnica); Acta de protección de la IA y examen de 50 casos; Conversaciones con IA y evaluación; Proveedores; Reunión: IA y evaluación y Seguridad; Conversaciones con CEO digital; Plan de construcción · 18/11/2026 → 12/02/2027; Conversaciones con Registro de decisiones (y 32 más)

### 12 · processes/examenes-puestos · Director financiero y P29 · Gestión de costes y capacidad

Cohesión 0.12 · 35 nodos: Director financiero; P29 · Gestión de costes y capacidad; D-047 · Umbrales iniciales para todas las métricas de los puestos; Director financiero (CFO); Especialista en costes y proveedores; Margen del diagnóstico para Correduría Ejemplo, S.L. (inventada); Especialista financiero; Factura de noviembre del proveedor de modelos: no la pago ni la imputo a Correduría Ejemplo (y 27 más)

### 13 · processes/catalog · Arquitecto de procesos y Arquitecto de procesos

Cohesión 0.18 · 30 nodos: Arquitecto de procesos; Arquitecto de procesos; G1 (puerta de cliente); INT-ATLAS · Atlas Evolución v1.1 · modelo operativo, procesos y despliegue; P33 · Diseño y validación TO-BE; D-027 · Cada proceso tiene un nivel de autonomía A0–A4 con techo y criterio; P34 · Gestión de definiciones de proceso; P32 · Descubrimiento de procesos (y 22 más)

### 14 · processes/examenes-puestos · IA y evaluación y Datos de prueba

Cohesión 0.14 · 21 nodos: IA y evaluación; Datos de prueba; D-030 · La oficina mejora evolucionando sus instrucciones contra un examen, no sus modelos; D-036 · Las versiones de las instrucciones de cada agente se guardan en un historial de solo añadir en el repositorio; Versiones de las instrucciones de los agentes (S4b); Datos de prueba (dat) · Respuesta al encargo sobre los 5 casos de reserva fallados; Casos inventados · Riesgo extraordinario (posible vía Consorcio); Clasificación de mensajes de siniestros: ¿cambiamos al modelo barato? (y 13 más)

### 15 · processes/examenes-puestos · Legal y privacidad y Responsable de cumplimiento normativo

Cohesión 0.22 · 21 nodos: Legal y privacidad; Responsable de cumplimiento normativo; ¿Es de alto riesgo el sistema de apertura de siniestros? · Correduría Ejemplo, S.L.; Cumplimiento normativo; ¿Es de alto riesgo el sistema de apertura de siniestros? Respuesta razonada para revisar con el abogado; Anexo de uso de inteligencia artificial · BORRADOR PARA ABOGADO; Registro de actividades de tratamiento · Apertura de siniestros con Correduría Ejemplo, S.L. (inventada); Borrador de entrada del registro de tratamientos: piloto de apertura de siniestros con Correduría Ejemplo (y 13 más)

### 16 · negocio/finanzas · 2026-12-06-seleccion-mercado-y-plan.xlsx y Estudios

Cohesión 0.23 · 18 nodos: 2026-12-06-seleccion-mercado-y-plan.xlsx; Estudios; precio-y-caja.xlsx; Selección de mercado y plan de negocio de los programas (v4); Negocio: finanzas y comercial; Estudio de prospectos: automatización para pymes (Álvaro, noviembre de 2026); Propuesta de diagnóstico · Correduría Ejemplo; Mercado (y 10 más)

### 17 · processes/examenes-puestos · Diseño y experiencia y Diseñador de producto y experiencia (UX)

Cohesión 0.22 · 18 nodos: Diseño y experiencia; Diseñador de producto y experiencia (UX); Flujo y pantallas: revisar el parte prellenado y decidir si se envía a la aseguradora; Revisión y envío del parte prellenado: flujo y pantallas (borrador para la demo); Panel de aprobación · respuesta al encargo de envío automático y aviso de excepciones; Panel de aprobación de partes: propuesta para aprobar más rápido sin que se envíe nada solo; LEY-ACCESIBILIDAD-11-2023 · Ley 11/2023 (accesibilidad de productos y servicios, transpone la Directiva (UE) 2019/882); Diseñador de producto y experiencia (UX) (y 10 más)

### 18 · processes/examenes-puestos · Integraciones y Integraciones (int) · Respuesta al encargo: credencial del portal y envío directo de partes

Cohesión 0.43 · 16 nodos: Integraciones; L3 (puerta técnica); Integraciones (int) · Respuesta al encargo: credencial del portal y envío directo de partes; Ficha de integración · Buzón de siniestros (Microsoft 365) · borrador; Conector del portal de la aseguradora: respuesta al encargo; Propuesta · Parte en el portal de una aseguradora sin API; Ficha de integración: buzón de siniestros (Microsoft 365), solo lectura; Propuesta: el parte en el portal de una aseguradora sin API (y 8 más)

### 19 · processes/examenes-puestos · Experto en servicios financieros y Cuestionario de proveedor TIC de «Entidad de Pago Ejemplo»: borrador de respuestas

Cohesión 0.47 · 11 nodos: Experto en servicios financieros; Cuestionario de proveedor TIC de «Entidad de Pago Ejemplo»: borrador de respuestas; Claves del sector y encaje DORA: Gestora Ejemplo, SGIIC (datos inventados); Fintech Ejemplo: paso de decisión de préstamos y encaje DORA; Cuestionario de proveedor TIC de «Entidad de Pago Ejemplo»: borrador de respuestas; Claves del sector: Gestora Ejemplo, SGIIC (inventada). Revisión documental de altas de partícipes; Fintech Ejemplo: paso de decisión de préstamos y encaje DORA; Policlínica Tresolmos: devoluciones de la aseguradora (y 3 más)

### 20 · processes/examenes-puestos · Calidad y riesgo y Diagnóstico de Correduría Ejemplo (inventada): no doy el visto bueno ni lo envío

Cohesión 0.44 · 10 nodos: Calidad y riesgo; Diagnóstico de Correduría Ejemplo (inventada): no doy el visto bueno ni lo envío; Veredicto de Calidad · Resumen AS-IS, Correduría Ejemplo Sur (caso inventado); C1-A; Revisión de un entregable; Veredicto de revisión: resumen del informe AS-IS de Correduría Ejemplo Sur (inventada); Veredicto de Calidad: diagnóstico para Correduría Ejemplo (inventada), ronda 3 de 4; Diagnóstico de Correduría Ejemplo (inventada): respuesta de Calidad a Álvaro (y 2 más)

## Huecos

- **Documentos sin ninguna relación** (5): `precedents/projects/2026-11-oficina-de-agentes.md`; `precedents/solutions/busqueda-texto-cerebro.md`; `processes/examenes-puestos/admj/salidas-nuevos/c3.md`; `processes/examenes-puestos/ind/salidas-nuevos/c1.md`; `processes/examenes-puestos/ind/salidas-nuevos/c2.md`
- **Decisiones que no cita ninguna sección** (2): D-008, D-060
- **Procesos sin especialista responsable** (0): ninguno
- **Fuentes registradas que nadie cita** (0): ninguna
- **Referencias rotas** (se citan pero no existen): D-044 ×32, P83 ×2, P84 ×2, P41 ×1, P42 ×1, P43 ×1, P50 ×1, P87 ×1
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
  _Intermediación alta (0.069): es un puente entre temas._
- **¿Por qué «Trabajo nocturno de Claude» conecta la comunidad 0 con las comunidades 1, 2, 3, 5?**
  _Intermediación alta (0.053): es un puente entre temas._
- **¿Por qué «L2 (puerta técnica)» conecta la comunidad 11 con las comunidades 0, 1, 2, 3?**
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
- **¿Siguen vigentes D-008, D-060? Ningún documento las cita.**
  _Decisiones que nadie menciona._
- **¿Qué es D-044? Se menciona 32 veces pero no existe en el registro.**
  _Referencia rota._
- **¿Qué es P83? Se menciona 2 veces pero no existe en el registro.**
  _Referencia rota._

## Cómo usarlo

- En la oficina, cada agente recibe las secciones que encajan con su encargo **y lo conectado a ellas** (decisiones, procesos, fuentes y secciones relacionadas), con la etiqueta de confianza de cada relación.
- En local: `python3 tools/grafo.py consulta "pregunta"`, `camino "A" "B"` y `explica "X"`.
- Las relaciones INFERIDAS son pistas, no hechos: si una es buena, conviértela en un enlace en el documento y pasará a EXTRACTADA.
