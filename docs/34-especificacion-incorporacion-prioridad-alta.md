# Fase 2 — incorporación de capacidades de prioridad alta

**Estado:** especificación funcional revisada contra la arquitectura vigente de `main`.  
**Rama:** `work/phase-2-priority-high` (creada desde `main`, no desde la rama divergida de la PR #23).  
**Fecha:** 04/12/2026.  
**Alcance:** diez perfiles de prioridad alta de Agency Agents.

## 1. Decisión de arquitectura

No se crearán automáticamente diez puestos nuevos en la oficina. La arquitectura vigente de Varios establece en D-002 que los especialistas son **capacidades activables por encargo**, no agentes permanentes. El catálogo de oficina (`tools/org_data/agentes.py`) define los puestos; el catálogo de especialistas (`tools/org_data/especialistas.py`) contiene profundidad técnica, procesos, herramientas, permisos, aprobaciones, fuentes y procedimientos.

Por tanto, la incorporación correcta de esta fase es añadir o ampliar **diez fichas de especialidad/capacidad** y asignarlas a puestos existentes. Solo se propondrá un puesto nuevo si la evidencia demuestra una carga recurrente, responsabilidad no cubierta y propietario operativo. Esto evita inflar la oficina, duplicar autoridades y contradecir D-002.

La fase no amplía los permisos del sistema. Los especialistas preparan análisis y propuestas; no ejecutan acciones privilegiadas ni aprueban su propio trabajo. D-006 sigue limitando el CEO al proceso definido en esa decisión. D-026 continúa siendo una propuesta y no se modifica ni se convierte en decisión.

## 2. Contratos funcionales

### 2.1 Product Manager — `product-manager`
- **Departamento:** Procesos.
- **Puestos que lo cubren:** `arquitecto-procesos`, `decisiones-seguimiento`, `metricas`.
- **Misión:** transformar necesidades y evidencia de usuarios en decisiones de producto priorizadas y trazables.
- **Responsabilidades:** discovery; definición del problema y usuario; hipótesis y resultados; PRD; criterios de aceptación; priorización por valor, riesgo, esfuerzo y dependencias; roadmap propuesto.
- **Frontera:** Arquitecto de procesos mantiene el diseño AS-IS/TO-BE; PMO mantiene seguimiento y plan; los socios deciden alcance, precio y compromisos externos.
- **Entregables:** brief de oportunidad, PRD, backlog priorizado, roadmap propuesto, registro de hipótesis y decisiones.
- **Habilidades reutilizables:** `plan-con-criterio`, `mapeo-as-is`, `diseno-to-be`, `revision-valor`, `criterio-aceptacion`.
- **Métricas:** iniciativas con problema, usuario, métrica y criterio de aceptación definidos antes de construir; prioridades con evidencia y trade-offs documentados.
- **Límites:** no compromete fechas ni publica roadmap; toda cifra lleva fuente o etiqueta de hipótesis.

### 2.2 UX Researcher — `ux-researcher`
- **Departamento:** Procesos.
- **Puestos que lo cubren:** `diseno-experiencia`, `director-comercial`.
- **Misión:** reducir incertidumbre sobre necesidades y comportamientos mediante investigación ética y evidencia reproducible.
- **Responsabilidades:** preguntas de investigación; plan y muestra; protocolo; guiones; pruebas de usabilidad; síntesis; sesgos, limitaciones y nivel de confianza.
- **Frontera:** UX diseña interacción; Comercial valida oportunidad y realiza conversaciones comerciales. UX Research aporta método y calidad de evidencia.
- **Entregables:** plan de estudio, protocolo, guion, síntesis anonimizada, hallazgos y recomendaciones.
- **Habilidades reutilizables:** `entrevista-descubrimiento`, `sintesis-entrevistas`, `prueba-usabilidad`, `flujo-pantallas`, `hecho-hipotesis-propuesta`.
- **Métricas:** hallazgos accionables trazables; problemas críticos detectados antes de construir; éxito de tareas con muestra y protocolo documentados.
- **Límites:** no recluta, contacta ni graba participantes sin autorización, consentimiento y revisión de privacidad; minimiza y anonimiza datos.

### 2.3 Data Engineer — `data-engineer`
- **Departamento:** Ingeniería.
- **Puestos que lo cubren:** `arquitecto-tecnico`, `backend`, `datos-ia`.
- **Misión:** diseñar flujos de datos fiables, seguros, observables y reproducibles para casos de uso aprobados.
- **Responsabilidades:** perfilado de fuentes; contratos y esquemas; ingestión y transformación; calidad, linaje, idempotencia, reconciliación, retención y recuperación.
- **Frontera:** Backend conserva propiedad de persistencia/API; Arquitectura técnica decide patrones; Datos/IA conserva gobierno de datos para IA.
- **Entregables:** diseño de pipeline, contratos, reglas de calidad, mapa de linaje, pruebas y runbook.
- **Habilidades reutilizables:** `modelo-datos`, `ficha-integracion`, `observabilidad`, `pruebas`, `copias-restauracion`.
- **Métricas:** frescura, completitud, duplicados, rechazos, reconciliación y fallos, todos con fórmula, fuente y periodo.
- **Límites:** no introduce tecnologías ni servicios nuevos sin decisión; no mueve datos reales a pruebas; tenant y permisos se aplican en servidor.

### 2.4 Knowledge Graph Engineer — `knowledge-graph-engineer`
- **Departamento:** Ingeniería.
- **Puestos que lo cubren:** `bibliotecario`, `datos-ia`, `backend`.
- **Misión:** modelar relaciones, entidades y procedencia para mejorar recuperación y consulta cuando un grafo aporte valor demostrado.
- **Responsabilidades:** ontología; esquema; resolución de entidades; relaciones temporales; procedencia; consultas; evaluación de precisión, cobertura y frescura.
- **Frontera:** Bibliotecario es dueño de curación y calidad editorial; Backend de persistencia; Datos/IA de evaluación de recuperación. Esta capacidad diseña la representación relacional.
- **Entregables:** modelo de entidades/relaciones, diccionario, reglas de resolución, consultas de referencia, benchmark y estrategia de actualización.
- **Habilidades reutilizables:** `ficha-conocimiento`, `contraste-fuentes`, `citar-cerebro`, `modelo-datos`.
- **Métricas:** precisión/recall en consultas etiquetadas; duplicados; relaciones sin procedencia; frescura.
- **Límites:** hereda ACL de las fuentes; no amplía acceso por inferencias. No introduce Neo4j u otro motor sin benchmark y decisión.

### 2.5 Test Automation Engineer — `test-automation-engineer`
- **Departamento:** Seguridad, privacidad, legal y calidad.
- **Puestos que lo cubren:** `calidad-riesgos`, `arquitecto-tecnico`, `plataforma-operaciones`.
- **Misión:** convertir requisitos y riesgos en pruebas automatizadas estables y evidencia reproducible.
- **Responsabilidades:** estrategia por capas; pruebas de contrato, API, interfaz y permisos; fixtures aisladas; pruebas negativas; diagnóstico de flaky tests; informes.
- **Frontera:** Calidad define aceptación y revisa; Arquitectura técnica define estándares; Plataforma mantiene CI. Este especialista automatiza cobertura y evidencia.
- **Entregables:** plan de pruebas, casos, fixtures, resultados, defectos reproducibles y matriz requisito-prueba.
- **Habilidades reutilizables:** `pruebas`, `criterio-aceptacion`, `revision-entregable`, `integracion-continua`.
- **Métricas:** requisitos críticos cubiertos, defectos escapados, flaky rate, tiempo de diagnóstico y pruebas bloqueantes superadas.
- **Límites:** nunca desactiva pruebas para forzar CI verde; no hace merge ni aprueba su propia entrega; usa entornos y datos sintéticos autorizados.

### 2.6 Performance Benchmarker — `performance-benchmarker`
- **Departamento:** Ingeniería.
- **Puestos que lo cubren:** `plataforma-operaciones`, `metricas`, `backend`.
- **Misión:** medir rendimiento y capacidad con pruebas reproducibles e identificar cuellos de botella y compromisos coste/rendimiento.
- **Responsabilidades:** hipótesis y carga; baseline; pruebas de carga/estrés; control de entorno; análisis de percentiles, throughput, errores y recursos; recomendaciones.
- **Frontera:** Plataforma opera y observa; Métricas define indicadores de negocio; Backend corrige componentes. El benchmarker diseña y analiza mediciones técnicas.
- **Entregables:** plan de benchmark, scripts, datos brutos, metodología, resultados y recomendaciones.
- **Habilidades reutilizables:** `observabilidad`, `ficha-metrica`, `linea-base`, `pruebas`.
- **Métricas:** p50/p95/p99, throughput, tasa de error, consumo y coste por operación bajo carga definida.
- **Límites:** pruebas solo en entorno aislado y con autorización; límites de tasa, parada automática y sin pruebas destructivas contra producción.

### 2.7 Threat Intelligence Analyst — `threat-intelligence-analyst`
- **Departamento:** Seguridad, privacidad, legal y calidad.
- **Puestos que lo cubren:** `ciberseguridad`.
- **Misión:** producir inteligencia de amenazas contextualizada, trazable y accionable para priorizar riesgos defensivos.
- **Responsabilidades:** requisitos de inteligencia; fuentes públicas/contratadas autorizadas; normalización de indicadores y TTP; mapeo ATT&CK cuando proceda; confianza, vigencia, relevancia y falsos positivos.
- **Frontera:** Ciberseguridad mantiene el modelo de amenazas del producto y decide controles; Threat Intelligence aporta contexto externo y evolución de amenazas.
- **Entregables:** informe con fuentes y fechas, confianza, contexto, TTP/IOC, limitaciones y acciones defensivas propuestas.
- **Habilidades reutilizables:** `modelo-amenazas`, `contraste-fuentes`, `ficha-conocimiento`, `hecho-hipotesis-propuesta`.
- **Métricas:** hallazgos con fuente primaria y fecha; falsos positivos revisados; frescura; recomendaciones aceptadas tras validación.
- **Límites:** no atribuye actores sin evidencia, no accede a fuentes restringidas, no ejecuta malware ni bloquea indicadores automáticamente; respeta TLP/clasificación.

### 2.8 Incident Responder — `incident-responder`
- **Departamento:** Seguridad, privacidad, legal y calidad.
- **Puestos que lo cubren:** `ciberseguridad`, `plataforma-operaciones`, `legal-privacidad`.
- **Misión:** apoyar triage y coordinación documentada de incidentes preservando evidencia y escalando decisiones sensibles.
- **Responsabilidades:** hechos y cronología; severidad provisional; contención recomendada; checklist de evidencias; cadena de custodia; coordinación; postmortem.
- **Frontera:** Ciberseguridad lidera análisis técnico; Plataforma recuperación; Legal/Privacidad evalúa notificaciones y obligaciones. Incident Response coordina el playbook y evidencia.
- **Entregables:** ficha, cronología, hipótesis/confianza, plan de contención propuesto, registro de evidencias y postmortem.
- **Habilidades reutilizables:** `runbook-incidente`, `observabilidad`, `copias-restauracion`, `modelo-amenazas`.
- **Métricas:** tiempo a triage, integridad de cronología/evidencias, acciones con aprobador y cierre de acciones correctivas.
- **Límites:** no aísla sistemas, revoca cuentas, borra archivos, notifica clientes/autoridades ni restaura producción sin autorización explícita.

### 2.9 Cloud Security Architect — `cloud-security-architect`
- **Departamento:** Ingeniería.
- **Puestos que lo cubren:** `arquitecto-tecnico`, `ciberseguridad`, `plataforma-operaciones`.
- **Misión:** diseñar arquitecturas cloud seguras y revisables ajustadas al proveedor y servicios realmente aprobados.
- **Responsabilidades:** límites de confianza; IAM mínimo privilegio; logging; cifrado; segmentación; secretos; IaC; amenazas y pruebas de controles.
- **Frontera:** Arquitectura técnica diseña solución; Ciberseguridad es dueña del riesgo; Plataforma opera. Cloud Security aporta diseño y revisión especializada.
- **Entregables:** arquitectura objetivo, modelo de amenazas, matriz de controles, revisión IaC, decisiones y plan de validación.
- **Habilidades reutilizables:** `modelo-amenazas`, `modelo-datos`, `ficha-integracion`, `observabilidad`, `copias-restauracion`.
- **Métricas:** controles críticos trazados a pruebas; hallazgos por severidad; excepciones con dueño y caducidad.
- **Límites:** no presupone AWS/Azure/GCP/Kubernetes; no crea cuentas ni cambia IAM, redes o producción; no declara cumplimiento sin evidencias.

### 2.10 FP&A Analyst — `fpa-analyst`
- **Departamento:** Administración y finanzas.
- **Puestos que lo cubren:** `direccion-financiera`, `financiero`, `costes-proveedores`.
- **Misión:** preparar análisis financieros prospectivos y explicaciones de desviaciones a partir de datos conciliados y supuestos explícitos.
- **Responsabilidades:** consolidación autorizada; forecast y escenarios; análisis de variaciones; drivers; sensibilidad; supuestos y riesgos.
- **Frontera:** Dirección Financiera conserva propiedad del modelo, presupuesto y recomendaciones a socios; FP&A prepara análisis y escenarios.
- **Entregables:** forecast, análisis de desviaciones, escenarios, sensibilidad y lista de supuestos pendientes.
- **Habilidades reutilizables:** `coste-unitario`, `margen-proyecto`, `business-case`, `linea-base`, `prevision-tesoreria`.
- **Métricas:** desviación forecast-real por línea; supuestos con fuente/propietario; tiempo de preparación.
- **Límites:** acceso financiero segregado; no aprueba presupuesto, pagos, financiación, precios ni contrataciones; no sustituye al gestor ni al CFO.

## 3. Contrato operativo común

Cada encargo de una especialidad deberá incluir: identificador de tarea y tenant derivado de identidad autenticada; objetivo; entradas y fuentes autorizadas; clasificación de datos; responsable humano; resultado esperado; criterios de aceptación; herramientas permitidas; permisos mínimos y expiración; límites de coste/tiempo; condición de parada; evidencias y versión de la ficha.

El modelo no concede permisos. La puerta de herramientas debe autorizar cada operación fuera del modelo. Los fallos, denegaciones y escalados se registran sin secretos ni datos innecesarios. Las fichas permanecen en `draft` hasta revisión humana.

## 4. Habilidades

Se reutilizan primero las habilidades existentes. No se crean diez habilidades nuevas por correspondencia uno-a-uno. Solo se añadirá un método nuevo si no está cubierto, tiene pasos repetibles, entradas/salidas, propietario, controles y métrica. Las candidatas a evaluar son priorización de producto, protocolo de investigación UX, calidad de pipelines, evaluación de grafos, automatización de pruebas, benchmark reproducible, ciclo de inteligencia, triage de incidentes, revisión cloud y forecast/variaciones.

## 5. Condiciones de aceptación

1. Diez fichas nuevas o ampliadas en `tools/org_data/especialistas.py`, sin duplicar IDs ni puestos.
2. Departamentos, puestos de oficina, procesos, fuentes y rutas válidos.
3. Responsabilidades, herramientas, permisos, aprobaciones, metodología, procedimiento, escenarios, KPI, límites y lagunas definidos.
4. Cada especialidad vinculada a procesos existentes; no inventar procesos ni métricas medidas.
5. Regeneración determinista de `knowledge/`, `processes/catalog/`, `knowledge/navigation.json` y artefactos derivados mediante `tools/org_gen.py`.
6. Pruebas nuevas para integridad de las diez fichas, IDs, referencias, permisos y estado draft.
7. `python tools/org_gen.py --check`, `python tools/agentes_gen.py --check`, `python tools/brain_build.py`, Ruff y suite completa en verde.
8. Revisión de fuentes originales y licencia MIT conservando atribución donde haya adaptación sustancial.
9. Revisión independiente del diff y ausencia de cambios en `DECISIONS.md`, `CLAUDE.md` o producción.
10. No declarar las especialidades ejecutables hasta que runtime, herramientas, permisos y pruebas de ejecución existan.

## 6. Estado de implementación y aceptación

La rama `work/phase-2-priority-high` parte de `main` y mantiene intactas la PR #23 y su rama divergida. La implementación actual incorpora las diez fichas al catálogo fuente y añade pruebas de integridad, referencias y límites de permisos. Se reforzó especialmente Performance Benchmarker para exigir autorización humana previa, límites de carga, presupuesto, monitorización y parada segura.

La aceptación final no se basa en que existan diez IDs. Para cerrar la fase deben cumplirse todas estas condiciones:

1. **Catálogo:** diez fichas únicas, con los campos requeridos y sin duplicar puestos permanentes.
2. **Trazabilidad:** todos los puestos, procesos, fuentes y especialistas convocables existen en sus catálogos; las fuentes son pertinentes para la afirmación que respaldan.
3. **Operación:** cada encargo identifica objetivo, entradas autorizadas, clasificación de datos, propietario humano, resultado, aceptación, herramientas permitidas, permisos mínimos, caducidad, presupuesto, condición de parada y evidencias.
4. **Calidad:** cada salida separa hechos, inferencias, supuestos y recomendaciones; incluye método, límites, riesgos y evidencia reproducible.
5. **Seguridad:** ninguna ficha confiere permisos por sí misma. Acciones externas, financieras, legales, destructivas, cambios de producción y tratamiento de datos personales requieren aprobación humana competente.
6. **Generación:** regenerar de forma determinista las fichas, índices, navegación, fuentes y grafo; los checks deben confirmar que no hay diferencias.
7. **Pruebas:** pruebas específicas de catálogo y seguridad, Ruff, suite completa, revisión del repositorio y checks de artefactos.
8. **Revisión:** revisión independiente del diff, sin modificar D-002, D-006, D-026, `DECISIONS.md` ni `CLAUDE.md`.

**Estado real:** implementación y pruebas específicas añadidas; la fase sigue abierta mientras no se regeneren y verifiquen todos los artefactos y la CI no supere sus controles. La CI observada también presenta fallos de base en llamadas a `get_logger()` en módulos ajenos a esta fase; deben aislarse frente a `main`, no ocultarse ni atribuirse a los especialistas. No se debe declarar la Fase 2 terminada ni fusionar la PR hasta disponer de evidencias de aceptación.
