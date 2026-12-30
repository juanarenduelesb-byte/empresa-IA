<!-- Generado por tools/brain_build.py (tools/grafo.py). No editar a mano. -->
# Informe del grafo de conocimiento

Cómo está conectado el cerebro de Esclusa: qué sostiene todo, qué temas forman grupos, qué conecta temas distintos, qué falta y qué preguntas conviene hacerse. Se regenera con el cerebro (D-018); no forma parte del grafo.

## Resumen

- 11536 nodos: seccion 10245, documento 858, fuente 164, decision 69, habilidad 65, especialista 44, proceso 38, agente 34, puerta 12, departamento 7.
- 17523 relaciones: 47 % EXTRACTADAS (escritas en la fuente), 50 % INFERIDAS (temas compartidos, con puntuación) y 448 AMBIGUAS (para revisar).
- 35 comunidades de temas.

## Nodos centrales

Lo que más cosas conecta. Si cambia, cambia mucho.

1. **Registro de fuentes** (`knowledge/fuentes/registro.md`) · 318 conexiones
2. **Trabajo nocturno de Claude** (`docs/21-trabajo-nocturno.md`) · 318 conexiones
3. **Registro de decisiones** (`DECISIONS.md`) · 263 conexiones
4. **L2 (puerta técnica)** · 204 conexiones
5. **D-011 · Construir primero, clientes desde el 15/02/2027** · 138 conexiones
6. **Índice del conocimiento de Esclusa** (`knowledge/INDEX.md`) · 137 conexiones
7. **Esclusa · empresa-IA** (`CLAUDE.md`) · 108 conexiones
8. **Fase 1 del mandato de agentes · Informe de cierre** (`docs/34-fase1-informe.md`) · 108 conexiones
9. **Estudios** (`knowledge/estudios/README.md`) · 93 conexiones
10. **Catálogo de procesos P01–P38** (`processes/catalog/README.md`) · 85 conexiones
11. **Guia de Arranque Proyecto v1.4 Diseno Cerrado** (`docs/fuentes/Guia_de_Arranque_Proyecto_v1.4_Diseno_Cerrado.md`) · 84 conexiones
12. **P22 · Gestión de errores y reintentos** · 80 conexiones

## Puentes entre temas

Nodos por los que pasa el camino entre comunidades distintas (intermediación).

- **Registro de fuentes** · intermediación 0.047 · une la comunidad 3 con 0, 1, 2, 4, 6, 7
- **Trabajo nocturno de Claude** · intermediación 0.041 · une la comunidad 2 con 0, 1, 3, 4, 6, 7
- **L2 (puerta técnica)** · intermediación 0.038 · une la comunidad 12 con 0, 1, 2, 3, 4, 6
- **Registro de decisiones** · intermediación 0.031 · une la comunidad 1 con 0, 2, 3, 4, 6, 7
- **D-011 · Construir primero, clientes desde el 15/02/2027** · intermediación 0.012 · une la comunidad 6 con 0, 1, 2, 3, 4, 7
- **Habilidades de los agentes** · intermediación 0.011 · une la comunidad 4 con 0, 2, 5, 6, 7, 8
- **Índice del conocimiento de Esclusa** · intermediación 0.005 · une la comunidad 0 con 1, 2, 3, 4, 6, 7
- **Legal y privacidad** · intermediación 0.005 · une la comunidad 13 con 0, 1, 3, 4, 5, 6
- **Contabilidad y facturación** · intermediación 0.004 · une la comunidad 8 con 0, 1, 2, 3, 4, 5
- **Éxito de cliente** · intermediación 0.004 · une la comunidad 4 con 0, 1, 5, 6, 7, 8

## Conexiones sorprendentes

Secciones de carpetas y comunidades distintas que tratan lo mismo y no se enlazan. Relación INFERIDA: compruébala.

- `DECISIONS.md` › D-005 — Aislamiento multi-cliente  ↔  `docs/06-seguridad-y-gobierno.md` › Multi-tenancy  [INFERIDA 0.85]
- `docs/40-esclusa-y-empresa-ia.md` › Diseño  ↔  `servicios/clinicas-y-centros/ESTILO.md` › Identidad  [INFERIDA 0.85]
- `docs/fuentes/Guia_de_Arranque_Proyecto_v1.4_Diseno_Cerrado.md` › 4.1 Reintentos y operaciones duplicadas  ↔  `processes/catalog/P22-gestion-de-errores-y-reintentos.md` › 9. Entradas y salidas de cada tarea  [INFERIDA 0.85]
- `docs/informes/semanas/2026-S6-conversacion.md` › Conversación de validación · para la semana del 4 al 8/01/2027  ↔  `precedents/oficina/encargos/2026-11/2026-11-17-guion-y-8-preguntas-de-validacion-semanal-aq2vk.md` › Encargo  [INFERIDA 0.85]
- `docs/informes/semanas/2026-S6-conversacion.md` › Conversación de validación · para la semana del 4 al 8/01/2027  ↔  `precedents/oficina/encargos/2026-11/2026-11-25-prepara-el-guion-y-las-8-preguntas-clave-para-la-c-lgxmr.md` › Encargo  [INFERIDA 0.85]
- `governance/legal/borradores/05-matriz-aprobaciones.md` › 4. Reglas de la aprobación  ↔  `knowledge/fuentes/registro.md` › ZAPIER-HITL  [INFERIDA 0.85]
- `knowledge/agentes/seg.md` › Catálogo de excepciones · ejemplo con datos inventados  ↔  `processes/examenes-puestos/seg/salidas/c2-A.md` › Caso 3 · Choque de dos coches con solo daños materiales: listo con cambios  [INFERIDA 0.85]
- `knowledge/estudios/2026-11-26-prospectos-pymes-alvaro/README.md` › Lista completa  ↔  `negocio/_texto/negocio/finanzas/modelos/2026-12-06-seleccion-mercado-y-plan.xlsx.md` › Hoja «Clientes»  [INFERIDA 0.85]
- `knowledge/identidad/manifiesto.md` › Quiénes somos  ↔  `web/varios/MAPA.md` › Nosotros (`nosotros.html`)  [INFERIDA 0.85]
- `knowledge/plantillas/entregables/02-informe-diagnostico.md` › 3.5 Riesgo  ↔  `processes/templates/proceso-cliente.md` › 4. Riesgo  [INFERIDA 0.85]

## Comunidades

### 0 · processes/catalog · Auditoría de agentes y habilidades frente a los procesos (M-040) y 2026-12-06-seleccion-mercado-y-plan.xlsx

Cohesión 0.11 · 148 nodos: Auditoría de agentes y habilidades frente a los procesos (M-040); 2026-12-06-seleccion-mercado-y-plan.xlsx; Índice del conocimiento de Esclusa; P22 · Gestión de errores y reintentos; P28 · Gestión de incidentes; Catálogo de procesos P01–P38; Mapa de autonomía por proceso, A0–A4 (M-045); P32 · Descubrimiento de procesos (y 140 más)

### 1 · docs · Registro de decisiones y Base de datos (D-023)

Cohesión 0.06 · 129 nodos: Registro de decisiones; Base de datos (D-023); Proceso de referencia: estado y plan hasta el Control B; Informe de la mañana · 29/11/2026; Plan maestro: la empresa completa, sin que se escape nada; Informe de la mañana · 28/11/2026; Inventario documental; Informe de la mañana · 27/11/2026 (y 121 más)

### 2 · servicios/clinicas-y-centros · Trabajo nocturno de Claude y Programa de Clínicas y centros

Cohesión 0.13 · 111 nodos: Trabajo nocturno de Claude; Programa de Clínicas y centros; Lista de terminado: Oficios; Plan de noches: los 17 programas del catálogo, familia a familia; Catálogo de herramientas de Esclusa; Lista de terminado: Clínicas y centros; Informe de la mañana · 05/12/2026; Informe de la mañana · 07/12/2026 (y 103 más)

### 3 · knowledge/sectores · Registro de fuentes y Coordinación sectorial y seguros

Cohesión 0.06 · 107 nodos: Registro de fuentes; Coordinación sectorial y seguros; Experto en asesorías, gestorías y despachos; Catálogo de excepciones al abrir un siniestro; Experto en servicios financieros no bancarios; Política de uso de inteligencia artificial de Varios · BORRADOR PARA ABOGADO; 17 · Cerebro, conocimiento y procesos: auditoría e informe; Normas para abrir un siniestro en una correduría (y 99 más)

### 4 · claude/habilidades · Éxito de cliente y Habilidades de los agentes

Cohesión 0.06 · 82 nodos: Éxito de cliente; Habilidades de los agentes; Plan y seguimiento; Propuestas; Métricas; Especialista en éxito de cliente; Especialista en propuestas y licitaciones; Plantillas de entregables al cliente (E1) (y 74 más)

### 5 · claude/habilidades · Legal y privacidad y Arquitecto de procesos

Cohesión 0.1 · 78 nodos: Legal y privacidad; Arquitecto de procesos; Jefe comercial; Seguridad; Director financiero; Separar hecho, hipótesis y propuesta; Coordinación sectorial · Seguros; IA y evaluación (y 70 más)

### 6 · processes/examenes-puestos · D-011 · Construir primero, clientes desde el 15/02/2027 y Fase 1 · Mejoras y examen a ciegas de los puestos

Cohesión 0.09 · 77 nodos: D-011 · Construir primero, clientes desde el 15/02/2027; Fase 1 · Mejoras y examen a ciegas de los puestos; D-026 · Cada agente sirve a un proceso medido: de 34 se quedan 22; Fase 1 del mandato de agentes · Informe de cierre; Jefe comercial; Examen a ciegas de los 22 puestos (X7); P31 · Calificación de oportunidad; Prospección (y 69 más)

### 7 · docs/atlas · Guia de Arranque Proyecto v1.4 Diseno Cerrado y Bibliotecario

Cohesión 0.15 · 60 nodos: Guia de Arranque Proyecto v1.4 Diseno Cerrado; Bibliotecario; Esclusa · empresa-IA, repositorio maestro; Bibliotecario / responsable de conocimiento; Atlas Evolucion v1.1 Modelo Operativo Procesos y Despliegue; Ejecucion agentes; Flujo ceo; Marco Integral Legal Ciberseguridad IA Espana UE 2026-11-16 (y 52 más)

### 8 · processes/examenes-puestos · Administración y Director financiero

Cohesión 0.08 · 57 nodos: Administración; Director financiero; Contabilidad y facturación; P29 · Gestión de costes y capacidad; Especialista en contabilidad y facturación; D-047 · Umbrales iniciales para todas las métricas de los puestos; Forma jurídica: trámites, orden, responsables y preguntas al gestor; Director financiero (CFO) (y 49 más)

### 9 · processes/examenes-puestos · Experto en asesorías y despachos y Experto en industria

Cohesión 0.12 · 55 nodos: Experto en asesorías y despachos; Experto en industria; Experto en sanidad privada; Experto en logística; Coordinación sectorial · Seguros; Experto en sanidad privada; Experto en industria manufacturera; Guía de descubrimiento: no conformidades en Metalúrgica Ejemplo, S.A. (y 47 más)

### 10 · precedents/oficina · Propuesta de proceso de referencia: siniestros en corredurías y Conversaciones con Coordinación sectorial · Seguros

Cohesión 0.18 · 53 nodos: Propuesta de proceso de referencia: siniestros en corredurías; Conversaciones con Coordinación sectorial · Seguros; Conversaciones con Arquitecto de procesos; Guion de validación semanal: apertura de siniestros; Memoria de la oficina; Línea base y fichas de métricas · Atalaya; CCS · Consorcio de Compensación de Seguros: riesgos extraordinarios; AS-IS de apertura de siniestros · Atalaya (y 45 más)

### 11 · processes/examenes-puestos · Backend y Plataforma y operaciones

Cohesión 0.09 · 45 nodos: Backend; Plataforma y operaciones; Arquitecto técnico; Ingeniero de plataforma y operaciones (DevOps/SRE); Seguridad; Expedientes de siniestro abiertos: tabla, migración, endpoint y pruebas; Expedientes de siniestro abiertos: tabla, migración, endpoint y pruebas; Plan de copias y restauración · base de datos del piloto (y 37 más)

### 12 · processes/examenes-puestos · Acta de protección de la IA y examen de 50 casos y Conversaciones con IA y evaluación

Cohesión 0.12 · 42 nodos: L2 (puerta técnica); Acta de protección de la IA y examen de 50 casos; Conversaciones con IA y evaluación; Proveedores; Reunión: IA y evaluación y Seguridad; Conversaciones con CEO digital; Conversaciones con Registro de decisiones; D-012 · Las propuestas de cambios de Claude se aceptan solas (y 34 más)

### 13 · processes/examenes-puestos · Legal y privacidad y Responsable de cumplimiento normativo

Cohesión 0.15 · 32 nodos: Legal y privacidad; Responsable de cumplimiento normativo; Especialista legal y privacidad; ¿Es de alto riesgo el sistema de apertura de siniestros? · Correduría Ejemplo, S.L.; Encargo de tratamiento con Clínicas Arroval: borrador, obligaciones y preguntas; Cumplimiento normativo; Contrato de encargo del tratamiento (art. 28 RGPD) · BORRADOR PARA ABOGADO; Clínicas Arroval: borrador del encargo de tratamiento para el asistente de citas (y 24 más)

### 14 · processes/examenes-puestos · Experto en servicios financieros y Cumbral Gestión: propuesta de asistente para revisar expedientes de alta

Cohesión 0.22 · 31 nodos: Experto en servicios financieros; Cumbral Gestión: propuesta de asistente para revisar expedientes de alta; Propuesta para Cumbral Gestión · borrador para el socio; Claves del sector y encaje DORA: Gestora Ejemplo, SGIIC (datos inventados); Cuestionario de proveedor TIC de «Entidad de Pago Ejemplo»: borrador de respuestas; Cuestionario de proveedor TIC de «Entidad de Pago Ejemplo»: borrador de respuestas; Fintech Ejemplo: paso de decisión de préstamos y encaje DORA; Claves del sector: Gestora Ejemplo, SGIIC (inventada). Revisión documental de altas de partícipes (y 23 más)

### 15 · processes/examenes-puestos · Diseño y experiencia y Diseñador de producto y experiencia (UX)

Cohesión 0.16 · 24 nodos: Diseño y experiencia; Diseñador de producto y experiencia (UX); Flujo y pantallas: revisar el parte prellenado y decidir si se envía a la aseguradora; Revisión y envío del parte prellenado: flujo y pantallas (borrador para la demo); Panel de aprobación de partes: propuesta para aprobar más rápido sin que se envíe nada solo; Copia de la historia clínica: circuito y acuse de recibo; Panel de aprobación · respuesta al encargo de envío automático y aviso de excepciones; Proceso nuevo (TO-BE): «comprobar plazo y póliza» y «enviar el parte a la aseguradora» (y 16 más)

### 16 · processes/catalog · Arquitecto de procesos y Arquitecto de procesos

Cohesión 0.25 · 23 nodos: Arquitecto de procesos; Arquitecto de procesos; P33 · Diseño y validación TO-BE; G1 (puerta de cliente); INT-ATLAS · Atlas Evolución v1.1 · modelo operativo, procesos y despliegue; P32 · Descubrimiento de procesos; G2 (puerta de cliente); P37 · Medición de rendimiento y valor (y 15 más)

### 17 · knowledge/ingenieria · Esclusa · empresa-IA y CEO digital

Cohesión 0.44 · 22 nodos: Esclusa · empresa-IA; CEO digital; CEO digital; Data Engineer; Biblioteca de precedentes; Cloud Security Architect; FP&A Analyst; Incident Responder (y 14 más)

### 18 · processes/examenes-puestos · Integraciones y Conector del portal de la aseguradora: respuesta al encargo

Cohesión 0.29 · 22 nodos: Integraciones; L3 (puerta técnica); Conector del portal de la aseguradora: respuesta al encargo; Ficha de integración · Buzón de siniestros (Microsoft 365) · borrador; Integraciones (int) · Respuesta al encargo: credencial del portal y envío directo de partes; Propuesta · Parte en el portal de una aseguradora sin API; Ficha de integración: buzón de siniestros (Microsoft 365), solo lectura; Suministros Valdecorza: plan para conectar el lector de pedidos con su ERP (y 14 más)

### 19 · processes/examenes-puestos · IA y evaluación y Datos de prueba

Cohesión 0.16 · 19 nodos: IA y evaluación; Datos de prueba; D-036 · Las versiones de las instrucciones de cada agente se guardan en un historial de solo añadir en el repositorio; Datos de prueba (dat) · Respuesta al encargo sobre los 5 casos de reserva fallados; Casos inventados · Riesgo extraordinario (posible vía Consorcio); Informe de evaluación: instrucciones de extracción del parte, versión nueva frente a la anterior; Clasificación de mensajes de siniestros: ¿cambiamos al modelo barato?; Respuesta al encargo: demasiados casos «a persona» en la demo (y 11 más)

### 20 · processes/examenes-puestos · Propuesta para Distribuciones Almofre: borrador para Juan y Propuesta para Distribuciones Almofre · borrador para Juan

Cohesión 0.24 · 13 nodos: Propuesta para Distribuciones Almofre: borrador para Juan; Propuesta para Distribuciones Almofre · borrador para Juan; Propuesta para Gestoría Valdemora; Propuesta para Gestoría Valdemora; Propuesta para Distribuciones Almofre: preparar los pedidos por correo sin teclearlos desde cero; Propuesta para Gestoría Valdemora; Tres distribuidoras: orden y correo para Almazor; Tres distribuidoras: orden de interés y correo a Almazor (y 5 más)

### 21 · negocio/_texto · Estudios y Negocio: finanzas y comercial

Cohesión 0.29 · 12 nodos: Estudios; Negocio: finanzas y comercial; Estudio de prospectos: automatización para pymes (Álvaro, noviembre de 2026); Mercado; Comercial; Texto generado; Primeros pasos de Álvaro; hoja-taller.pdf (y 4 más)

### 22 · processes/examenes-puestos · Bodega Altorriego: calendario, primera factura y correo y Bodega Altorriego: calendario de cobros, factura A-2027-001 y correo

Cohesión 0.38 · 7 nodos: Bodega Altorriego: calendario, primera factura y correo; Bodega Altorriego: calendario de cobros, factura A-2027-001 y correo; Cobro a Bodega Altorriego: calendario, primera factura y correo; Tarjetas de empresa: papeles para el banco; Tarjetas de empresa: papeles para el banco; Cambio de domicilio social: hoja para decidir esta semana; Domicilio social: ¿nos quedamos o nos vamos?

### 23 · processes/examenes-puestos · Diagnóstico de Correduría Ejemplo (inventada): no doy el visto bueno ni lo envío y Veredicto de Calidad · Resumen AS-IS, Correduría Ejemplo Sur (caso inventado)

Cohesión 0.73 · 6 nodos: Diagnóstico de Correduría Ejemplo (inventada): no doy el visto bueno ni lo envío; Veredicto de Calidad · Resumen AS-IS, Correduría Ejemplo Sur (caso inventado); C1-A; Veredicto de revisión: resumen del informe AS-IS de Correduría Ejemplo Sur (inventada); Veredicto de Calidad: diagnóstico para Correduría Ejemplo (inventada), ronda 3 de 4; Diagnóstico de Correduría Ejemplo (inventada): respuesta de Calidad a Álvaro

### 24 · processes/examenes-puestos · Foro Carga Norte: demo, anuncio y previsión y Foro Carga Norte: demo, anuncio y números

Cohesión 0.53 · 6 nodos: Foro Carga Norte: demo, anuncio y previsión; Foro Carga Norte: demo, anuncio y números; Foro Carga Norte: demo, anuncio y números; Revisión trimestral de Transportes Ledesma; Revisión trimestral de Transportes Ledesma: borrador para Juan; Revisión trimestral de Transportes Ledesma

### 25 · processes/examenes-puestos · Entrega del Bibliotecario · Condiciones generales «Hogar Plus» (inventadas) y Ficha y entrada en la wiki: Condiciones generales «Hogar Plus» (Aseguradora Ficticia del Norte)

Cohesión 0.4 · 5 nodos: Entrega del Bibliotecario · Condiciones generales «Hogar Plus» (inventadas); Ficha y entrada en la wiki: Condiciones generales «Hogar Plus» (Aseguradora Ficticia del Norte); Protocolo: guardar el conocimiento; Título; <título>

### 26 · processes/examenes-puestos · Gestoría Cantil: control de notificaciones electrónicas y Gestoría Cantil: control de notificaciones electrónicas

Cohesión 0.33 · 4 nodos: Gestoría Cantil: control de notificaciones electrónicas; Gestoría Cantil: control de notificaciones electrónicas; Tresvalles: extras sin cobrar en marzo y cómo detectarlos; Tresvalles: extras sin cobrar en marzo de 2027 y cómo detectarlos

### 27 · processes/examenes-puestos · Academias Brañal: correo a Nuria y guion de la sesión del 14 y Academias Brañal: correo a Nuria y guion del 14 de octubre

Cohesión 1.0 · 3 nodos: Academias Brañal: correo a Nuria y guion de la sesión del 14; Academias Brañal: correo a Nuria y guion del 14 de octubre; Academias Brañal: correo a Nuria y guion de la sesión del 14

### 28 · processes/examenes-puestos · Clínicas Tresolmos: propuesta en una página (borrador) y Propuesta a Clínicas Tresolmos en una página

Cohesión 1.0 · 3 nodos: Clínicas Tresolmos: propuesta en una página (borrador); Propuesta a Clínicas Tresolmos en una página; Propuesta para Clínicas Tresolmos: que ninguna llamada se quede sin respuesta

### 29 · processes/examenes-puestos · Piloto de IA en partes de daños por agua y Nota para el socio (no va al comité)

Cohesión 1.0 · 3 nodos: Piloto de IA en partes de daños por agua; Nota para el socio (no va al comité); Piloto de IA en partes de daños de agua

### 30 · processes/examenes-puestos · Revisión de conflictos de interés: Despacho Almenara y Revisión de conflictos de interés antes de aceptar un asunto

Cohesión 1.0 · 2 nodos: Revisión de conflictos de interés: Despacho Almenara; Revisión de conflictos de interés antes de aceptar un asunto

### 31 · processes/examenes-puestos · Conservas Valdearce: cámara para detectar tarros mal cerrados y Nota sobre la cámara de tarros · Conservas Valdearce

Cohesión 1.0 · 2 nodos: Conservas Valdearce: cámara para detectar tarros mal cerrados; Nota sobre la cámara de tarros · Conservas Valdearce

### 32 · processes/examenes-puestos · Taquillas Verdolaz: no le propongamos la IA de soldadura y Taquillas Verdolaz: ¿IA para soldadura?

Cohesión 1.0 · 2 nodos: Taquillas Verdolaz: no le propongamos la IA de soldadura; Taquillas Verdolaz: ¿IA para soldadura?

### 33 · processes/examenes-puestos · Embalajes Cuadrelo: paradas del paletizador y Embalajes Cuadrelo: prueba con cámara en el paletizador

Cohesión 1.0 · 2 nodos: Embalajes Cuadrelo: paradas del paletizador; Embalajes Cuadrelo: prueba con cámara en el paletizador

### 34 · processes/examenes-puestos · Liquidación de la gestoría por los gastos de constitución y Liquidación de la gestoría: revisión y respuesta

Cohesión 1.0 · 2 nodos: Liquidación de la gestoría por los gastos de constitución; Liquidación de la gestoría: revisión y respuesta

## Huecos

- **Documentos sin ninguna relación** (2): `precedents/projects/2026-11-oficina-de-agentes.md`; `precedents/solutions/busqueda-texto-cerebro.md`
- **Decisiones que no cita ninguna sección** (1): D-008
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
  - `docs/34-fase1-informe.md` → `docs/informes/semanas/README.md`
  - `docs/34-fase1-informe.md` → `governance/README.md`
  - `docs/34-fase1-informe.md` → `governance/legal/borradores/README.md`
  - `docs/34-fase1-informe.md` → `governance/socios/README.md`

## Preguntas sugeridas

_Preguntas que este grafo ayuda a responder o que conviene decidir:_

- **¿Por qué «Registro de fuentes» conecta la comunidad 3 con las comunidades 0, 1, 2, 4?**
  _Intermediación alta (0.047): es un puente entre temas._
- **¿Por qué «Trabajo nocturno de Claude» conecta la comunidad 2 con las comunidades 0, 1, 3, 4?**
  _Intermediación alta (0.041): es un puente entre temas._
- **¿Por qué «L2 (puerta técnica)» conecta la comunidad 12 con las comunidades 0, 1, 2, 3?**
  _Intermediación alta (0.038): es un puente entre temas._
- **¿Se aprueba D-024 · Paquete de dominio de seguros con un archivo máquina como fuente de las reglas? Sigue en propuesta y la citan 25 secciones.**
  _Una decisión en propuesta que ya sostiene mucho contenido._
- **¿Se aprueba D-023 · Base de datos real: PostgreSQL con RLS, auditoría inmutable y conocimiento con citas? Sigue en propuesta y la citan 17 secciones.**
  _Una decisión en propuesta que ya sostiene mucho contenido._
- **¿Se aprueba D-022 · Trabajo nocturno de Claude con plan diario e informe de la mañana? Sigue en propuesta y la citan 8 secciones.**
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
