<!-- Generado por tools/brain_build.py (tools/grafo.py). No editar a mano. -->
# Informe del grafo de conocimiento

Cómo está conectado el cerebro de Esclusa: qué sostiene todo, qué temas forman grupos, qué conecta temas distintos, qué falta y qué preguntas conviene hacerse. Se regenera con el cerebro (D-018); no forma parte del grafo.

## Resumen

- 11099 nodos: seccion 9853, documento 826, fuente 163, decision 67, habilidad 65, proceso 38, especialista 34, agente 34, puerta 12, departamento 7.
- 16716 relaciones: 46 % EXTRACTADAS (escritas en la fuente), 51 % INFERIDAS (temas compartidos, con puntuación) y 447 AMBIGUAS (para revisar).
- 33 comunidades de temas.

## Nodos centrales

Lo que más cosas conecta. Si cambia, cambia mucho.

1. **Registro de fuentes** (`knowledge/fuentes/registro.md`) · 303 conexiones
2. **Trabajo nocturno de Claude** (`docs/21-trabajo-nocturno.md`) · 299 conexiones
3. **Registro de decisiones** (`DECISIONS.md`) · 244 conexiones
4. **L2 (puerta técnica)** · 201 conexiones
5. **D-011 · Construir primero, clientes desde el 15/02/2027** · 137 conexiones
6. **Índice del conocimiento de Esclusa** (`knowledge/INDEX.md`) · 127 conexiones
7. **Fase 1 del mandato de agentes · Informe de cierre** (`docs/34-fase1-informe.md`) · 106 conexiones
8. **Estudios** (`knowledge/estudios/README.md`) · 91 conexiones
9. **Esclusa · empresa-IA** (`CLAUDE.md`) · 89 conexiones
10. **Catálogo de procesos P01–P38** (`processes/catalog/README.md`) · 85 conexiones
11. **Guia de Arranque Proyecto v1.4 Diseno Cerrado** (`docs/fuentes/Guia_de_Arranque_Proyecto_v1.4_Diseno_Cerrado.md`) · 83 conexiones
12. **P22 · Gestión de errores y reintentos** · 77 conexiones

## Puentes entre temas

Nodos por los que pasa el camino entre comunidades distintas (intermediación).

- **Registro de fuentes** · intermediación 0.048 · une la comunidad 4 con 0, 1, 2, 3, 6, 7
- **Trabajo nocturno de Claude** · intermediación 0.04 · une la comunidad 1 con 0, 2, 3, 4, 6, 7
- **L2 (puerta técnica)** · intermediación 0.037 · une la comunidad 12 con 0, 1, 2, 3, 4, 6
- **Registro de decisiones** · intermediación 0.028 · une la comunidad 3 con 0, 1, 2, 4, 6, 7
- **Habilidades de los agentes** · intermediación 0.013 · une la comunidad 2 con 0, 1, 3, 5, 6, 7
- **D-011 · Construir primero, clientes desde el 15/02/2027** · intermediación 0.013 · une la comunidad 7 con 0, 1, 2, 3, 4, 6
- **Legal y privacidad** · intermediación 0.005 · une la comunidad 15 con 0, 2, 3, 4, 5, 6
- **Índice del conocimiento de Esclusa** · intermediación 0.004 · une la comunidad 0 con 1, 2, 3, 4, 6, 7
- **Contabilidad y facturación** · intermediación 0.004 · une la comunidad 6 con 0, 1, 2, 3, 4, 5
- **Fase 1 del mandato de agentes · Informe de cierre** · intermediación 0.004 · une la comunidad 9 con 0, 1, 2, 3, 4, 6

## Conexiones sorprendentes

Secciones de carpetas y comunidades distintas que tratan lo mismo y no se enlazan. Relación INFERIDA: compruébala.

- `DECISIONS.md` › D-005 — Aislamiento multi-cliente  ↔  `docs/06-seguridad-y-gobierno.md` › Multi-tenancy  [INFERIDA 0.85]
- `docs/40-esclusa-y-empresa-ia.md` › Diseño  ↔  `servicios/clinicas-y-centros/ESTILO.md` › Identidad  [INFERIDA 0.85]
- `docs/fuentes/Guia_de_Arranque_Proyecto_v1.4_Diseno_Cerrado.md` › 4.1 Reintentos y operaciones duplicadas  ↔  `processes/catalog/P22-gestion-de-errores-y-reintentos.md` › 9. Entradas y salidas de cada tarea  [INFERIDA 0.85]
- `governance/legal/borradores/05-matriz-aprobaciones.md` › 4. Reglas de la aprobación  ↔  `knowledge/fuentes/registro.md` › ZAPIER-HITL  [INFERIDA 0.85]
- `knowledge/agentes/seg.md` › Catálogo de excepciones · ejemplo con datos inventados  ↔  `processes/examenes-puestos/seg/salidas/c2-A.md` › Caso 3 · Choque de dos coches con solo daños materiales: listo con cambios  [INFERIDA 0.85]
- `knowledge/estudios/2026-11-26-prospectos-pymes-alvaro/README.md` › Lista completa  ↔  `negocio/_texto/negocio/finanzas/modelos/2026-12-06-seleccion-mercado-y-plan.xlsx.md` › Hoja «Clientes»  [INFERIDA 0.85]
- `knowledge/plantillas/entregables/02-informe-diagnostico.md` › 3.5 Riesgo  ↔  `processes/templates/proceso-cliente.md` › 4. Riesgo  [INFERIDA 0.85]
- `knowledge/plantillas/entregables/03-diseno-to-be.md` › 3.5 Métrica de éxito  ↔  `processes/examenes-puestos/exito/salidas/c1-B.md` › Plan de éxito · Correduría Ejemplo (inventada) · piloto de 6 semanas  [INFERIDA 0.85]
- `DECISIONS.md` › D-056 — El proceso de referencia corre sobre la base de datos con una sola fuente de reglas  ↔  `docs/39-proceso-referencia.md` › P4 · Aprobación que pausa y reanuda, y parada (S6b)  [INFERIDA 0.85]
- `docs/27-finanzas.md` › 4. Modelo de precio y previsión de caja  ↔  `negocio/_texto/knowledge/administracion-finanzas/hojas/precio-y-caja.xlsx.md` › Hoja «Léeme»  [INFERIDA 0.85]

## Comunidades

### 0 · processes/catalog · Auditoría de agentes y habilidades frente a los procesos (M-040) y 2026-12-06-seleccion-mercado-y-plan.xlsx

Cohesión 0.12 · 142 nodos: Auditoría de agentes y habilidades frente a los procesos (M-040); 2026-12-06-seleccion-mercado-y-plan.xlsx; P22 · Gestión de errores y reintentos; Índice del conocimiento de Esclusa; Catálogo de procesos P01–P38; Mapa de autonomía por proceso, A0–A4 (M-045); Dependencias entre procesos; P28 · Gestión de incidentes (y 134 más)

### 1 · servicios/clinicas-y-centros · Trabajo nocturno de Claude y Programa de Clínicas y centros

Cohesión 0.11 · 130 nodos: Trabajo nocturno de Claude; Programa de Clínicas y centros; Lista de terminado: Oficios; Plan de noches: los 17 programas del catálogo, familia a familia; Catálogo de herramientas de Esclusa; Lista de terminado: Clínicas y centros; Informe de la mañana · 05/12/2026; Informe de la mañana · 07/12/2026 (y 122 más)

### 2 · processes/examenes-puestos · Jefe comercial y Éxito de cliente

Cohesión 0.05 · 115 nodos: Jefe comercial; Éxito de cliente; Habilidades de los agentes; P31 · Calificación de oportunidad; Plan y seguimiento; CEO digital; Propuestas; Bibliotecario (y 107 más)

### 3 · docs · Registro de decisiones y Esclusa · empresa-IA

Cohesión 0.05 · 111 nodos: Registro de decisiones; Esclusa · empresa-IA; Base de datos (D-023, propuesta); Informe de la mañana · 29/11/2026; Informe de la mañana · 27/11/2026; Plan maestro: la empresa completa, sin que se escape nada; Informe de la mañana · 28/11/2026; Identidad y roles: opciones para los socios y, más adelante, los clientes (S3a) (y 103 más)

### 4 · knowledge/sectores · Registro de fuentes y Coordinación sectorial y seguros

Cohesión 0.07 · 89 nodos: Registro de fuentes; Coordinación sectorial y seguros; Experto en asesorías, gestorías y despachos; Catálogo de excepciones al abrir un siniestro; 17 · Cerebro, conocimiento y procesos: auditoría e informe; Política de uso de inteligencia artificial de Varios · BORRADOR PARA ABOGADO; Normas para abrir un siniestro en una correduría; Priorización de sectores (y 81 más)

### 5 · claude/habilidades · Legal y privacidad y Arquitecto de procesos

Cohesión 0.11 · 75 nodos: Legal y privacidad; Arquitecto de procesos; Jefe comercial; Seguridad; Director financiero; Separar hecho, hipótesis y propuesta; Coordinación sectorial · Seguros; IA y evaluación (y 67 más)

### 6 · processes/examenes-puestos · Administración y Director financiero

Cohesión 0.08 · 62 nodos: Administración; Director financiero; Contabilidad y facturación; P29 · Gestión de costes y capacidad; Especialista en contabilidad y facturación; Forma jurídica: trámites, orden, responsables y preguntas al gestor; D-046 · El Director financiero es el jefe de Administración; Director financiero (CFO) (y 54 más)

### 7 · precedents/oficina · D-011 · Construir primero, clientes desde el 15/02/2027 y Propuesta de proceso de referencia: siniestros en corredurías

Cohesión 0.17 · 56 nodos: D-011 · Construir primero, clientes desde el 15/02/2027; Propuesta de proceso de referencia: siniestros en corredurías; Conversaciones con Coordinación sectorial · Seguros; Conversaciones con Arquitecto de procesos; Guion de validación semanal: apertura de siniestros; Memoria de la oficina; Línea base y fichas de métricas · Atalaya; CCS · Consorcio de Compensación de Seguros: riesgos extraordinarios (y 48 más)

### 8 · processes/examenes-puestos · Experto en asesorías y despachos y Experto en industria

Cohesión 0.12 · 55 nodos: Experto en asesorías y despachos; Experto en industria; Experto en sanidad privada; Experto en logística; Coordinación sectorial · Seguros; Experto en sanidad privada; Experto en servicios financieros no bancarios; Experto en industria manufacturera (y 47 más)

### 9 · processes/examenes-puestos · Fase 1 · Mejoras y examen a ciegas de los puestos y D-026 · Cada agente sirve a un proceso medido: de 34 se quedan 22

Cohesión 0.09 · 54 nodos: Fase 1 · Mejoras y examen a ciegas de los puestos; D-026 · Cada agente sirve a un proceso medido: de 34 se quedan 22; Fase 1 del mandato de agentes · Informe de cierre; Examen a ciegas de los 22 puestos (X7); IA y evaluación; D-047 · Umbrales iniciales para todas las métricas de los puestos; Datos de prueba; Objeciones: qué hay detrás y cómo responder sin presionar (y 46 más)

### 10 · docs/atlas · Guia de Arranque Proyecto v1.4 Diseno Cerrado y Inventario documental

Cohesión 0.23 · 46 nodos: Guia de Arranque Proyecto v1.4 Diseno Cerrado; Inventario documental; Esclusa · empresa-IA, repositorio maestro; Atlas Evolucion v1.1 Modelo Operativo Procesos y Despliegue; Ejecucion agentes; Flujo ceo; Marco Integral Legal Ciberseguridad IA Espana UE 2026-11-16; Motor conocimiento obsidian (y 38 más)

### 11 · processes/examenes-puestos · Backend y Plataforma y operaciones

Cohesión 0.09 · 46 nodos: Backend; Plataforma y operaciones; Arquitecto técnico; Seguridad; Ingeniero de plataforma y operaciones (DevOps/SRE); Expedientes de siniestro abiertos: tabla, migración, endpoint y pruebas; Expedientes de siniestro abiertos: tabla, migración, endpoint y pruebas; Plan de copias y restauración · base de datos del piloto (y 38 más)

### 12 · processes/examenes-puestos · Acta de protección de la IA y examen de 50 casos y Conversaciones con IA y evaluación

Cohesión 0.13 · 41 nodos: L2 (puerta técnica); Acta de protección de la IA y examen de 50 casos; Conversaciones con IA y evaluación; Proveedores; Reunión: IA y evaluación y Seguridad; Conversaciones con CEO digital; Plan de construcción · 18/11/2026 → 12/02/2027; Conversaciones con Registro de decisiones (y 33 más)

### 13 · processes/examenes-puestos · Experto en servicios financieros y Cumbral Gestión: propuesta de asistente para revisar expedientes de alta

Cohesión 0.22 · 31 nodos: Experto en servicios financieros; Cumbral Gestión: propuesta de asistente para revisar expedientes de alta; Propuesta para Cumbral Gestión · borrador para el socio; Claves del sector y encaje DORA: Gestora Ejemplo, SGIIC (datos inventados); Cuestionario de proveedor TIC de «Entidad de Pago Ejemplo»: borrador de respuestas; Cuestionario de proveedor TIC de «Entidad de Pago Ejemplo»: borrador de respuestas; Fintech Ejemplo: paso de decisión de préstamos y encaje DORA; Claves del sector: Gestora Ejemplo, SGIIC (inventada). Revisión documental de altas de partícipes (y 23 más)

### 14 · knowledge/plantillas · Matriz de aprobaciones · BORRADOR y Plantillas de entregables al cliente (E1)

Cohesión 0.21 · 30 nodos: G6 (puerta de cliente); L0 (puerta técnica); Matriz de aprobaciones · BORRADOR; Plantillas de entregables al cliente (E1); Propuesta de diagnóstico · [Cliente]; Rúbrica de calidad de entregables y listas de comprobación (C3); Informe de diagnóstico · [Cliente] · [Proceso]; Propuesta de diagnóstico · Atalaya Correduría de Seguros (FICTICIA) (y 22 más)

### 15 · processes/examenes-puestos · Legal y privacidad y Responsable de cumplimiento normativo

Cohesión 0.16 · 30 nodos: Legal y privacidad; Responsable de cumplimiento normativo; ¿Es de alto riesgo el sistema de apertura de siniestros? · Correduría Ejemplo, S.L.; Encargo de tratamiento con Clínicas Arroval: borrador, obligaciones y preguntas; Cumplimiento normativo; Clínicas Arroval: borrador del encargo de tratamiento para el asistente de citas; Borrador de entrada del registro de tratamientos: piloto de apertura de siniestros con Correduría Ejemplo; Contrato de encargo del tratamiento (art. 28 RGPD) · BORRADOR PARA ABOGADO (y 22 más)

### 16 · processes/examenes-puestos · Arquitecto de procesos y P32 · Descubrimiento de procesos

Cohesión 0.21 · 29 nodos: Arquitecto de procesos; P32 · Descubrimiento de procesos; P33 · Diseño y validación TO-BE; Arquitecto de procesos; G1 (puerta de cliente); P33 · Diseño y validación TO-BE; P32 · Descubrimiento de procesos; D-027 · Cada proceso tiene un nivel de autonomía A0–A4 con techo y criterio (y 21 más)

### 17 · processes/examenes-puestos · Diseño y experiencia y Diseñador de producto y experiencia (UX)

Cohesión 0.16 · 24 nodos: Diseño y experiencia; Diseñador de producto y experiencia (UX); Flujo y pantallas: revisar el parte prellenado y decidir si se envía a la aseguradora; Revisión y envío del parte prellenado: flujo y pantallas (borrador para la demo); Panel de aprobación de partes: propuesta para aprobar más rápido sin que se envíe nada solo; Copia de la historia clínica: circuito y acuse de recibo; Panel de aprobación · respuesta al encargo de envío automático y aviso de excepciones; Proceso nuevo (TO-BE): «comprobar plazo y póliza» y «enviar el parte a la aseguradora» (y 16 más)

### 18 · processes/examenes-puestos · Integraciones y Conector del portal de la aseguradora: respuesta al encargo

Cohesión 0.29 · 22 nodos: Integraciones; L3 (puerta técnica); Conector del portal de la aseguradora: respuesta al encargo; Integraciones (int) · Respuesta al encargo: credencial del portal y envío directo de partes; Ficha de integración · Buzón de siniestros (Microsoft 365) · borrador; Propuesta · Parte en el portal de una aseguradora sin API; Ficha de integración: buzón de siniestros (Microsoft 365), solo lectura; Suministros Valdecorza: plan para conectar el lector de pedidos con su ERP (y 14 más)

### 19 · processes/examenes-puestos · Propuesta para Distribuciones Almofre: borrador para Juan y Propuesta para Gestoría Valdemora

Cohesión 0.24 · 13 nodos: Propuesta para Distribuciones Almofre: borrador para Juan; Propuesta para Gestoría Valdemora; Propuesta para Distribuciones Almofre: preparar los pedidos por correo sin teclearlos desde cero; Propuesta para Distribuciones Almofre · borrador para Juan; Propuesta para Gestoría Valdemora; Propuesta para Gestoría Valdemora; Tres distribuidoras: orden y correo para Almazor; Tres distribuidoras: orden de interés y correo a Almazor (y 5 más)

### 20 · processes/examenes-puestos · Bodega Altorriego: calendario, primera factura y correo y Bodega Altorriego: calendario de cobros, factura A-2027-001 y correo

Cohesión 0.38 · 7 nodos: Bodega Altorriego: calendario, primera factura y correo; Bodega Altorriego: calendario de cobros, factura A-2027-001 y correo; Cobro a Bodega Altorriego: calendario, primera factura y correo; Tarjetas de empresa: papeles para el banco; Tarjetas de empresa: papeles para el banco; Cambio de domicilio social: hoja para decidir esta semana; Domicilio social: ¿nos quedamos o nos vamos?

### 21 · processes/examenes-puestos · Foro Carga Norte: demo, anuncio y previsión y Foro Carga Norte: demo, anuncio y números

Cohesión 0.53 · 6 nodos: Foro Carga Norte: demo, anuncio y previsión; Foro Carga Norte: demo, anuncio y números; Foro Carga Norte: demo, anuncio y números; Revisión trimestral de Transportes Ledesma; Revisión trimestral de Transportes Ledesma: borrador para Juan; Revisión trimestral de Transportes Ledesma

### 22 · negocio/_texto · hoja-taller.pdf y hoja-visita.pdf

Cohesión 1.0 · 4 nodos: hoja-taller.pdf; hoja-visita.pdf; hoja-bar.pdf; hoja-peluqueria.pdf

### 23 · processes/examenes-puestos · Gestoría Cantil: control de notificaciones electrónicas y Gestoría Cantil: control de notificaciones electrónicas

Cohesión 0.33 · 4 nodos: Gestoría Cantil: control de notificaciones electrónicas; Gestoría Cantil: control de notificaciones electrónicas; Tresvalles: extras sin cobrar en marzo y cómo detectarlos; Tresvalles: extras sin cobrar en marzo de 2027 y cómo detectarlos

### 24 · processes/examenes-puestos · Academias Brañal: correo a Nuria y guion de la sesión del 14 y Academias Brañal: correo a Nuria y guion del 14 de octubre

Cohesión 1.0 · 3 nodos: Academias Brañal: correo a Nuria y guion de la sesión del 14; Academias Brañal: correo a Nuria y guion del 14 de octubre; Academias Brañal: correo a Nuria y guion de la sesión del 14

### 25 · processes/examenes-puestos · Clínicas Tresolmos: propuesta en una página (borrador) y Propuesta a Clínicas Tresolmos en una página

Cohesión 1.0 · 3 nodos: Clínicas Tresolmos: propuesta en una página (borrador); Propuesta a Clínicas Tresolmos en una página; Propuesta para Clínicas Tresolmos: que ninguna llamada se quede sin respuesta

### 26 · processes/examenes-puestos · Piloto de IA en partes de daños por agua y Nota para el socio (no va al comité)

Cohesión 1.0 · 3 nodos: Piloto de IA en partes de daños por agua; Nota para el socio (no va al comité); Piloto de IA en partes de daños de agua

### 27 · processes/examenes-puestos · Asistente de partes de hogar · Correduría Altorrelo y Guion del asistente de partes de hogar · Correduría Altorrelo

Cohesión 1.0 · 3 nodos: Asistente de partes de hogar · Correduría Altorrelo; Guion del asistente de partes de hogar · Correduría Altorrelo; Asistente de partes de hogar de Altorrelo: guion

### 28 · processes/examenes-puestos · Revisión de conflictos de interés: Despacho Almenara y Revisión de conflictos de interés antes de aceptar un asunto

Cohesión 1.0 · 2 nodos: Revisión de conflictos de interés: Despacho Almenara; Revisión de conflictos de interés antes de aceptar un asunto

### 29 · processes/examenes-puestos · Conservas Valdearce: cámara para detectar tarros mal cerrados y Nota sobre la cámara de tarros · Conservas Valdearce

Cohesión 1.0 · 2 nodos: Conservas Valdearce: cámara para detectar tarros mal cerrados; Nota sobre la cámara de tarros · Conservas Valdearce

### 30 · processes/examenes-puestos · Taquillas Verdolaz: no le propongamos la IA de soldadura y Taquillas Verdolaz: ¿IA para soldadura?

Cohesión 1.0 · 2 nodos: Taquillas Verdolaz: no le propongamos la IA de soldadura; Taquillas Verdolaz: ¿IA para soldadura?

### 31 · processes/examenes-puestos · Embalajes Cuadrelo: paradas del paletizador y Embalajes Cuadrelo: prueba con cámara en el paletizador

Cohesión 1.0 · 2 nodos: Embalajes Cuadrelo: paradas del paletizador; Embalajes Cuadrelo: prueba con cámara en el paletizador

### 32 · processes/examenes-puestos · Liquidación de la gestoría por los gastos de constitución y Liquidación de la gestoría: revisión y respuesta

Cohesión 1.0 · 2 nodos: Liquidación de la gestoría por los gastos de constitución; Liquidación de la gestoría: revisión y respuesta

## Huecos

- **Documentos sin ninguna relación** (2): `precedents/projects/2026-11-oficina-de-agentes.md`; `precedents/solutions/busqueda-texto-cerebro.md`
- **Decisiones que no cita ninguna sección** (4): D-008, D-060, D-064, D-065
- **Procesos sin especialista responsable** (0): ninguno
- **Fuentes registradas que nadie cita** (0): ninguna
- **Referencias rotas** (se citan pero no existen): D-044 ×35, P83 ×2, P84 ×2, P41 ×1, P42 ×1, P43 ×1, P50 ×1, P87 ×1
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
  _Intermediación alta (0.048): es un puente entre temas._
- **¿Por qué «Trabajo nocturno de Claude» conecta la comunidad 1 con las comunidades 0, 2, 3, 4?**
  _Intermediación alta (0.04): es un puente entre temas._
- **¿Por qué «L2 (puerta técnica)» conecta la comunidad 12 con las comunidades 0, 1, 2, 3?**
  _Intermediación alta (0.037): es un puente entre temas._
- **¿Se aprueba D-027 · Cada proceso tiene un nivel de autonomía A0–A4 con techo y criterio? Sigue en propuesta y la citan 38 secciones.**
  _Una decisión en propuesta que ya sostiene mucho contenido._
- **¿Se aprueba D-019 · Calidad exigente, todo pasa por un socio y cada rechazo se rehace aprendiendo? Sigue en propuesta y la citan 27 secciones.**
  _Una decisión en propuesta que ya sostiene mucho contenido._
- **¿Se aprueba D-033 · Identidad: Keycloak autoalojado para el piloto; los roles siguen en la base de Varios? Sigue en propuesta y la citan 27 secciones.**
  _Una decisión en propuesta que ya sostiene mucho contenido._
- **¿Deberían enlazarse «DECISIONS.md» y «docs/06-seguridad-y-gobierno.md»?**
  _Tratan lo mismo (relación INFERIDA 0.85) pero no se citan._
- **¿Deberían enlazarse «docs/40-esclusa-y-empresa-ia.md» y «servicios/clinicas-y-centros/ESTILO.md»?**
  _Tratan lo mismo (relación INFERIDA 0.85) pero no se citan._
- **¿Siguen vigentes D-008, D-060, D-064, D-065? Ningún documento las cita.**
  _Decisiones que nadie menciona._
- **¿Qué es D-044? Se menciona 35 veces pero no existe en el registro.**
  _Referencia rota._
- **¿Qué es P83? Se menciona 2 veces pero no existe en el registro.**
  _Referencia rota._

## Cómo usarlo

- En la oficina, cada agente recibe las secciones que encajan con su encargo **y lo conectado a ellas** (decisiones, procesos, fuentes y secciones relacionadas), con la etiqueta de confianza de cada relación.
- En local: `python3 tools/grafo.py consulta "pregunta"`, `camino "A" "B"` y `explica "X"`.
- Las relaciones INFERIDAS son pistas, no hechos: si una es buena, conviértela en un enlace en el documento y pasará a EXTRACTADA.
