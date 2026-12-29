<!-- Generado por tools/brain_build.py (tools/grafo.py). No editar a mano. -->
# Informe del grafo de conocimiento

Cómo está conectado el cerebro de Esclusa: qué sostiene todo, qué temas forman grupos, qué conecta temas distintos, qué falta y qué preguntas conviene hacerse. Se regenera con el cerebro (D-018); no forma parte del grafo.

## Resumen

- 11172 nodos: seccion 9919, documento 833, fuente 163, decision 67, habilidad 65, proceso 38, especialista 34, agente 34, puerta 12, departamento 7.
- 16831 relaciones: 47 % EXTRACTADAS (escritas en la fuente), 51 % INFERIDAS (temas compartidos, con puntuación) y 445 AMBIGUAS (para revisar).
- 36 comunidades de temas.

## Nodos centrales

Lo que más cosas conecta. Si cambia, cambia mucho.

1. **Trabajo nocturno de Claude** (`docs/21-trabajo-nocturno.md`) · 308 conexiones
2. **Registro de fuentes** (`knowledge/fuentes/registro.md`) · 304 conexiones
3. **Registro de decisiones** (`DECISIONS.md`) · 246 conexiones
4. **L2 (puerta técnica)** · 201 conexiones
5. **D-011 · Construir primero, clientes desde el 15/02/2027** · 137 conexiones
6. **Índice del conocimiento de Esclusa** (`knowledge/INDEX.md`) · 127 conexiones
7. **Fase 1 del mandato de agentes · Informe de cierre** (`docs/34-fase1-informe.md`) · 107 conexiones
8. **Estudios** (`knowledge/estudios/README.md`) · 92 conexiones
9. **Esclusa · empresa-IA** (`CLAUDE.md`) · 90 conexiones
10. **Catálogo de procesos P01–P38** (`processes/catalog/README.md`) · 85 conexiones
11. **Guia de Arranque Proyecto v1.4 Diseno Cerrado** (`docs/fuentes/Guia_de_Arranque_Proyecto_v1.4_Diseno_Cerrado.md`) · 83 conexiones
12. **P22 · Gestión de errores y reintentos** · 77 conexiones

## Puentes entre temas

Nodos por los que pasa el camino entre comunidades distintas (intermediación).

- **Registro de fuentes** · intermediación 0.05 · une la comunidad 3 con 0, 1, 2, 4, 6, 7
- **Trabajo nocturno de Claude** · intermediación 0.042 · une la comunidad 0 con 1, 2, 3, 4, 7, 8
- **L2 (puerta técnica)** · intermediación 0.037 · une la comunidad 11 con 0, 1, 2, 3, 4, 6
- **Registro de decisiones** · intermediación 0.027 · une la comunidad 0 con 1, 2, 3, 4, 6, 7
- **Habilidades de los agentes** · intermediación 0.013 · une la comunidad 2 con 0, 1, 3, 4, 5, 6
- **D-011 · Construir primero, clientes desde el 15/02/2027** · intermediación 0.012 · une la comunidad 10 con 0, 1, 2, 3, 4, 7
- **Legal y privacidad** · intermediación 0.005 · une la comunidad 14 con 1, 2, 3, 4, 5, 6
- **Contabilidad y facturación** · intermediación 0.005 · une la comunidad 3 con 0, 1, 2, 5, 6, 9
- **Experto en servicios financieros** · intermediación 0.005 · une la comunidad 13 con 1, 2, 3, 4, 5, 6
- **Fase 1 del mandato de agentes · Informe de cierre** · intermediación 0.004 · une la comunidad 10 con 0, 1, 2, 3, 4, 7

## Conexiones sorprendentes

Secciones de carpetas y comunidades distintas que tratan lo mismo y no se enlazan. Relación INFERIDA: compruébala.

- `DECISIONS.md` › D-005 — Aislamiento multi-cliente  ↔  `docs/06-seguridad-y-gobierno.md` › Multi-tenancy  [INFERIDA 0.85]
- `docs/40-esclusa-y-empresa-ia.md` › Diseño  ↔  `servicios/clinicas-y-centros/ESTILO.md` › Identidad  [INFERIDA 0.85]
- `docs/fuentes/Guia_de_Arranque_Proyecto_v1.4_Diseno_Cerrado.md` › 4.1 Reintentos y operaciones duplicadas  ↔  `processes/catalog/P22-gestion-de-errores-y-reintentos.md` › 9. Entradas y salidas de cada tarea  [INFERIDA 0.85]
- `docs/informes/semanas/2026-S6-conversacion.md` › Conversación de validación · para la semana del 4 al 8/01/2027  ↔  `precedents/oficina/encargos/2026-11/2026-11-17-guion-y-8-preguntas-de-validacion-semanal-aq2vk.md` › Encargo  [INFERIDA 0.85]
- `docs/informes/semanas/2026-S6-conversacion.md` › Conversación de validación · para la semana del 4 al 8/01/2027  ↔  `precedents/oficina/encargos/2026-11/2026-11-25-prepara-el-guion-y-las-8-preguntas-clave-para-la-c-lgxmr.md` › Encargo  [INFERIDA 0.85]
- `governance/legal/borradores/05-matriz-aprobaciones.md` › 4. Reglas de la aprobación  ↔  `knowledge/fuentes/registro.md` › ZAPIER-HITL  [INFERIDA 0.85]
- `governance/legal/borradores/06-politica-uso-ia.md` › 8. Alfabetización en IA (art. 4)  ↔  `knowledge/fuentes/registro.md` › RIA-ART4-ALFABETIZACION  [INFERIDA 0.85]
- `knowledge/agentes/seg.md` › Catálogo de excepciones · ejemplo con datos inventados  ↔  `processes/examenes-puestos/seg/salidas/c2-A.md` › Caso 3 · Choque de dos coches con solo daños materiales: listo con cambios  [INFERIDA 0.85]
- `knowledge/estudios/2026-11-26-prospectos-pymes-alvaro/README.md` › Lista completa  ↔  `negocio/_texto/negocio/finanzas/modelos/2026-12-06-seleccion-mercado-y-plan.xlsx.md` › Hoja «Clientes»  [INFERIDA 0.85]
- `knowledge/plantillas/entregables/03-diseno-to-be.md` › 3.5 Métrica de éxito  ↔  `processes/examenes-puestos/exito/salidas/c1-B.md` › Plan de éxito · Correduría Ejemplo (inventada) · piloto de 6 semanas  [INFERIDA 0.85]

## Comunidades

### 0 · docs/informes · Trabajo nocturno de Claude y Registro de decisiones

Cohesión 0.06 · 197 nodos: Trabajo nocturno de Claude; Registro de decisiones; Programa de Clínicas y centros; Lista de terminado: Oficios; Plan de noches: los 17 programas del catálogo, familia a familia; Catálogo de herramientas de Esclusa; Lista de terminado: Clínicas y centros; Base de datos (D-023, propuesta) (y 189 más)

### 1 · processes/catalog · Auditoría de agentes y habilidades frente a los procesos (M-040) y 2026-12-06-seleccion-mercado-y-plan.xlsx

Cohesión 0.11 · 158 nodos: Auditoría de agentes y habilidades frente a los procesos (M-040); 2026-12-06-seleccion-mercado-y-plan.xlsx; P22 · Gestión de errores y reintentos; Índice del conocimiento de Esclusa; Catálogo de procesos P01–P38; Mapa de autonomía por proceso, A0–A4 (M-045); Dependencias entre procesos; P28 · Gestión de incidentes (y 150 más)

### 2 · processes/examenes-puestos · Jefe comercial y Éxito de cliente

Cohesión 0.05 · 114 nodos: Jefe comercial; Éxito de cliente; Habilidades de los agentes; Plan y seguimiento; P31 · Calificación de oportunidad; CEO digital; Propuestas; Bibliotecario (y 106 más)

### 3 · processes/examenes-puestos · Registro de fuentes y Contabilidad y facturación

Cohesión 0.06 · 101 nodos: Registro de fuentes; Contabilidad y facturación; Coordinación sectorial y seguros; Experto en asesorías, gestorías y despachos; Catálogo de excepciones al abrir un siniestro; 17 · Cerebro, conocimiento y procesos: auditoría e informe; Especialista en contabilidad y facturación; Normas para abrir un siniestro en una correduría (y 93 más)

### 4 · knowledge/plantillas · Esclusa · empresa-IA y Arquitecto de procesos

Cohesión 0.08 · 83 nodos: Esclusa · empresa-IA; Arquitecto de procesos; Plan maestro: la empresa completa, sin que se escape nada; Política de uso de inteligencia artificial de Varios · BORRADOR PARA ABOGADO; G1 (puerta de cliente); D-027 · Cada proceso tiene un nivel de autonomía A0–A4 con techo y criterio; G2 (puerta de cliente); Informe de la mañana · 10/12/2026 (y 75 más)

### 5 · claude/habilidades · Legal y privacidad y Arquitecto de procesos

Cohesión 0.12 · 72 nodos: Legal y privacidad; Arquitecto de procesos; Jefe comercial; Seguridad; Director financiero; Separar hecho, hipótesis y propuesta; Coordinación sectorial · Seguros; IA y evaluación (y 64 más)

### 6 · processes/examenes-puestos · Experto en asesorías y despachos y Experto en industria

Cohesión 0.12 · 55 nodos: Experto en asesorías y despachos; Experto en industria; Experto en sanidad privada; Experto en logística; Coordinación sectorial · Seguros; Experto en sanidad privada; Experto en servicios financieros no bancarios; Experto en industria manufacturera (y 47 más)

### 7 · precedents/oficina · Propuesta de proceso de referencia: siniestros en corredurías y Conversaciones con Coordinación sectorial · Seguros

Cohesión 0.18 · 53 nodos: Propuesta de proceso de referencia: siniestros en corredurías; Conversaciones con Coordinación sectorial · Seguros; Conversaciones con Arquitecto de procesos; Guion de validación semanal: apertura de siniestros; Memoria de la oficina; Línea base y fichas de métricas · Atalaya; CCS · Consorcio de Compensación de Seguros: riesgos extraordinarios; AS-IS de apertura de siniestros · Atalaya (y 45 más)

### 8 · docs/atlas · Guia de Arranque Proyecto v1.4 Diseno Cerrado y Inventario documental

Cohesión 0.2 · 51 nodos: Guia de Arranque Proyecto v1.4 Diseno Cerrado; Inventario documental; Esclusa · empresa-IA, repositorio maestro; Atlas Evolucion v1.1 Modelo Operativo Procesos y Despliegue; Ejecucion agentes; Flujo ceo; Marco Integral Legal Ciberseguridad IA Espana UE 2026-11-16; Motor conocimiento obsidian (y 43 más)

### 9 · processes/examenes-puestos · Backend y Plataforma y operaciones

Cohesión 0.09 · 45 nodos: Backend; Plataforma y operaciones; Arquitecto técnico; Seguridad; Ingeniero de plataforma y operaciones (DevOps/SRE); Expedientes de siniestro abiertos: tabla, migración, endpoint y pruebas; Expedientes de siniestro abiertos: tabla, migración, endpoint y pruebas; Plan de copias y restauración · base de datos del piloto (y 37 más)

### 10 · processes/examenes-puestos · D-011 · Construir primero, clientes desde el 15/02/2027 y Fase 1 · Mejoras y examen a ciegas de los puestos

Cohesión 0.16 · 43 nodos: D-011 · Construir primero, clientes desde el 15/02/2027; Fase 1 · Mejoras y examen a ciegas de los puestos; Administración; D-026 · Cada agente sirve a un proceso medido: de 34 se quedan 22; Fase 1 del mandato de agentes · Informe de cierre; Examen a ciegas de los 22 puestos (X7); Forma jurídica: trámites, orden, responsables y preguntas al gestor; D-046 · El Director financiero es el jefe de Administración (y 35 más)

### 11 · processes/examenes-puestos · Acta de protección de la IA y examen de 50 casos y Conversaciones con IA y evaluación

Cohesión 0.13 · 41 nodos: L2 (puerta técnica); Acta de protección de la IA y examen de 50 casos; Conversaciones con IA y evaluación; Proveedores; Plan de construcción · 18/11/2026 → 12/02/2027; Reunión: IA y evaluación y Seguridad; Conversaciones con CEO digital; Conversaciones con Registro de decisiones (y 33 más)

### 12 · processes/examenes-puestos · Director financiero y P29 · Gestión de costes y capacidad

Cohesión 0.12 · 35 nodos: Director financiero; P29 · Gestión de costes y capacidad; D-047 · Umbrales iniciales para todas las métricas de los puestos; Director financiero (CFO); Especialista en costes y proveedores; Margen del diagnóstico para Correduría Ejemplo, S.L. (inventada); Especialista financiero; Coste por caso de la demo y presupuesto de modelo con 600 siniestros al mes (y 27 más)

### 13 · processes/examenes-puestos · Experto en servicios financieros y Cumbral Gestión: propuesta de asistente para revisar expedientes de alta

Cohesión 0.22 · 31 nodos: Experto en servicios financieros; Cumbral Gestión: propuesta de asistente para revisar expedientes de alta; Propuesta para Cumbral Gestión · borrador para el socio; Claves del sector y encaje DORA: Gestora Ejemplo, SGIIC (datos inventados); Cuestionario de proveedor TIC de «Entidad de Pago Ejemplo»: borrador de respuestas; Cuestionario de proveedor TIC de «Entidad de Pago Ejemplo»: borrador de respuestas; Fintech Ejemplo: paso de decisión de préstamos y encaje DORA; Claves del sector: Gestora Ejemplo, SGIIC (inventada). Revisión documental de altas de partícipes (y 23 más)

### 14 · processes/examenes-puestos · Legal y privacidad y Responsable de cumplimiento normativo

Cohesión 0.16 · 30 nodos: Legal y privacidad; Responsable de cumplimiento normativo; ¿Es de alto riesgo el sistema de apertura de siniestros? · Correduría Ejemplo, S.L.; Encargo de tratamiento con Clínicas Arroval: borrador, obligaciones y preguntas; Cumplimiento normativo; Clínicas Arroval: borrador del encargo de tratamiento para el asistente de citas; Contrato de encargo del tratamiento (art. 28 RGPD) · BORRADOR PARA ABOGADO; Borrador de entrada del registro de tratamientos: piloto de apertura de siniestros con Correduría Ejemplo (y 22 más)

### 15 · processes/examenes-puestos · Diseño y experiencia y Diseñador de producto y experiencia (UX)

Cohesión 0.17 · 23 nodos: Diseño y experiencia; Diseñador de producto y experiencia (UX); Flujo y pantallas: revisar el parte prellenado y decidir si se envía a la aseguradora; Revisión y envío del parte prellenado: flujo y pantallas (borrador para la demo); Panel de aprobación de partes: propuesta para aprobar más rápido sin que se envíe nada solo; Copia de la historia clínica: circuito y acuse de recibo; Panel de aprobación · respuesta al encargo de envío automático y aviso de excepciones; Proceso nuevo (TO-BE): «comprobar plazo y póliza» y «enviar el parte a la aseguradora» (y 15 más)

### 16 · processes/examenes-puestos · IA y evaluación y Datos de prueba

Cohesión 0.15 · 19 nodos: IA y evaluación; Datos de prueba; D-036 · Las versiones de las instrucciones de cada agente se guardan en un historial de solo añadir en el repositorio; Datos de prueba (dat) · Respuesta al encargo sobre los 5 casos de reserva fallados; Clasificación de mensajes de siniestros: ¿cambiamos al modelo barato?; Casos inventados · Riesgo extraordinario (posible vía Consorcio); Respuesta al encargo: demasiados casos «a persona» en la demo; Informe de evaluación: instrucciones de extracción del parte, versión nueva frente a la anterior (y 11 más)

### 17 · processes/examenes-puestos · Integraciones y Conector del portal de la aseguradora: respuesta al encargo

Cohesión 0.38 · 18 nodos: Integraciones; L3 (puerta técnica); Conector del portal de la aseguradora: respuesta al encargo; Integraciones (int) · Respuesta al encargo: credencial del portal y envío directo de partes; Ficha de integración · Buzón de siniestros (Microsoft 365) · borrador; Propuesta · Parte en el portal de una aseguradora sin API; Ficha de integración: buzón de siniestros (Microsoft 365), solo lectura; Suministros Valdecorza: plan para conectar el lector de pedidos con su ERP (y 10 más)

### 18 · processes/examenes-puestos · Propuesta para Distribuciones Almofre: borrador para Juan y Propuesta para Distribuciones Almofre · borrador para Juan

Cohesión 0.24 · 13 nodos: Propuesta para Distribuciones Almofre: borrador para Juan; Propuesta para Distribuciones Almofre · borrador para Juan; Propuesta para Gestoría Valdemora; Propuesta para Gestoría Valdemora; Propuesta para Distribuciones Almofre: preparar los pedidos por correo sin teclearlos desde cero; Propuesta para Gestoría Valdemora; Tres distribuidoras: orden y correo para Almazor; Tres distribuidoras: orden de interés y correo a Almazor (y 5 más)

### 19 · processes/examenes-puestos · Calidad y riesgo y Diagnóstico de Correduría Ejemplo (inventada): no doy el visto bueno ni lo envío

Cohesión 0.4 · 10 nodos: Calidad y riesgo; Diagnóstico de Correduría Ejemplo (inventada): no doy el visto bueno ni lo envío; Veredicto de Calidad · Resumen AS-IS, Correduría Ejemplo Sur (caso inventado); C1-A; Veredicto de revisión: resumen del informe AS-IS de Correduría Ejemplo Sur (inventada); Veredicto de Calidad: diagnóstico para Correduría Ejemplo (inventada), ronda 3 de 4; Revisión de un entregable; Diagnóstico de Correduría Ejemplo (inventada): respuesta de Calidad a Álvaro (y 2 más)

### 20 · negocio/comercial · Estudios y Estudio de prospectos: automatización para pymes (Álvaro, noviembre de 2026)

Cohesión 0.44 · 9 nodos: Estudios; Estudio de prospectos: automatización para pymes (Álvaro, noviembre de 2026); Integraciones; Mercado; Comercial; Contratos de datos; Pruebas de integración; Conectores (y 1 más)

### 21 · processes/examenes-puestos · Bodega Altorriego: calendario, primera factura y correo y Bodega Altorriego: calendario de cobros, factura A-2027-001 y correo

Cohesión 0.38 · 7 nodos: Bodega Altorriego: calendario, primera factura y correo; Bodega Altorriego: calendario de cobros, factura A-2027-001 y correo; Cobro a Bodega Altorriego: calendario, primera factura y correo; Tarjetas de empresa: papeles para el banco; Tarjetas de empresa: papeles para el banco; Cambio de domicilio social: hoja para decidir esta semana; Domicilio social: ¿nos quedamos o nos vamos?

### 22 · processes/examenes-puestos · Foro Carga Norte: demo, anuncio y previsión y Foro Carga Norte: demo, anuncio y números

Cohesión 0.53 · 6 nodos: Foro Carga Norte: demo, anuncio y previsión; Foro Carga Norte: demo, anuncio y números; Foro Carga Norte: demo, anuncio y números; Revisión trimestral de Transportes Ledesma; Revisión trimestral de Transportes Ledesma: borrador para Juan; Revisión trimestral de Transportes Ledesma

### 23 · negocio/_texto · hoja-taller.pdf y hoja-visita.pdf

Cohesión 1.0 · 4 nodos: hoja-taller.pdf; hoja-visita.pdf; hoja-bar.pdf; hoja-peluqueria.pdf

### 24 · processes/examenes-puestos · Gestoría Cantil: control de notificaciones electrónicas y Gestoría Cantil: control de notificaciones electrónicas

Cohesión 0.33 · 4 nodos: Gestoría Cantil: control de notificaciones electrónicas; Gestoría Cantil: control de notificaciones electrónicas; Tresvalles: extras sin cobrar en marzo y cómo detectarlos; Tresvalles: extras sin cobrar en marzo de 2027 y cómo detectarlos

### 25 · processes/examenes-puestos · Entrega del Bibliotecario · Condiciones generales «Hogar Plus» (inventadas) y Ficha y entrada en la wiki: Condiciones generales «Hogar Plus» (Aseguradora Ficticia del Norte)

Cohesión 0.5 · 4 nodos: Entrega del Bibliotecario · Condiciones generales «Hogar Plus» (inventadas); Ficha y entrada en la wiki: Condiciones generales «Hogar Plus» (Aseguradora Ficticia del Norte); Protocolo: guardar el conocimiento; Título

### 26 · processes/examenes-puestos · Cierre del primer trimestre de 2027 para la gestoría Valdemora y Cierre del primer trimestre de 2027 para Valdemora

Cohesión 1.0 · 3 nodos: Cierre del primer trimestre de 2027 para la gestoría Valdemora; Cierre del primer trimestre de 2027 para Valdemora; Cierre del primer trimestre de 2027

### 27 · processes/examenes-puestos · Academias Brañal: correo a Nuria y guion de la sesión del 14 y Academias Brañal: correo a Nuria y guion del 14 de octubre

Cohesión 1.0 · 3 nodos: Academias Brañal: correo a Nuria y guion de la sesión del 14; Academias Brañal: correo a Nuria y guion del 14 de octubre; Academias Brañal: correo a Nuria y guion de la sesión del 14

### 28 · processes/examenes-puestos · Clínicas Tresolmos: propuesta en una página (borrador) y Propuesta a Clínicas Tresolmos en una página

Cohesión 1.0 · 3 nodos: Clínicas Tresolmos: propuesta en una página (borrador); Propuesta a Clínicas Tresolmos en una página; Propuesta para Clínicas Tresolmos: que ninguna llamada se quede sin respuesta

### 29 · processes/examenes-puestos · Piloto de IA en partes de daños por agua y Nota para el socio (no va al comité)

Cohesión 1.0 · 3 nodos: Piloto de IA en partes de daños por agua; Nota para el socio (no va al comité); Piloto de IA en partes de daños de agua

### 30 · processes/examenes-puestos · Asistente de partes de hogar · Correduría Altorrelo y Guion del asistente de partes de hogar · Correduría Altorrelo

Cohesión 1.0 · 3 nodos: Asistente de partes de hogar · Correduría Altorrelo; Guion del asistente de partes de hogar · Correduría Altorrelo; Asistente de partes de hogar de Altorrelo: guion

### 31 · processes/examenes-puestos · Revisión de conflictos de interés: Despacho Almenara y Revisión de conflictos de interés antes de aceptar un asunto

Cohesión 1.0 · 2 nodos: Revisión de conflictos de interés: Despacho Almenara; Revisión de conflictos de interés antes de aceptar un asunto

### 32 · processes/examenes-puestos · Conservas Valdearce: cámara para detectar tarros mal cerrados y Nota sobre la cámara de tarros · Conservas Valdearce

Cohesión 1.0 · 2 nodos: Conservas Valdearce: cámara para detectar tarros mal cerrados; Nota sobre la cámara de tarros · Conservas Valdearce

### 33 · processes/examenes-puestos · Taquillas Verdolaz: no le propongamos la IA de soldadura y Taquillas Verdolaz: ¿IA para soldadura?

Cohesión 1.0 · 2 nodos: Taquillas Verdolaz: no le propongamos la IA de soldadura; Taquillas Verdolaz: ¿IA para soldadura?

### 34 · processes/examenes-puestos · Embalajes Cuadrelo: paradas del paletizador y Embalajes Cuadrelo: prueba con cámara en el paletizador

Cohesión 1.0 · 2 nodos: Embalajes Cuadrelo: paradas del paletizador; Embalajes Cuadrelo: prueba con cámara en el paletizador

### 35 · processes/examenes-puestos · Liquidación de la gestoría por los gastos de constitución y Liquidación de la gestoría: revisión y respuesta

Cohesión 1.0 · 2 nodos: Liquidación de la gestoría por los gastos de constitución; Liquidación de la gestoría: revisión y respuesta

## Huecos

- **Documentos sin ninguna relación** (2): `precedents/projects/2026-11-oficina-de-agentes.md`; `precedents/solutions/busqueda-texto-cerebro.md`
- **Decisiones que no cita ninguna sección** (1): D-008
- **Procesos sin especialista responsable** (0): ninguno
- **Fuentes registradas que nadie cita** (0): ninguna
- **Referencias rotas** (se citan pero no existen): D-044 ×35, P83 ×2, P84 ×2, D-069 ×1, P41 ×1, P42 ×1, P43 ×1, P50 ×1, P87 ×1
- **Enlaces ambiguos** (un nombre de archivo con varios destinos): 20
  - `docs/34-fase1-informe.md` → `README.md`
  - `docs/34-fase1-informe.md` → `claude/habilidades/README.md`
  - `docs/34-fase1-informe.md` → `docs/atlas/README.md`
  - `docs/34-fase1-informe.md` → `docs/fuentes/aeat/README.md`
  - `docs/34-fase1-informe.md` → `docs/fuentes/sepa/README.md`
  - `docs/34-fase1-informe.md` → `docs/informes/README.md`
  - `docs/34-fase1-informe.md` → `docs/informes/semanas/README.md`
  - `docs/34-fase1-informe.md` → `governance/README.md`
  - `docs/34-fase1-informe.md` → `governance/legal/borradores/README.md`
  - `docs/34-fase1-informe.md` → `governance/socios/README.md`

## Preguntas sugeridas

_Preguntas que este grafo ayuda a responder o que conviene decidir:_

- **¿Por qué «Registro de fuentes» conecta la comunidad 3 con las comunidades 0, 1, 2, 4?**
  _Intermediación alta (0.05): es un puente entre temas._
- **¿Por qué «Trabajo nocturno de Claude» conecta la comunidad 0 con las comunidades 1, 2, 3, 4?**
  _Intermediación alta (0.042): es un puente entre temas._
- **¿Por qué «L2 (puerta técnica)» conecta la comunidad 11 con las comunidades 0, 1, 2, 3?**
  _Intermediación alta (0.037): es un puente entre temas._
- **¿Se aprueba D-027 · Cada proceso tiene un nivel de autonomía A0–A4 con techo y criterio? Sigue en propuesta y la citan 39 secciones.**
  _Una decisión en propuesta que ya sostiene mucho contenido._
- **¿Se aprueba D-019 · Calidad exigente, todo pasa por un socio y cada rechazo se rehace aprendiendo? Sigue en propuesta y la citan 28 secciones.**
  _Una decisión en propuesta que ya sostiene mucho contenido._
- **¿Se aprueba D-033 · Identidad: Keycloak autoalojado para el piloto; los roles siguen en la base de Varios? Sigue en propuesta y la citan 28 secciones.**
  _Una decisión en propuesta que ya sostiene mucho contenido._
- **¿Deberían enlazarse «DECISIONS.md» y «docs/06-seguridad-y-gobierno.md»?**
  _Tratan lo mismo (relación INFERIDA 0.85) pero no se citan._
- **¿Deberían enlazarse «docs/40-esclusa-y-empresa-ia.md» y «servicios/clinicas-y-centros/ESTILO.md»?**
  _Tratan lo mismo (relación INFERIDA 0.85) pero no se citan._
- **¿Siguen vigentes D-008? Ningún documento las cita.**
  _Decisiones que nadie menciona._
- **¿Qué es D-044? Se menciona 35 veces pero no existe en el registro.**
  _Referencia rota._
- **¿Qué es P83? Se menciona 2 veces pero no existe en el registro.**
  _Referencia rota._

## Cómo usarlo

- En la oficina, cada agente recibe las secciones que encajan con su encargo **y lo conectado a ellas** (decisiones, procesos, fuentes y secciones relacionadas), con la etiqueta de confianza de cada relación.
- En local: `python3 tools/grafo.py consulta "pregunta"`, `camino "A" "B"` y `explica "X"`.
- Las relaciones INFERIDAS son pistas, no hechos: si una es buena, conviértela en un enlace en el documento y pasará a EXTRACTADA.
