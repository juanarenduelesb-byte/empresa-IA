<!-- Generado por tools/brain_build.py (tools/grafo.py). No editar a mano. -->
# Informe del grafo de conocimiento

Cómo está conectado el cerebro de Esclusa: qué sostiene todo, qué temas forman grupos, qué conecta temas distintos, qué falta y qué preguntas conviene hacerse. Se regenera con el cerebro (D-018); no forma parte del grafo.

## Resumen

- 10478 nodos: seccion 9289, documento 772, fuente 163, habilidad 65, decision 64, proceso 38, especialista 34, agente 34, puerta 12, departamento 7.
- 15803 relaciones: 48 % EXTRACTADAS (escritas en la fuente), 49 % INFERIDAS (temas compartidos, con puntuación) y 432 AMBIGUAS (para revisar).
- 31 comunidades de temas.

## Nodos centrales

Lo que más cosas conecta. Si cambia, cambia mucho.

1. **Registro de fuentes** (`knowledge/fuentes/registro.md`) · 304 conexiones
2. **Trabajo nocturno de Claude** (`docs/21-trabajo-nocturno.md`) · 284 conexiones
3. **Registro de decisiones** (`DECISIONS.md`) · 228 conexiones
4. **L2 (puerta técnica)** · 179 conexiones
5. **D-011 · Construir primero, clientes desde el 15/02/2027** · 137 conexiones
6. **Índice del conocimiento de Esclusa** (`knowledge/INDEX.md`) · 127 conexiones
7. **Fase 1 del mandato de agentes · Informe de cierre** (`docs/34-fase1-informe.md`) · 104 conexiones
8. **Esclusa · empresa-IA** (`CLAUDE.md`) · 90 conexiones
9. **Estudios** (`knowledge/estudios/README.md`) · 89 conexiones
10. **Catálogo de procesos P01–P38** (`processes/catalog/README.md`) · 85 conexiones
11. **Guia de Arranque Proyecto v1.4 Diseno Cerrado** (`docs/fuentes/Guia_de_Arranque_Proyecto_v1.4_Diseno_Cerrado.md`) · 84 conexiones
12. **P22 · Gestión de errores y reintentos** · 77 conexiones

## Puentes entre temas

Nodos por los que pasa el camino entre comunidades distintas (intermediación).

- **Registro de fuentes** · intermediación 0.07 · une la comunidad 4 con 0, 1, 2, 3, 6, 7
- **Trabajo nocturno de Claude** · intermediación 0.051 · une la comunidad 2 con 0, 1, 3, 4, 6, 7
- **L2 (puerta técnica)** · intermediación 0.041 · une la comunidad 12 con 0, 1, 2, 3, 4, 6
- **Registro de decisiones** · intermediación 0.034 · une la comunidad 3 con 0, 1, 2, 4, 6, 7
- **D-011 · Construir primero, clientes desde el 15/02/2027** · intermediación 0.02 · une la comunidad 11 con 0, 1, 2, 3, 4, 6
- **Habilidades de los agentes** · intermediación 0.016 · une la comunidad 1 con 0, 2, 5, 6, 7, 8
- **Contabilidad y facturación** · intermediación 0.007 · une la comunidad 6 con 0, 1, 2, 3, 4, 5
- **Índice del conocimiento de Esclusa** · intermediación 0.006 · une la comunidad 0 con 1, 2, 3, 4, 6, 7
- **Legal y privacidad** · intermediación 0.006 · une la comunidad 16 con 0, 1, 3, 4, 5, 6
- **Guia de Arranque Proyecto v1.4 Diseno Cerrado** · intermediación 0.006 · une la comunidad 9 con 0, 1, 2, 3, 6, 10

## Conexiones sorprendentes

Secciones de carpetas y comunidades distintas que tratan lo mismo y no se enlazan. Relación INFERIDA: compruébala.

- `DECISIONS.md` › D-005 — Aislamiento multi-cliente  ↔  `docs/06-seguridad-y-gobierno.md` › Multi-tenancy  [INFERIDA 0.85]
- `docs/39-proceso-referencia.md` › Q6 · Los 20 casos de punta a punta (punto 9)  ↔  `processes/referencia-seguros-apertura-siniestros/casos/README.md` › Cobertura  [INFERIDA 0.85]
- `docs/40-esclusa-y-empresa-ia.md` › Diseño  ↔  `servicios/clinicas-y-centros/ESTILO.md` › Identidad  [INFERIDA 0.85]
- `docs/fuentes/Guia_de_Arranque_Proyecto_v1.4_Diseno_Cerrado.md` › 4.1 Reintentos y operaciones duplicadas  ↔  `processes/catalog/P22-gestion-de-errores-y-reintentos.md` › 9. Entradas y salidas de cada tarea  [INFERIDA 0.85]
- `knowledge/agentes/seg.md` › Catálogo de excepciones · ejemplo con datos inventados  ↔  `processes/examenes-puestos/seg/salidas/c2-A.md` › Caso 3 · Choque de dos coches con solo daños materiales: listo con cambios  [INFERIDA 0.85]
- `knowledge/estudios/2026-11-26-prospectos-pymes-alvaro/README.md` › Lista completa  ↔  `negocio/_texto/negocio/finanzas/modelos/2026-12-06-seleccion-mercado-y-plan.xlsx.md` › Hoja «Clientes»  [INFERIDA 0.85]
- `knowledge/plantillas/entregables/02-informe-diagnostico.md` › 3.5 Riesgo  ↔  `processes/templates/proceso-cliente.md` › 4. Riesgo  [INFERIDA 0.85]
- `knowledge/plantillas/entregables/03-diseno-to-be.md` › 3.5 Métrica de éxito  ↔  `processes/examenes-puestos/exito/salidas/c1-B.md` › Plan de éxito · Correduría Ejemplo (inventada) · piloto de 6 semanas  [INFERIDA 0.85]
- `docs/21-trabajo-nocturno.md` › Registro  ↔  `web/varios/README.md` › Repaso de la última tanda web (10/12, 04:20)  [INFERIDA 0.85]
- `docs/27-finanzas.md` › 4. Modelo de precio y previsión de caja  ↔  `negocio/_texto/knowledge/administracion-finanzas/hojas/precio-y-caja.xlsx.md` › Hoja «Léeme»  [INFERIDA 0.85]

## Comunidades

### 0 · processes/catalog · Auditoría de agentes y habilidades frente a los procesos (M-040) y 2026-12-06-seleccion-mercado-y-plan.xlsx

Cohesión 0.13 · 135 nodos: Auditoría de agentes y habilidades frente a los procesos (M-040); 2026-12-06-seleccion-mercado-y-plan.xlsx; P22 · Gestión de errores y reintentos; Índice del conocimiento de Esclusa; Catálogo de procesos P01–P38; Dependencias entre procesos; Mapa de autonomía por proceso, A0–A4 (M-045); P28 · Gestión de incidentes (y 127 más)

### 1 · processes/examenes-puestos · Jefe comercial y Éxito de cliente

Cohesión 0.05 · 114 nodos: Jefe comercial; Éxito de cliente; Habilidades de los agentes; P31 · Calificación de oportunidad; Plan y seguimiento; CEO digital; Propuestas; Bibliotecario (y 106 más)

### 2 · servicios/clinicas-y-centros · Trabajo nocturno de Claude y Programa de Clínicas y centros

Cohesión 0.14 · 109 nodos: Trabajo nocturno de Claude; Programa de Clínicas y centros; Lista de terminado: Oficios; Plan de noches: los 17 programas del catálogo, familia a familia; Catálogo de herramientas de Esclusa; Lista de terminado: Clínicas y centros; Informe de la mañana · 05/12/2026; Informe de la mañana · 07/12/2026 (y 101 más)

### 3 · docs · Registro de decisiones y Esclusa · empresa-IA

Cohesión 0.05 · 106 nodos: Registro de decisiones; Esclusa · empresa-IA; Base de datos (D-023, propuesta); Informe de la mañana · 27/11/2026; Informe de la mañana · 29/11/2026; Plan maestro: la empresa completa, sin que se escape nada; Informe de la mañana · 28/11/2026; Identidad y roles: opciones para los socios y, más adelante, los clientes (S3a) (y 98 más)

### 4 · governance/legal · Registro de fuentes y Coordinación sectorial y seguros

Cohesión 0.07 · 92 nodos: Registro de fuentes; Coordinación sectorial y seguros; Experto en asesorías, gestorías y despachos; Catálogo de excepciones al abrir un siniestro; 17 · Cerebro, conocimiento y procesos: auditoría e informe; Política de uso de inteligencia artificial de Varios · BORRADOR PARA ABOGADO; Normas para abrir un siniestro en una correduría; Especialista administrativo (y 84 más)

### 5 · claude/habilidades · Legal y privacidad y Arquitecto de procesos

Cohesión 0.12 · 72 nodos: Legal y privacidad; Arquitecto de procesos; Jefe comercial; Seguridad; Director financiero; Separar hecho, hipótesis y propuesta; Coordinación sectorial · Seguros; IA y evaluación (y 64 más)

### 6 · processes/examenes-puestos · Administración y Director financiero

Cohesión 0.07 · 64 nodos: Administración; Director financiero; Contabilidad y facturación; P29 · Gestión de costes y capacidad; D-047 · Umbrales iniciales para todas las métricas de los puestos; Especialista en contabilidad y facturación; Director financiero (CFO); D-046 · El Director financiero es el jefe de Administración (y 56 más)

### 7 · processes/examenes-puestos · Experto en asesorías y despachos y Experto en industria

Cohesión 0.12 · 62 nodos: Experto en asesorías y despachos; Experto en industria; Experto en sanidad privada; Experto en logística; P32 · Descubrimiento de procesos; Coordinación sectorial · Seguros; P33 · Diseño y validación TO-BE; Experto en sanidad privada (y 54 más)

### 8 · precedents/oficina · Propuesta de proceso de referencia: siniestros en corredurías y Conversaciones con Coordinación sectorial · Seguros

Cohesión 0.16 · 57 nodos: Propuesta de proceso de referencia: siniestros en corredurías; Conversaciones con Coordinación sectorial · Seguros; Guion de validación semanal: apertura de siniestros; Conversaciones con Arquitecto de procesos; Memoria de la oficina; Línea base y fichas de métricas · Atalaya; CCS · Consorcio de Compensación de Seguros: riesgos extraordinarios; AS-IS de apertura de siniestros · Atalaya (y 49 más)

### 9 · docs/atlas · Guia de Arranque Proyecto v1.4 Diseno Cerrado y Inventario documental

Cohesión 0.19 · 52 nodos: Guia de Arranque Proyecto v1.4 Diseno Cerrado; Inventario documental; Esclusa · empresa-IA, repositorio maestro; Atlas Evolucion v1.1 Modelo Operativo Procesos y Despliegue; Ejecucion agentes; Flujo ceo; Marco Integral Legal Ciberseguridad IA Espana UE 2026-11-16; Motor conocimiento obsidian (y 44 más)

### 10 · processes/examenes-puestos · Backend y Plataforma y operaciones

Cohesión 0.09 · 45 nodos: Backend; Plataforma y operaciones; Arquitecto técnico; Seguridad; Ingeniero de plataforma y operaciones (DevOps/SRE); Expedientes de siniestro abiertos: tabla, migración, endpoint y pruebas; Expedientes de siniestro abiertos: tabla, migración, endpoint y pruebas; Plan de copias y restauración · base de datos del piloto (y 37 más)

### 11 · knowledge/comercial · D-011 · Construir primero, clientes desde el 15/02/2027 y Fase 1 · Mejoras y examen a ciegas de los puestos

Cohesión 0.15 · 40 nodos: D-011 · Construir primero, clientes desde el 15/02/2027; Fase 1 · Mejoras y examen a ciegas de los puestos; D-026 · Cada agente sirve a un proceso medido: de 34 se quedan 22; Fase 1 del mandato de agentes · Informe de cierre; Examen a ciegas de los 22 puestos (X7); Objeciones: qué hay detrás y cómo responder sin presionar; D-006 · Primer proceso piloto; D-055 · Los siete puestos en reserva se completan y se activan (y 32 más)

### 12 · processes/examenes-puestos · Acta de protección de la IA y examen de 50 casos y Conversaciones con IA y evaluación

Cohesión 0.14 · 39 nodos: L2 (puerta técnica); Acta de protección de la IA y examen de 50 casos; Conversaciones con IA y evaluación; Proveedores; Reunión: IA y evaluación y Seguridad; Conversaciones con CEO digital; Plan de construcción · 18/11/2026 → 12/02/2027; Conversaciones con Registro de decisiones (y 31 más)

### 13 · processes/catalog · Arquitecto de procesos y Arquitecto de procesos

Cohesión 0.19 · 29 nodos: Arquitecto de procesos; Arquitecto de procesos; P33 · Diseño y validación TO-BE; G1 (puerta de cliente); INT-ATLAS · Atlas Evolución v1.1 · modelo operativo, procesos y despliegue; P32 · Descubrimiento de procesos; D-027 · Cada proceso tiene un nivel de autonomía A0–A4 con techo y criterio; P34 · Gestión de definiciones de proceso (y 21 más)

### 14 · processes/examenes-puestos · Experto en servicios financieros y Cuestionario de proveedor TIC de «Entidad de Pago Ejemplo»: borrador de respuestas

Cohesión 0.18 · 26 nodos: Experto en servicios financieros; Cuestionario de proveedor TIC de «Entidad de Pago Ejemplo»: borrador de respuestas; Cuestionario de proveedor TIC de «Entidad de Pago Ejemplo»: borrador de respuestas; Claves del sector y encaje DORA: Gestora Ejemplo, SGIIC (datos inventados); Fintech Ejemplo: paso de decisión de préstamos y encaje DORA; Claves del sector: Gestora Ejemplo, SGIIC (inventada). Revisión documental de altas de partícipes; Propuesta para Distribuciones Almofre: borrador para Juan; Fintech Ejemplo: paso de decisión de préstamos y encaje DORA (y 18 más)

### 15 · knowledge/plantillas · Calidad y riesgo y Plantillas de entregables al cliente (E1)

Cohesión 0.25 · 24 nodos: Calidad y riesgo; L0 (puerta técnica); Plantillas de entregables al cliente (E1); Rúbrica de calidad de entregables y listas de comprobación (C3); Propuesta de diagnóstico · [Cliente]; Informe de diagnóstico · [Cliente] · [Proceso]; Propuesta de diagnóstico · Atalaya Correduría de Seguros (FICTICIA); Diagnóstico de Correduría Ejemplo (inventada): no doy el visto bueno ni lo envío (y 16 más)

### 16 · processes/examenes-puestos · Legal y privacidad y Responsable de cumplimiento normativo

Cohesión 0.22 · 20 nodos: Legal y privacidad; Responsable de cumplimiento normativo; ¿Es de alto riesgo el sistema de apertura de siniestros? · Correduría Ejemplo, S.L.; Cumplimiento normativo; ¿Es de alto riesgo el sistema de apertura de siniestros? Respuesta razonada para revisar con el abogado; Borrador de entrada del registro de tratamientos: piloto de apertura de siniestros con Correduría Ejemplo; Registro de actividades de tratamiento · Apertura de siniestros con Correduría Ejemplo, S.L. (inventada); ¿Es de «alto riesgo» el sistema de apertura de siniestros? Respuesta para revisar con el abogado (y 12 más)

### 17 · processes/examenes-puestos · IA y evaluación y Datos de prueba

Cohesión 0.15 · 19 nodos: IA y evaluación; Datos de prueba; D-036 · Las versiones de las instrucciones de cada agente se guardan en un historial de solo añadir en el repositorio; Datos de prueba (dat) · Respuesta al encargo sobre los 5 casos de reserva fallados; Casos inventados · Riesgo extraordinario (posible vía Consorcio); Clasificación de mensajes de siniestros: ¿cambiamos al modelo barato?; Respuesta al encargo: demasiados casos «a persona» en la demo; Resultados del examen de extracción: por qué no suma (y 11 más)

### 18 · processes/examenes-puestos · Integraciones y Integraciones (int) · Respuesta al encargo: credencial del portal y envío directo de partes

Cohesión 0.38 · 18 nodos: Integraciones; L3 (puerta técnica); Integraciones (int) · Respuesta al encargo: credencial del portal y envío directo de partes; Conector del portal de la aseguradora: respuesta al encargo; Ficha de integración · Buzón de siniestros (Microsoft 365) · borrador; Propuesta · Parte en el portal de una aseguradora sin API; Ficha de integración: buzón de siniestros (Microsoft 365), solo lectura; Suministros Valdecorza: plan para conectar el lector de pedidos con su ERP (y 10 más)

### 19 · processes/examenes-puestos · Diseño y experiencia y Diseñador de producto y experiencia (UX)

Cohesión 0.23 · 18 nodos: Diseño y experiencia; Diseñador de producto y experiencia (UX); Flujo y pantallas: revisar el parte prellenado y decidir si se envía a la aseguradora; Revisión y envío del parte prellenado: flujo y pantallas (borrador para la demo); Panel de aprobación · respuesta al encargo de envío automático y aviso de excepciones; Panel de aprobación de partes: propuesta para aprobar más rápido sin que se envíe nada solo; LEY-ACCESIBILIDAD-11-2023 · Ley 11/2023 (accesibilidad de productos y servicios, transpone la Directiva (UE) 2019/882); Diseñador de producto y experiencia (UX) (y 10 más)

### 20 · processes/examenes-puestos · Clínicas Tresolmos: propuesta en una página (borrador) y Propuesta a Clínicas Tresolmos en una página

Cohesión 0.2 · 11 nodos: Clínicas Tresolmos: propuesta en una página (borrador); Propuesta a Clínicas Tresolmos en una página; Pagos Tresolmos: IA para alertas de blanqueo; Ficha de preparación · Aseguradora Brisalta (seguros de accidentes); Copia de la historia clínica: circuito y acuse de recibo; Ficha: Aseguradora Brisalta (seguros de accidentes); Clínica Valdemora: circuito de copias de historia clínica y acuse de recibo; Pagos Tresolmos: IA para cerrar alertas de blanqueo (y 3 más)

### 21 · negocio/comercial · Estudios y Estudio de prospectos: automatización para pymes (Álvaro, noviembre de 2026)

Cohesión 0.4 · 10 nodos: Estudios; Estudio de prospectos: automatización para pymes (Álvaro, noviembre de 2026); Integraciones; Mercado; Comercial; Contratos de datos; Conocimiento; Pruebas de integración (y 2 más)

### 22 · processes/examenes-puestos · Foro Carga Norte: demo, anuncio y previsión y Foro Carga Norte: demo, anuncio y números

Cohesión 0.47 · 6 nodos: Foro Carga Norte: demo, anuncio y previsión; Foro Carga Norte: demo, anuncio y números; Foro Carga Norte: demo, anuncio y números; Revisión trimestral de Transportes Ledesma; Revisión trimestral de Transportes Ledesma: borrador para Juan; Revisión trimestral de Transportes Ledesma

### 23 · processes/examenes-puestos · Gestoría Cantil: control de notificaciones electrónicas y Gestoría Cantil: control de notificaciones electrónicas

Cohesión 0.33 · 4 nodos: Gestoría Cantil: control de notificaciones electrónicas; Gestoría Cantil: control de notificaciones electrónicas; Tresvalles: extras sin cobrar en marzo y cómo detectarlos; Tresvalles: extras sin cobrar en marzo de 2027 y cómo detectarlos

### 24 · processes/examenes-puestos · Academias Brañal: correo a Nuria y guion de la sesión del 14 y Academias Brañal: correo a Nuria y guion del 14 de octubre

Cohesión 1.0 · 3 nodos: Academias Brañal: correo a Nuria y guion de la sesión del 14; Academias Brañal: correo a Nuria y guion del 14 de octubre; Academias Brañal: correo a Nuria y guion de la sesión del 14

### 25 · processes/examenes-puestos · Liquidación de la gestoría por los gastos de constitución y Liquidación de la gestoría: revisión y respuesta

Cohesión 1.0 · 2 nodos: Liquidación de la gestoría por los gastos de constitución; Liquidación de la gestoría: revisión y respuesta

### 26 · processes/examenes-puestos · Revisión de conflictos de interés: Despacho Almenara y Revisión de conflictos de interés antes de aceptar un asunto

Cohesión 1.0 · 2 nodos: Revisión de conflictos de interés: Despacho Almenara; Revisión de conflictos de interés antes de aceptar un asunto

### 27 · processes/examenes-puestos · Piloto de IA en partes de daños de agua y Piloto de IA en partes de daños por agua

Cohesión 1.0 · 2 nodos: Piloto de IA en partes de daños de agua; Piloto de IA en partes de daños por agua

### 28 · processes/examenes-puestos · Conservas Valdearce: cámara para detectar tarros mal cerrados y Nota sobre la cámara de tarros · Conservas Valdearce

Cohesión 1.0 · 2 nodos: Conservas Valdearce: cámara para detectar tarros mal cerrados; Nota sobre la cámara de tarros · Conservas Valdearce

### 29 · processes/examenes-puestos · Taquillas Verdolaz: no le propongamos la IA de soldadura y Taquillas Verdolaz: ¿IA para soldadura?

Cohesión 1.0 · 2 nodos: Taquillas Verdolaz: no le propongamos la IA de soldadura; Taquillas Verdolaz: ¿IA para soldadura?

### 30 · processes/examenes-puestos · Embalajes Cuadrelo: paradas del paletizador y Embalajes Cuadrelo: prueba con cámara en el paletizador

Cohesión 1.0 · 2 nodos: Embalajes Cuadrelo: paradas del paletizador; Embalajes Cuadrelo: prueba con cámara en el paletizador

## Huecos

- **Documentos sin ninguna relación** (2): `precedents/projects/2026-11-oficina-de-agentes.md`; `precedents/solutions/busqueda-texto-cerebro.md`
- **Decisiones que no cita ninguna sección** (4): D-008, D-060, D-064, D-065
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

- **¿Por qué «Registro de fuentes» conecta la comunidad 4 con las comunidades 0, 1, 2, 3?**
  _Intermediación alta (0.07): es un puente entre temas._
- **¿Por qué «Trabajo nocturno de Claude» conecta la comunidad 2 con las comunidades 0, 1, 3, 4?**
  _Intermediación alta (0.051): es un puente entre temas._
- **¿Por qué «L2 (puerta técnica)» conecta la comunidad 12 con las comunidades 0, 1, 2, 3?**
  _Intermediación alta (0.041): es un puente entre temas._
- **¿Se aprueba D-027 · Cada proceso tiene un nivel de autonomía A0–A4 con techo y criterio? Sigue en propuesta y la citan 38 secciones.**
  _Una decisión en propuesta que ya sostiene mucho contenido._
- **¿Se aprueba D-019 · Calidad exigente, todo pasa por un socio y cada rechazo se rehace aprendiendo? Sigue en propuesta y la citan 27 secciones.**
  _Una decisión en propuesta que ya sostiene mucho contenido._
- **¿Se aprueba D-033 · Identidad: Keycloak autoalojado para el piloto; los roles siguen en la base de Varios? Sigue en propuesta y la citan 27 secciones.**
  _Una decisión en propuesta que ya sostiene mucho contenido._
- **¿Deberían enlazarse «DECISIONS.md» y «docs/06-seguridad-y-gobierno.md»?**
  _Tratan lo mismo (relación INFERIDA 0.85) pero no se citan._
- **¿Deberían enlazarse «docs/39-proceso-referencia.md» y «processes/referencia-seguros-apertura-siniestros/casos/README.md»?**
  _Tratan lo mismo (relación INFERIDA 0.85) pero no se citan._
- **¿Siguen vigentes D-008, D-060, D-064, D-065? Ningún documento las cita.**
  _Decisiones que nadie menciona._
- **¿Qué es D-044? Se menciona 32 veces pero no existe en el registro.**
  _Referencia rota._
- **¿Qué es P83? Se menciona 2 veces pero no existe en el registro.**
  _Referencia rota._

## Cómo usarlo

- En la oficina, cada agente recibe las secciones que encajan con su encargo **y lo conectado a ellas** (decisiones, procesos, fuentes y secciones relacionadas), con la etiqueta de confianza de cada relación.
- En local: `python3 tools/grafo.py consulta "pregunta"`, `camino "A" "B"` y `explica "X"`.
- Las relaciones INFERIDAS son pistas, no hechos: si una es buena, conviértela en un enlace en el documento y pasará a EXTRACTADA.
