# Registro de decisiones

## D-001 — Arquitectura orientada a procesos
- Fecha: 2026-11-17
- Decisión: evolucionar desde una visión centrada en CEO/agentes hacia procesos completos, con CEO como coordinador.
- Motivo: valor en completar procesos con controles, integraciones, medición y trazabilidad.
- Impacto: Process Discovery, Process Engine, Integration Hub, Operational Intelligence y Client Deployment Management.
- Estado: aprobada (Juan, 30/12/2026, en el chat: «acepto todo»). Se valida con el primer piloto.

## D-002 — Modelo matricial
Departamentos funcionales reutilizables + especialistas sectoriales activados según contexto. Evitar un agente por combinación. Estado: diseño.

## D-003 — Obsidian como interfaz humana
Obsidian edita y navega Markdown; backend y PostgreSQL gestionan permisos, operaciones y auditoría. Estado: diseño.

## D-004 — PostgreSQL como fuente operativa
PostgreSQL para datos operativos/metadatos; Markdown + Git para conocimiento versionado no confidencial. Estado: diseño.

## D-005 — Aislamiento multi-cliente
Tenant derivado de identidad autenticada y autorización antes de recuperar datos o invocar herramientas. Estado: requisito obligatorio.

## D-006 — Primer proceso piloto
No construir primero un CEO omnisciente; descubrir, diseñar, integrar y medir un proceso real. Estado: siguiente paso recomendado.
## D-007 — Nombre provisional: Varios
- Fecha: 2026-11-17
- Decisión: el proyecto pasa a llamarse "Varios" de forma provisional. Sustituye a ExcluSa / Esclusa / Cauce.
- Motivo: decisión de los socios.
- Impacto: web `site/`, documentos nuevos y la habilidad de marca anterior (hay que adaptarla o retirarla). Identidad visual: burdeos, turquesa y champán; tipografía Instrument Sans.
- Estado: provisional. **Sustituida por D-059 el 23/12/2026.**

## D-008 — Repositorio como memoria oficial y web visual
- Fecha: 2026-11-17
- Decisión: este repositorio es la única fuente de verdad. Se añade `site/` (web visual con simulación), `CLAUDE.md` y `claude/instrucciones-proyecto.md` para dar contexto a una cuenta nueva de Claude.
- Motivo: tener una base de contexto antes de crear la cuenta de Claude del proyecto.
- Estado: aprobada.

## D-009 — Unificación de puertas y estados
- Fecha: 2026-11-17
- Decisión: G0–G6 son las puertas de cliente (una por fase D0–D6, según Atlas Evolución v1.1). Las puertas de lanzamiento de la Guía v1.4 pasan a llamarse L0–L4. Los estados se separan por objeto (encargo, tarea, instancia, definición, conector, despliegue, conocimiento, capacidad).
- Motivo: había tres juegos de puertas con el mismo nombre y listas de estados mezcladas.
- Impacto: `docs/08`, `docs/13`, web (Método, Procesos).
- Estado: aprobada como corrección documental; confirmar entre socios.

## D-010 — Diagramas como código
- Fecha: 2026-11-17
- Decisión: los diagramas viven como Mermaid en `tools/atlas_data.py`, que genera a la vez la web (`site/js/atlas-data.js`) y `docs/atlas/`. Las imágenes de los Word quedan solo como histórico en `archive/originales/`.
- Motivo: los PNG tenían errores y no se podían corregir ni versionar. GitHub dibuja Mermaid directamente.
- Uso: `python3 tools/gen.py site/js/atlas-data.js docs/atlas`
- Estado: aprobada.

## D-011 — Construir primero, clientes desde el 15/02/2027
- Fecha: 2026-11-17
- Decisión: hasta el 12/02/2027 se construye el sistema siguiendo el orden de la Guía v1.4 (§16), con un proceso de referencia y datos inventados. Los clientes empiezan el 15/02/2027.
- Motivo: decisión de los socios. Sustituye al plan anterior, que priorizaba entrevistas comerciales.
- Riesgo aceptado: construir algo que nadie pague. Mitigación: una conversación de validación por semana desde S2, sin vender.
- Impacto: `docs/10-plan-12-semanas.md`, `site/planning.html`.
- Estado: aprobada.

## D-012 — Las propuestas de cambios de Claude se aceptan solas
- Fecha: 2026-11-17
- Decisión: cuando Claude termina un trabajo en el repositorio, abre la propuesta de cambios (pull request) y la acepta él mismo en cuanto no tiene conflictos ni pruebas fallidas. La propuesta queda como registro de qué cambió y por qué.
- Motivo: decisión de los socios; revisar cada propuesta a mano frenaba el trabajo.
- Excepciones (se quedan esperando a un socio): marcar como aprobada una decisión de DECISIONS.md, cambiar CLAUDE.md, cambios en documentos legales (`governance/`, Marco legal) y cualquier cambio con datos reales de clientes o secretos, que además está prohibido.
- Riesgo aceptado: un error llega a la versión principal sin que nadie lo lea antes. Mitigación: cada cambio es una propuesta separada y se puede deshacer; Claude resume en el chat lo que ha aceptado.
- Estado: aprobada.

## D-013 — Conocimiento y catálogo de procesos generados desde datos
- Fecha: 2026-11-17
- Decisión: las fichas de especialistas (`knowledge/<departamento>/`), el índice de navegación, el registro de fuentes y las fichas P01–P38 se generan con `python3 tools/org_gen.py` desde `tools/org_data/`. No se editan a mano; `--check` falla si están desactualizadas.
- Motivo: 25 fichas, 38 procesos y 40 fuentes a mano se contradicen enseguida. Es el mismo patrón que D-010 para los diagramas.
- Riesgo: editar Python para cambiar un texto es menos cómodo. Mitigación: los textos libres (metodologías, plantillas, precedentes) siguen siendo Markdown normal.
- Estado: aprobada (Juan, 30/12/2026, en el chat: «acepto todo»).

## D-014 — Adelantar un prototipo mínimo del motor de procesos
- Fecha: 2026-11-17
- Decisión: `src/varios/procesos/` contiene ya un motor en memoria (estados, transiciones, aprobación humana, QA, reintentos, idempotencia y validación de definiciones) con pruebas en `tests/`. Solo Python estándar, pytest y Ruff, que ya están en el stack. Sin FastAPI, PostgreSQL ni persistencia todavía.
- Motivo: fijar en código y pruebas las reglas que hoy solo están en documentos (nadie se aprueba a sí mismo, el tenant sale de la identidad, la IA no cambia estados). Las semanas 1–5 del plan lo sustituirán por la versión persistente.
- Riesgo: parecer más avanzado de lo que está. No es el piloto: no hay base de datos, ni API, ni aislamiento real entre clientes.
- Estado: aprobada (Juan, 30/12/2026, en el chat: «acepto todo»).

## D-015 — Entregables en archivos reales, memoria y Google Drive en la oficina de agentes
- Fecha: 2026-11-17
- Decisión:
  - La oficina de agentes genera entregables en `.pptx`, `.xlsx`, `.docx` y diagramas de proceso, con una única plantilla de marca de Varios.
  - Guarda una memoria de encargos, lecciones, correcciones y decisiones que se consulta antes de cada encargo.
  - Puede leer (no escribir) carpetas de Google Drive con el conector del usuario.
  - Para generar y leer archivos usa cinco librerías de navegador sin modificar en `oficina/vendor/`: PptxGenJS, ExcelJS y docx (MIT), JSZip (MIT) y PDF.js (Apache-2.0). Se cargan solo cuando hacen falta.
- Motivo: los socios necesitan entregables utilizables, no solo texto, y que lo hecho sirva para lo siguiente. Las librerías son estándar, se ejecutan en local y no envían datos a terceros.
- Alcance: solo la oficina (artifact). No forman parte del stack del piloto (Python, FastAPI…); si el piloto necesita generar archivos, se decidirá aparte.
- Riesgo: un formato mal generado o una memoria con lecciones equivocadas. Mitigación: todo sale como borrador; los entregables tienen versiones y las entradas de memoria se pueden borrar. Drive solo lee y pide permiso la primera vez.
- Estado: aprobada (Juan, 30/12/2026, en el chat: «acepto todo»).

## D-016 — Vista 3D de la oficina de agentes con Three.js
- Fecha: 2026-11-17
- Decisión:
  - La oficina de agentes tiene una vista 3D (botón 3D/2D) hecha sobre `oficina/office.js`, la escena de referencia que aportó Juan, sin reescribirla.
  - Usa Three.js r170 sin modificar en `oficina/vendor/three/` (MIT), solo los módulos que necesita. Se carga únicamente al abrir la vista 3D; si el navegador no tiene WebGL 2, queda el plano 2D.
  - Los agentes caminan entre mesas cuando hablan entre ellos de verdad (CEO que asigna, consulta al experto de sector, entrega a Calidad, piezas al jefe, reuniones). Las conversaciones muestran las líneas reales del trabajo. El botón «Simular conversación» es un ensayo marcado como simulación, sin datos reales.
- Motivo: los socios quieren ver la oficina como una oficina real: quién trabaja, quién espera su OK y quién habla con quién, sin que los textos tapen el plano.
- Alcance: solo la oficina (artifact). No forma parte del stack del piloto.
- Riesgo: rendimiento en equipos sin GPU y 0,8 MB más de librería. Mitigación: calidad adaptativa (sin oclusión ambiental y sombras más ligeras si baja de 45 FPS), carga bajo demanda y vuelta al 2D.
- Estado: aprobada (Juan, 30/12/2026, en el chat: «acepto todo»).

## D-017 — La oficina se vuelca cada noche a GitHub y las automatizaciones van por GitHub Actions
- Fecha: 2026-11-17
- Decisión:
  - Cada noche, una tarea programada de Claude lee de la base de datos de la oficina solo lo nuevo (encargos, resultados, conversaciones entre agentes, chats con los socios, memoria, reglas, habilidades, proyectos y decisiones propuestas) y lo vuelca al repositorio con `tools/registro_oficina.py`: copia fiel en `oficina/registro/datos/` y versión legible en `precedents/oficina/`, que entra en el cerebro. Abre una propuesta de cambios y la acepta según D-012. Después publica el cerebro nuevo en la oficina. Instrucciones: `oficina/registro/VOLCADO.md`.
  - Lo que no necesita IA lo hace GitHub Actions: comprobaciones en cada cambio (`ci.yml`), regenerar el cerebro y las fichas cuando cambian documentos (`regenerar.yml`) y los avisos de cada lunes como issue (`avisos.yml`, con `tools/avisos.py`).
  - Las fichas de los 28 agentes y sus 45 habilidades se generan desde `tools/org_data/agentes.py` y `habilidades.py` (`tools/agentes_gen.py`) y la oficina las carga de `oficina/agentes.json`.
- Motivo: los socios quieren que lo que se habla y se hace en la oficina mejore el cerebro sin copiarlo a mano, y gastando los mínimos tokens. La oficina no puede escribir en GitHub por sí misma (no hay conector y no debe guardar credenciales).
- Alternativas descartadas: un token de GitHub dentro de la oficina (secreto expuesto en el navegador); exportar a mano un paquete cada día (se olvida).
- Privacidad: no se vuelca el texto de los documentos subidos, ni los proyectos marcados como confidenciales, ni nada que parezca un secreto. Antes de L2, con clientes reales, hay que revisar este volcado con Legal: el repositorio no es lugar para datos de clientes.
- Riesgo: un volcado con datos que no debían subir. Mitigación: filtros en el script, aceptación con revisión según D-012 y escáner de secretos en `check_repo.py`.
- Estado: aprobada (Juan, 30/12/2026, en el chat: «acepto todo»).

## D-018 — El cerebro pasa a ser un grafo de conocimiento con relaciones explicadas
- Fecha: 2026-11-17
- Decisión:
  - `tools/brain_build.py` añade al cerebro un grafo (`tools/grafo.py`) con nodos tipados (documentos, secciones, decisiones, procesos, agentes, especialistas, habilidades, fuentes, puertas y departamentos) y relaciones con etiqueta de confianza: EXTRACTADA (escrita en la fuente, 1,0), INFERIDA (mismo tema; 0,85, 0,75 o 0,65) y AMBIGUA (varios destinos posibles, 0,5).
  - Calcula comunidades de temas (Louvain), nodos centrales, puentes, conexiones sorprendentes, huecos (decisiones que nadie cita, referencias rotas, procesos sin responsable) y preguntas sugeridas, y lo escribe en `knowledge/grafo/INFORME.md`.
  - La oficina da a cada agente, además de las secciones que encajan, lo que esas secciones citan (decisiones con su estado, procesos, fuentes) y hasta tres secciones relacionadas marcadas como INFERIDAS. La vista del cerebro enseña el informe y permite trazar el camino entre dos cosas con la confianza de su eslabón más débil.
- Motivo: la búsqueda por texto encontraba secciones sueltas, pero no lo que las sostiene (la decisión que las justifica, el proceso al que pertenecen). Las ideas vienen de Graphify (Apache-2.0); el código es propio.
- Alternativas descartadas: usar Graphify tal cual (orientado a código; necesita NetworkX, Leiden y un modelo para leer documentos, lo que añade dependencias y tokens); base de datos de grafos (no hace falta con 3.400 nodos).
- Tecnología nueva: ninguna. Python estándar.
- Riesgo: que una relación INFERIDA se tome como hecho. Mitigación: va etiquetada y con puntuación, y el agente recibe la instrucción de comprobarla.
- Estado: aprobada (Juan, 30/12/2026, en el chat: «acepto todo»).

## D-019 — Calidad exigente, todo pasa por un socio y cada rechazo se rehace aprendiendo
- Fecha: 2026-11-17
- Decisión (oficina de agentes):
  - Calidad revisa cada entrega con una rúbrica de seis criterios (1 a 5). Cumple solo si todos tienen 4 o más, la media es de 4,5 o más y no queda ningún problema grave ni medio; lo calcula el código. Hasta 4 rondas de corrección.
  - Solo lo que pasa Calidad llega a un socio, y todo lo que la pasa espera su OK, sea cual sea el riesgo. Si no pasa tras 4 rondas, se escala como atasco.
  - Rechazar exige un motivo y relanza el encargo automáticamente con ese motivo y los rechazos anteriores; descartar es otra acción. Lo que dependía de un encargo rehecho se actualiza solo.
  - Aprendizaje: cada rechazo y cada atasco quedan en la memoria; los rechazos generales se vuelven reglas del agente; un mismo tipo de fallo de Calidad en dos encargos se vuelve regla «aprendida de Calidad».
  - Flujo completo en docs/18-flujo-de-calidad-y-aprendizaje.md.
- Motivo: los socios quieren recibir solo trabajo revisado a fondo y que cada corrección mejore la oficina.
- Alcance: la oficina interna. La matriz de aprobaciones por riesgo del producto (docs/14) no cambia.
- Riesgo: más coste en tokens y bucles si Calidad es demasiado dura. Mitigación: máximo 4 rondas por versión y escalado al socio.
- Estado: aprobada (Juan, 30/12/2026, en el chat: «acepto todo»). Con el cambio de D-063 (24/12/2026): una revisión, una corrección y se entrega.

## D-020 — Seis puestos nuevos en la oficina: CFO, contabilidad, éxito de cliente, plataforma, diseño y cumplimiento
- Fecha: 2026-11-17
- Decisión: la oficina pasa de 28 a 34 agentes, cada uno con ficha senior, reglas, habilidades y ficha de conocimiento con fuentes:
  - Administración: Director financiero (caja, margen, precio, financiación) y Contabilidad y facturación (facturas, cobros, conciliación, cierre, paquete para el gestor).
  - Comercial: Éxito de cliente (plan de éxito, piloto medido, revisión de valor, renovación).
  - Ingeniería: Plataforma y operaciones (integración continua, copias con restauración probada, monitorización, incidentes) y Diseño y experiencia (panel usable por no técnicos, accesibilidad WCAG 2.2 AA).
  - Calidad, seguridad y legal: Cumplimiento normativo (inventario de IA, registro de tratamientos, alfabetización del art. 4, matriz de evidencias).
- Motivo: cubrir huecos del plan hasta el 12/02/2027 (forma jurídica y facturación, precio, CI y copias, panel de S10) y lo que necesitará el primer cliente regulado. Recursos humanos y alianzas se dejan para cuando haya contrataciones o nicho elegido.
- Riesgo: más agentes, más coordinación y más tokens. Mitigación: cada puesto tiene límites claros y el CEO solo los convoca cuando el encargo lo pide.
- Estado: aprobada (Juan, 30/12/2026, en el chat: «acepto todo»).

## D-021 — El cerebro se abre en Obsidian: el repositorio es el vault
- Fecha: 2026-11-18
- Decisión: desarrolla D-003. El repositorio entero se abre como vault de Obsidian, sin copia aparte:
  - Las fichas generadas (agentes, habilidades, especialistas, procesos) llevan propiedades YAML planas (tipo, departamento, estado…).
  - tools/obsidian_gen.py, llamado desde tools/brain_build.py, escribe en knowledge/grafo/ una nota por decisión y por fuente con quién las cita, un mapa por comunidad del grafo, el Mapa del cerebro y seis vistas de Bases (tablas nativas de Obsidian 1.9 o posterior).
  - .obsidian/ versiona solo app.json, core-plugins.json y graph.json (colores por carpeta); el estado local de cada persona queda fuera por .gitignore.
  - Sincronización con el plugin de la comunidad Obsidian Git: traer cambios al abrir y cada pocos minutos; subir cambios a mano. La autenticación con GitHub la hace cada socio en su equipo; no se guarda ningún token en el repositorio.
  - Guía en docs/19-obsidian.md.
- Motivo: los socios quieren navegar y editar el cerebro con un editor cómodo y ver el grafo, sin un servicio nuevo ni coste de tokens.
- Tecnología nueva: Obsidian (aplicación de escritorio gratuita, ya instalada por un socio) y su plugin Obsidian Git. No entra en el stack del piloto ni en producción; los datos siguen siendo Markdown en Git.
- Riesgo: que alguien edite a mano un archivo generado y CI lo pise o falle. Mitigación: Inicio.md y cada nota generada dicen qué no se edita; CI comprueba que lo generado está al día.
- Estado: aprobada (Juan, 30/12/2026, en el chat: «acepto todo»).

## D-022 — Trabajo nocturno de Claude con plan diario e informe de la mañana
- Fecha: 2026-11-26
- Decisión: Claude trabaja de noche sobre una lista que Juan elige cada día (`docs/21-trabajo-nocturno.md`) y deja un informe a las 07:50 en docs/informes/. El plan hasta el 28/02/2027, el ritual diario y el formato del informe están en `docs/22-plan-hasta-febrero.md`. Solo se programan las tandas de la noche siguiente, nunca semanas por adelantado. Lo nocturno entra directamente en main, por petición de Juan; esta excepción a D-012 no se aplica a CLAUDE.md ni a decisiones aprobadas.
- Motivo: avanzar el plan de 12 semanas y los cinco pilares (producto, oficina, cerebro, entregables, web y empresa) con horas de Claude que no compiten con las de los socios.
- Riesgo: trabajo sin revisión que se acumula o se aleja del plan. Mitigación: cada tarea tiene un «hecho cuando» y sus pruebas, el informe dice qué comprobar y lo que falla, y Juan elige cada día.
- Estado: aprobada (Juan, 26/11/2026, al fusionar la propuesta de cambios).

## D-023 — Base de datos real: PostgreSQL con RLS, auditoría inmutable y conocimiento con citas
- Fecha: 2026-11-26
- Decisión: adelanta S1–S2 del plan y parte de S3 y S7. Consiste en:
  - una API FastAPI con `/health`;
  - Docker Compose con PostgreSQL 16;
  - el modelo de datos de S2 con Alembic (`src/varios/db/`, `migrations/`);
  - RLS forzada en todas las tablas, con el cliente fijado por transacción;
  - el usuario de aplicación `varios_app`, sin privilegios;
  - auditoría que no se puede modificar ni borrar;
  - tablas de conocimiento (`fuente`, `ficha_conocimiento`) con búsqueda en español que exige fuente.

  Las pruebas corren contra PostgreSQL real, en CI como servicio. Detalle en `docs/24-base-de-datos.md`.
- Tecnología nueva dentro del stack ya decidido: SQLAlchemy 2 (base de Alembic), psycopg 3 (controlador de PostgreSQL), uvicorn (servidor de FastAPI) y pydantic-settings (configuración por entorno). No añaden servicios ni coste.
- Motivo: los socios pidieron una base de datos real esta noche, y el aislamiento entre clientes es la regla que más daño hace si falla. Mejor fijarla en la base de datos desde el primer día que añadirla después.
- Riesgo: adelantar código antes de validar el proceso. Mitigación: el modelo es genérico (encargos, tareas, aprobaciones) y no depende del sector. El motor en memoria (D-014) sigue igual hasta S5.
- Estado: aprobada (Juan, 26/11/2026, al fusionar la propuesta de cambios).

## D-024 — Paquete de dominio de seguros con un archivo máquina como fuente de las reglas
- Fecha: 2026-11-26
- Decisión: el conocimiento del sector del proceso de referencia vive en `knowledge/sectores/seguros/`: normas con artículo y fuente oficial, glosario, catálogo de excepciones y `dominio.json` con plazos, excepciones, campos mínimos del expediente y términos. El código fijo del proceso leerá los plazos y los disparadores de `dominio.json`; los Markdown son la explicación para personas, y una prueba (`tests/test_dominio_seguros.py`) comprueba que coinciden y que todo cita una fuente del registro. Mientras un abogado no fije la base jurídica, el proceso de referencia no guarda datos de salud.
- Motivo: «código fijo para reglas y cálculos». Una sola fuente de las reglas evita que el motor, las pruebas de C1 y la documentación digan cosas distintas.
- Riesgo: que una norma cambie y el archivo quede viejo. Mitigación: cada plazo lleva su fuente con fecha de lectura y las fuentes en `draft` están marcadas; revisar antes de usar con un cliente.
- Estado: aprobada (Juan, 26/11/2026, al fusionar la propuesta de cambios).

## D-025 — La oficina se organiza en siete secciones y se abre en Inicio
- Fecha: 2026-11-26
- Decisión: la oficina tiene una barra de secciones siempre visible: Inicio, Encargos, Proyectos, Clientes, Cerebro, Calendario y Agentes (la planta 2D/3D). Las acciones van aparte. Se abre en Inicio, con lo que espera a un socio primero, y quien lo prefiera puede entrar por la planta. Auditoría, referencias y siguientes pasos en `docs/25-portal-interno.md`.
- Motivo: lo primero que necesita un socio es lo que espera su OK. Además, la navegación oculta o tapada hace el trabajo más lento (NN/g), y las referencias de gestión de trabajo (Linear, Basecamp, GitHub) separan la bandeja de lo que pide atención del resto.
- Riesgo: cambiar la costumbre de entrada. Mitigación: no se quita nada, las teclas de antes siguen y la casilla «Abrir la oficina aquí» devuelve la entrada por la planta.
- Estado: aprobada (Juan, 30/12/2026, en el chat: «acepto todo»).

## D-026 — Cada agente sirve a un proceso medido: de 34 se quedan 22
- Fecha: 2026-11-26
- Decisión: se mantienen 22 agentes, 5 se fusionan con otro (Registro de decisiones con Plan y seguimiento; Validación y Contenido con el Jefe comercial; Cumplimiento con Legal; Costes con el Director financiero) y 7 se retiran sin borrar su ficha (Administración, Contabilidad y los expertos de sanidad, despachos, financiero, industria y logística), cada uno con la condición para recuperarlo. De 65 habilidades se mantienen 56, se fusionan 3 y se retiran 6. Detalle, cobertura por proceso y métricas en `docs/28-auditoria-agentes.md`; fuente máquina en `tools/org_data/auditoria.py`. Revisa D-020.
- Motivo: «proceso antes que agente» (CLAUDE.md) y la recomendación de Anthropic de empezar por lo más simple y añadir complejidad solo cuando hace falta (fuente `ANTHROPIC-AGENTES`). Con 0 clientes y un solo proceso de referencia (D-011), un agente sin proceso no se puede medir ni probar.
- Alternativas descartadas: mantener los 34 (más rutas que probar y más tokens sin trabajo que hacer); retirar también Éxito de cliente y Diseño (P37, P38 y P10 los necesitan antes del primer piloto).
- Riesgo: perder conocimiento de sectores retirados. Mitigación: las fichas de knowledge/ se conservan y una oportunidad del sector que pase P31 los recupera. Una prueba (`tests/test_auditoria_agentes.py`) impide añadir un agente sin proceso y métrica.
- Estado: **aprobada** por Juan el 04/12/2026 (fase 1 del mandato de agentes, D-045). Los 5 fusionados pasan sus responsabilidades a su destino y los 7 retirados quedan en reserva; ninguna ficha se borra.

## D-027 — Cada proceso tiene un nivel de autonomía A0–A4 con techo y criterio
- Fecha: 2026-11-26
- Decisión: mapa de autonomía de los 38 procesos y del proceso de referencia en `processes/autonomia.json` (documento generado: `docs/29-autonomia.md`). Hoy todos están en A0; objetivo para el 12/02/2027 con datos inventados: 9 en A0, 21 en A1, 3 en A2 y 6 en A3. Los 23 que tocan algo externo, legal, financiero o contractual tienen el techo en A2 y la aprobación humana (P10) en A1. Los pasos que el catálogo da a una persona siguen siendo de una persona en cualquier nivel, y un proceso con pasos humanos no llega a A4 (corregido el 26/11 a las 23:40: P15 y P35 lo tenían). Se sube un nivel cada vez, si la métrica cumple el umbral 4 semanas seguidas sin fallos graves y lo aprueba un socio; se baja a A1 en el acto con un fallo grave.
- Motivo: docs/22 («La autonomía se gana con datos»), CLAUDE.md (aprobación humana en lo externo, financiero, legal y contractual) y la Guía v1.4 §3. Los niveles se inspiran en los cinco papeles del usuario de Feng, McDonald y Zhang (`KNIGHT-NIVELES-AUTONOMIA`), sin coincidir uno a uno (A2 no tiene equivalente y A4 conserva el muestreo humano que su L5 no tiene; corregido el 27/11, ver docs/29): la autonomía es una decisión de diseño, no una consecuencia de la capacidad.
- Alternativas descartadas: un nivel por agente en vez de por proceso (el riesgo está en la acción, no en quién la hace; Guía v1.4 §3: «clasificar cada tarea»).
- Riesgo: que un nivel suba por costumbre. Mitigación: `tests/test_autonomia.py` falla si algo sensible pasa de A2; el periodo de 4 semanas y el umbral los fijan los socios.
- Estado: aprobada (Juan, 30/12/2026, en el chat: «acepto todo»).

## D-028 — La oficina guarda en la API: identidad por token firmado y PyJWT
- Fecha: 2026-11-26
- Decisión: la API expone encargos, tareas y aprobaciones sobre las tablas de D-023 (`src/varios/api/oficina.py`, rutas en `docs/24-base-de-datos.md`). Cada petición lleva un JWT firmado (HS256, con `exp`, `iss` y `aud` obligatorios) del que sale el usuario y el cliente; los roles y si es persona se leen de la base, no del token. Una sola transacción por petición con el cliente fijado (RLS): si una regla falla, no se guarda nada. Lo de otro cliente responde 404, igual que lo que no existe. Se añade la librería PyJWT. La API sirve también la oficina en `/oficina/` para que use la misma dirección (N3b, sin CORS).
- Motivo: CLAUDE.md (el cliente sale de la identidad autenticada) y las hojas de OWASP: la de FastAPI recomienda PyJWT con algoritmo fijo y `exp`, `iss` y `aud` obligatorios (`OWASP-FASTAPI`); la de IDOR, comprobar el acceso por objeto en cada petición y responder igual si no existe (`OWASP-IDOR`). PyJWT es lo que verificará también los tokens del proveedor de identidad (OIDC) cuando llegue: solo cambia `identidad.verificar`.
- Alternativas descartadas: cabeceras con el usuario y el cliente (son datos que envía el usuario); un token propio con hmac de la biblioteca estándar (reinventar JWT y rehacerlo con el proveedor real); esperar al proveedor de identidad (bloquea N3b y S5).
- Riesgo: un secreto compartido HS256 filtrado permite crear tokens. Mitigación: secreto solo en el entorno (`VARIOS_JWT_SECRETO`, mínimo 32 caracteres), tokens de 60 minutos, ningún dato real hasta L2 y sustitución por el proveedor de identidad antes de L2 (decisión pendiente de Juan).
- Estado: aprobada (Juan, 30/12/2026, en el chat: «acepto todo»).

## D-029 — El trabajo nocturno de Claude sube directo a `main`, sin propuesta de cambios
- Fecha: 2026-11-27 (registra lo que Juan pidió el 26/11/2026; anotado por la tanda de las 04:00)
- Decisión: de noche Claude no abre propuestas de cambios ni crea ramas: cada tarea va en un commit a `main` con `bash tools/comprobar.sh` en verde, y se explica en el Registro de `docs/21-trabajo-nocturno.md` y en el informe de la mañana (`docs/21`, «Orden en GitHub»). Siguen fuera de este camino las mismas excepciones que en D-012: marcar una decisión como aprobada y cambiar `CLAUDE.md`. Falta decidir qué pasa con los documentos de `governance/`, que D-012 también deja esperando a un socio (pregunta 9 de `docs/21`).
- Motivo: Juan lo pidió el 26/11/2026 («los socios lo pidieron así», `docs/21`) para que las tandas no dejen ramas sueltas ni propuestas sin fusionar; con el borrado automático de ramas activado, las propuestas de una noche de seis tandas eran ruido. No estaba en DECISIONS.md, aunque cambia cómo se aplica D-012.
- Alternativas descartadas: una propuesta por tanda aceptada sola (D-012 tal cual), que dejaba ramas y no añadía revisión humana.
- Riesgo: un error llega a `main` sin que nadie lo lea. Mitigación: comprobaciones de CI en cada subida, la siguiente tanda arregla un CI en rojo antes de nada, repaso crítico al final de cada noche y el Registro con lo que cambió.
- Estado: aprobada (Juan, 30/12/2026, en el chat: «acepto todo»). Los documentos de `governance/` siguen esperando a un socio.

## D-030 — La oficina mejora evolucionando sus instrucciones contra un examen, no sus modelos
- Fecha: 2026-11-27
- Decisión: amplía el bucle de mejora diaria (M-044). Además de convertir errores repetidos en reglas (D-019), la oficina evoluciona el texto que gobierna a cada agente y proceso (instrucciones, reglas y fichas) al estilo de GEPA (fuente `GEPA-2026`): genera varias versiones a partir de las trazas y de lo que falló, las examina todas con el mismo banco de casos y conserva las que mejoran sin empeorar nada. Reglas:
  1. Sin examen no hay evolución: solo se evoluciona lo que tiene su banco de casos (primero el Control A de la semana 4; después el examen de 50 casos de la semana 9).
  2. Un conjunto de casos reservado que el optimizador nunca ve decide si una versión gana, para no aprender a aprobar el examen.
  3. Varias métricas a la vez (calidad de la rúbrica, coste, tiempo y cero fallos de seguridad o de aislamiento); una versión que empeora la seguridad se descarta aunque suba la nota.
  4. Nunca se despliega sola: la versión ganadora es una propuesta que pasa por P16 y P23 y aprueba un socio; en procesos con techo A2 (D-027), los dos.
  5. Cada versión queda guardada con su nota, su examen y quién la aprobó, y se puede volver atrás.
- Motivo: los socios quieren que la oficina mejore cada día. La neuroevolución clásica (fuente `NEAT-2002`) evoluciona pesos y topología de redes neuronales, y Varios no entrena modelos: usa Claude por API. Lo que sí se puede mejorar es el texto que lo rodea, y es lo que GEPA ha mostrado que funciona.
- Tecnología: GEPA o DSPy serían nuevas. No entran con esta decisión: en la semana 9 se compara usar GEPA o DSPy con un bucle propio más simple y se propone en una decisión aparte.
- Alternativas descartadas: entrenar o ajustar un modelo propio (coste, datos reales que no tenemos y riesgo regulatorio); cambiar instrucciones a mano sin examen (no se sabe si mejora).
- Riesgo: sobreajuste a un banco pequeño (25 o 50 casos) y coste de las ejecuciones. Mitigación: casos reservados, presupuesto por ejecución (M-046) y aprobación humana.
- Estado: aprobada (Juan, 30/12/2026, en el chat: «acepto todo»).

## D-031 — Posponer, caducar y tareas se guardan en la API; una aprobación caducada vuelve como pregunta
- Fecha: 2026-11-27 (tanda de las 22:00, N3c)
- Decisión: con la API, la oficina deja de tener estas reglas solo en el navegador:
  1. **Caducar.** Toda aprobación pedida en la API lleva `caduca_en` (72 h por defecto, `VARIOS_APROBACION_CADUCA_H`; plazo propuesto en N4, lo fijan los socios). Al vencer, la aprobación queda `caducada` sin aprobador y el encargo pasa de PENDIENTE_APROBACION a ESCALADO («una persona decide cómo seguir»): vuelve como pregunta y nunca se aprueba sola (P10: «nunca aprobación tácita»; D-019). Es una transición nueva de `encargo.json` (versión 1.1.0), marcada como añadida y por confirmar, y no se puede hacer con un cambio de estado libre: solo la hace la caducidad, firmada como `sistema:caducidad`.
  2. **Cómo se caduca.** Sin proceso aparte: al empezar cada petición de un cliente, en una transacción propia y con su RLS, se caducan sus aprobaciones vencidas (como la expiración pasiva de Redis, fuente `REDIS-EXPIRE`). Un cliente nunca caduca lo de otro. La oficina lo lee cada minuto.
  3. **Posponer.** `POST /encargos/{id}/posponer` guarda `pospuesto_hasta` con su evento. Solo una persona, solo si el encargo espera a alguien (PENDIENTE_APROBACION, PENDIENTE_INFO, ESCALADO o BLOQUEADO), como mucho 7 días (`VARIOS_POSPONER_MAX_DIAS`, propuesta). No para la caducidad y se pierde al cambiar de estado, como en la oficina.
  4. **Tareas.** `POST /tareas/{id}/estado` con la máquina de `objetos.json`; las piezas de un encargo en equipo se suben como tareas. De una tarea en `needs_approval` solo sale (aprobada, devuelta o cancelada) una persona con rol de aprobación que no la puso a esperar ni es autora del encargo, y una tarea que pidió aprobación solo acaba hecha aprobándola (repaso del 27/11, tanda 23:30).
  5. **Decidir desde otra oficina.** Lo que llega de la API se puede aprobar, devolver o descartar desde otra oficina del mismo cliente; la API sigue sin aceptar que decida quien la pidió o quien es autor.
- Motivo: N3c (resto de M-041). Hasta ahora, si una aprobación caducaba en la oficina, en la API seguía pendiente, y posponer y las piezas solo existían en un navegador.
- Tecnología: ninguna nueva (migración 0003 de Alembic).
- Alternativas descartadas: un proceso programado que caduque (otra pieza que desplegar y vigilar en el piloto; se puede añadir después con la misma función `caducar_vencidas`); caducar a RETRABAJO (sube la versión y pide rehacer algo que nadie ha rechazado); dejar la aprobación pendiente para siempre (es lo que pasaba y contradice P10).
- Riesgo: la caducidad solo ocurre cuando ese cliente hace alguna petición, así que la base puede guardar como pendiente algo ya vencido hasta entonces; nadie puede decidirlo porque decidir comprueba el plazo. Cada petición hace una consulta más (índice parcial sobre las pendientes).
- Estado: aprobada (Juan, 30/12/2026, en el chat: «acepto todo»).

## D-032 — La cartera de pólizas del cliente se guarda en su propia tabla
- Fecha: 2026-11-27 (tanda de las 22:00, A5)
- Decisión: tabla `poliza` (número, ramo, aseguradora, efecto y vencimiento) por cliente, con RLS forzada como el resto (migración 0004). Es la copia de la cartera que usan las reglas fijas de apertura de siniestros (`varios.seguros.apertura`), que hasta ahora solo existía en `cartera.json`. Los siniestros del proceso de referencia se guardan como encargos (`solicitud`), sin tabla propia.
- Motivo: A5 pide cargar en la base las 11 pólizas inventadas repartidas entre los dos clientes, y no había dónde. Una tabla con columnas (no un JSON genérico) deja que la base compruebe la vigencia y que un cliente no repita número.
- Alternativas descartadas: una tabla genérica de «datos del cliente» en JSON (sin comprobaciones y más fácil de llenar de cualquier cosa); dejar la cartera en archivos (no es multicliente ni pasa por RLS).
- Riesgo: es la primera tabla de un sector concreto en el núcleo. Si Varios trabaja en otros sectores (pregunta 11), cada uno traerá las suyas; habrá que decidir si van en un esquema por sector.
- Tecnología: ninguna nueva.
- Estado: aprobada (Juan, 30/12/2026, en el chat: «acepto todo»).

## D-033 — Identidad: Keycloak autoalojado para el piloto; los roles siguen en la base de Varios
- Fecha: 2026-11-27 (tanda de las 22:00, S3a)
- Decisión (propuesta, sin añadir nada todavía): comparativa en `docs/31-identidad.md`. Para el piloto, Keycloak autoalojado en el mismo Docker Compose, con su propia base en nuestro PostgreSQL, OpenID Connect y segundo factor obligatorio para los socios (passkey o TOTP). La API verificaría RS256 con las claves públicas del proveedor, con `exp`, `iss` y `aud` obligatorios. Con cualquier proveedor: el proveedor dice quién es; los roles se leen de la base de Varios y lo que diga el token sobre roles se ignora; el cliente sale del token y tiene que casar con un usuario activo de ese cliente; el sujeto del proveedor (`iss` + `sub`) se enlaza con el usuario de Varios con una columna nueva.
- Motivo: M-047 y S3; el token de hoy (HS256 con un secreto compartido, D-028) no vale para L2. Keycloak tiene licencia Apache 2.0, es proyecto de la CNCF, trae passkeys y TOTP y deja los datos en nuestro servidor (fuentes `KEYCLOAK-REPO`, `CNCF-KEYCLOAK`, `KEYCLOAK-ADMIN`).
- Alternativas: Microsoft Entra External ID (gratis hasta 50.000 usuarios activos al mes, sin servidor; región de datos y segundo factor sin confirmar; buena si ya usáis Microsoft 365, pregunta 12 de docs/21); Zitadel (AGPL 3.0 desde la v3: revisar con el abogado antes de ofrecerlo modificado a clientes); authentik (parte *enterprise* con licencia propia sin leer); Authlib con una cuenta que ya tengáis (no es un proveedor).
- Tecnología que entraría al aprobarla: Keycloak (contenedor) y el extra `crypto` de PyJWT (`cryptography`) para RS256. Ninguna se añade con esta propuesta.
- Riesgo: alrededor de 1,25 GB más de memoria en el servidor según la guía de Keycloak (`KEYCLOAK-SIZING`) y una pieza más que actualizar. Mitigación: imagen fijada por versión y copia de su base con las de Varios.
- Pruebas: `tests/db/test_identidad_proveedor.py` con un proveedor simulado (roles socio, agente y cliente; emisor, audiencia, caducidad, firma, `nbf` y `alg: none`).
- Estado: aprobada (Juan, 30/12/2026, en el chat: «acepto todo»). Se añade cuando se construya la identidad de verdad, no ahora; antes de L2.

## D-034 — La vista 3D de la oficina pasa a ser un edificio, con modelos CC0 en assets/
- Fecha: 2026-11-28 (sesión de día, a petición de Juan)
- Decisión (propuesta): la vista 3D de la sección Agentes es un edificio de siete plantas, una por departamento (`oficina/edificio.js`), que lee los estados reales de la oficina: una planta sin trabajo se apaga, una con algo pendiente de tu OK enciende su línea en ámbar, y tocar a un agente abre su ficha y su tarea actual. El cielo y la luz siguen la hora real de Madrid. Se añaden, solo para la oficina servida desde el repositorio o la API local: el cargador GLTF y SkeletonUtils de Three.js r170 (`vendor/three/addons/loaders/`, `vendor/three/addons/utils/`, MIT), ocho personas de Quaternius y dos muebles de Poly Haven en `oficina/assets/` (CC0, procedencia en `oficina/assets/LICENCIAS.md`). Si no están (por ejemplo, en el artefacto publicado), el edificio usa figuras dibujadas por código. La planta anterior (`oficina3d.js`) sigue disponible guardando `varios-3d = planta` en el navegador.
- Motivo: Juan pidió una oficina «más real» y que el edificio se lea como un panel de control; los modelos CC0 dan personas y muebles creíbles sin coste ni atribución obligatoria.
- Alternativas: modelos a medida en Blender (coste y tiempo); seguir con figuras de código (menos creíbles); comprar modelos (licencias por revisar).
- Riesgo: 6,5 MB más en el repositorio y más carga en ordenadores modestos. Mitigación: modelos cuantizados, calidad que baja sola si van menos de 30 fotogramas por segundo, y en el artefacto no se publican los binarios.
- Pendiente: los paseos y conversaciones entre agentes de la planta anterior aún no están en el edificio.
- Estado: aprobada (Juan, 30/12/2026, en el chat: «acepto todo»).

## D-035 — Proveedor de identidad simulado en la API para entrar en local, y espacio interno «Varios» en la semilla
- Fecha: 2026-11-28 (tanda de las 22:00, S3b)
- Decisión (propuesta): mientras D-033 sigue en propuesta, la API trae un proveedor simulado (`varios.api.idp_simulado`) con el flujo de código de autorización y PKCE S256, apagado por defecto y solo activo con `VARIOS_IDP_SIMULADO=1`, entorno `local` o `pruebas` y peticiones dirigidas a este ordenador (Host `localhost`, `127.0.0.1` o `::1`, añadido en el repaso del 28/11). Sus usuarios son los de prueba de `VARIOS_IDP_SIMULADO_USUARIOS`, sin contraseña. La API añade `GET /yo`. La semilla crea el cliente interno «Varios» (el modelo ya dice que Varios es un cliente más para su trabajo interno) con los dos socios como usuarios de prueba con rol `aprobador`. No añade ningún paquete: usa `hashlib`, `secrets` y lo que ya trae FastAPI.
- Motivo: S3b pide que cada socio entre con su usuario sin depender de Keycloak ni de Entra; usar ya el mismo flujo que el proveedor real (RFC 7636; RFC 9700 §2.1 y §2.1.1, «Public clients MUST use PKCE») hace que cambiar de proveedor solo toque `identidad.verificar` y las direcciones de `oficina/api.js`.
- Alternativas: seguir pegando un token a mano (no dice quién ha entrado ni deja salir); levantar ya Keycloak (es D-033, sin aprobar, y 1,25 GB más); un proveedor simulado aparte en otro proceso (más piezas para lo mismo).
- Riesgo: que se encienda fuera del portátil y cualquiera entre como un socio sin contraseña. Mitigación: apagado por defecto, se niega fuera de `local` y `pruebas` (prueba incluida) y se quita al elegir el proveedor real.
- Pruebas: `tests/db/test_entrada_socios.py`. Documentado en docs/24 y docs/31.
- Estado: aprobada (Juan, 30/12/2026, en el chat: «acepto todo»).

## D-036 — Las versiones de las instrucciones de cada agente se guardan en un historial de solo añadir en el repositorio
- Fecha: 2026-11-28 (tanda de las 22:00, S4b)
- Decisión (propuesta): cada agente con examen tiene `processes/versiones-instrucciones/<agente>.jsonl`, de solo añadir y encadenado con huellas SHA-256: versión (número, fecha, autor, motivo e instrucciones), examen (nota con el banco y su huella), aprobaciones y activaciones. Activar pide nota, todas las trampas detectadas y **dos** aprobaciones de personas distintas de quien la propuso (D-030 regla 4 pide los dos en procesos con techo A2; como los agentes aún no tienen techo asignado, se aplica lo más estricto). Volver atrás es activar otra vez una versión anterior. CI comprueba la cadena y que las instrucciones de hoy de cada agente con historial están versionadas. Sin paquetes nuevos (`hashlib`, `json`).
- Motivo: S4b y D-030 regla 5; patrón de versiones inmutables y etiqueta que se mueve para volver atrás de Langfuse (`LANGFUSE-VERSIONES`), sin añadir Langfuse. En el repositorio, cada cambio queda además en la historia de Git y lo revisa un socio.
- Alternativas: una tabla en PostgreSQL con disparadores contra UPDATE y DELETE, como la auditoría (mejor cuando la oficina apruebe desde la API; las instrucciones hoy viven en el repositorio, no por cliente); Langfuse Prompt Management (una herramienta más; se mira en la semana 4 para la observabilidad).
- Riesgo: quitar las últimas líneas no rompe la cadena, y la cadena no lleva secreto (quien edite el archivo puede recalcularla). Mitigación: al cargar se repasan las reglas, así que una aprobación o activación escrita a mano que no las cumpla no carga (repaso del 28/11); queda sin detectar una línea a mano que las cumpla con el nombre de otra persona: revisión en GitHub; propuesta de apuntar la última huella en otro sitio (por ejemplo, en cada activación aprobada en la API) cuando exista.
- Pendiente de los socios: activar la versión 1 del CEO (hoy sin activar) y confirmar si basta un socio fuera de los procesos A2.
- Cambio del 05/12/2026 (Juan): **mientras Varios no trabaje con datos reales de clientes (antes de la puerta L2) basta la aprobación de un socio**; desde L2 vuelven a ser dos. El examen con todas las trampas detectadas, que no apruebe quien la propuso y que nunca apruebe un agente se siguen exigiendo (`HAY_DATOS_REALES_DE_CLIENTES` en `src/varios/agentes/versiones.py`, con su prueba).
- Estado: aprobada por Juan el 05/12/2026, con el cambio de arriba.

## D-037 — Adaptador de modelos propio, con la biblioteca estándar y sin el SDK de Anthropic por ahora
- Fecha: 2026-11-28 (tanda de las 22:00, S4a)
- Decisión (propuesta): `varios.modelos.adaptador` es la única puerta al modelo: proveedor simulado para pruebas y `ProveedorClaude` sobre la API de mensajes con `urllib` (biblioteca estándar). Plazos por intento y total, tope de tokens, reintentos solo de lo transitorio con `varios.procesos.reintentos` (P22) y registro por llamada sin el texto. Sin clave, falla al crearse con un mensaje claro. No añade ningún paquete.
- Motivo: S4a pide una interfaz única y que CI no llame a nada; el SDK de Anthropic sería una tecnología nueva (CLAUDE.md) para una sola llamada HTTP, y los reintentos y el registro los queremos con nuestras reglas (P22, sin texto de clientes en el registro).
- Alternativas: el SDK oficial de Anthropic (trae reintentos y tipos; se puede proponer cuando se use más de una función de la API); LiteLLM u otra capa multi-proveedor (más piezas de las que hacen falta con un proveedor).
- Riesgo: cabeceras, códigos de error y campos de uso escritos sin cotejar con la documentación esta noche (pendiente de aprobación en docs/21). Mitigación: probarlo con una clave real fuera de CI antes de usarlo en el examen.
- Estado: aprobada (Juan, 30/12/2026, en el chat: «acepto todo»).

## D-038 — Las referencias entre tablas de cliente exigen el mismo cliente en la propia base
- Fecha: 2026-11-29 (tanda de las 05:30, repaso)
- Decisión (propuesta): cada tabla de cliente con hijos (`usuario`, `solicitud`, `plan`, `tarea`, `aprobacion`) tiene (cliente_id, id) único, y cada referencia entre tablas de cliente lleva, además de su clave foránea de siempre (que conserva el ON DELETE), una segunda clave (cliente_id, columna) contra ese par (migración 0006). No añade ningún paquete.
- Motivo: las claves foráneas se comprueban sin RLS (`PG-RLS-DOC`: «Referential integrity checks, such as unique or primary key constraints and foreign key references, always bypass row security»). Con `varios_app` y el cliente A fijado, la base aceptaba una tarea de A colgada del encargo de B o un encargo de A con un autor de B (comprobado contra PostgreSQL 16): solo lo impedía el repositorio. Con la doble clave lo impide la base, como ya hace con la RLS.
- Alternativas: dejarlo en el código (una sola defensa); sustituir la clave suelta por la doble con `ON DELETE SET NULL (columna)` de PostgreSQL 15+ (SQLAlchemy no admite esa forma en el modelo); disparadores que comparen el cliente (más código propio).
- Riesgo: un índice único más por tabla padre y una comprobación más por escritura; con el volumen del piloto, despreciable. Fuera quedan las tablas de conocimiento (`ficha_fuente`): una ficha de un cliente puede citar una fuente común, con cliente nulo, y la clave doble no lo admitiría. Ampliación del 29/11 (tanda de las 07:50, repaso): para `ficha_fuente` hay un disparador (migración 0007) que exige que la ficha sea del cliente de la fila y la fuente común o de ese cliente, también para el administrador; antes la base aceptaba unir la ficha o la fuente de otro cliente. Es la alternativa de los disparadores, solo donde la clave doble no sirve. Queda sin comprobar en la base que el administrador cambie después el cliente de una ficha o de una fuente ya citada (la aplicación no puede: su RLS exige el mismo cliente al cambiar).
- Estado: aprobada (Juan, 30/12/2026, en el chat: «acepto todo»).

## D-039 — Carpeta negocio/ para los modelos financieros y el trabajo comercial, convertidos a texto para el cerebro
- Fecha: 2026-11-29 (sesión de día, a petición de Juan)
- Decisión (propuesta): los Excel, modelos, previsiones, precios y materiales comerciales de los socios van a `negocio/` (`finanzas/` y `comercial/`), con Álvaro como responsable. `tools/negocio_texto.py` (solo biblioteca estándar) convierte cada Excel, Word, PowerPoint y CSV en Markdown en `negocio/_texto/`, con valores, fórmulas y nombres definidos, para que el cerebro, el grafo y Obsidian lo lean. Si un archivo lleva correos, teléfonos, DNI o NIE o IBAN, no se convierte y la comprobación falla. La acción `regenerar.yml` lo hace sola al subir un archivo desde la web de GitHub; `comprobar.sh` comprueba que está al día. Se añade la tarea «negocio» a la navegación de los agentes.
- Motivo: Álvaro lleva finanzas y comercial y trabaja en Excel; sin pasarlo a texto, los agentes no ven ni los supuestos ni cómo está hecho el modelo.
- Alternativas: pedir que todo se escriba en Markdown (no es como trabaja Álvaro); usar openpyxl (otra dependencia, innecesaria para leer); guardar solo PDF (no se ven las fórmulas).
- Riesgo: subir por error datos personales o de clientes. Mitigación: la conversión se para con datos personales, las reglas de `negocio/README.md` y la prohibición de CLAUDE.md. Un Excel con datos personales seguiría en el historial de Git si se sube: hay que quitarlo antes de subir.
- Pruebas: `tests/test_negocio_texto.py`.
- Estado: aprobada el 22/12/2026. La decidió Claude por encargo de Juan en el chat («decide tú por mí», sobre lo pendiente del panel). Reversible: Juan o Álvaro pueden deshacerla.

## D-040 — Catálogo de programas de gestión por sector, de pago único e instalados en el ordenador del cliente
- Fecha: 2026-12-03 (a petición de Juan)
- Decisión (propuesta): abrir una línea de producto con programas de gestión por sector, como el competidor analizado en `servicios/00-analisis-competidor.md`: cuatro familias (Clínicas y centros, Oficios, Empresas y autónomos, Complementos con IA), pago único y prueba de 14 días. Se empieza por **Clínicas y centros**, con un núcleo común y un perfil por sector, en este orden: peluquería, estética y dental. Todo vive en `servicios/`.
- Motivo: un núcleo da ocho productos; el competidor demuestra que hay demanda con precios de 790 € a 1.690 € sin cuotas; y lo que construyamos (agenda, fichas, facturación, agentes) también sirve para la consultora.
- Conflicto: cambia la prioridad de D-011 (proceso de referencia hasta el 12/02/2027) y el cliente de D-006/docs/00 (empresas medianas y reguladas). Hay que decidir entre los dos socios si es una segunda línea o el nuevo foco.
- Riesgos: un programa que factura obliga a VERI*FACTU y a la declaración responsable del productor (multa de hasta 150.000 € por ejercicio); datos de salud (RGPD, art. 9) en dental, fisio, psicología y nutrición; soporte a muchos clientes pequeños. No se vende nada hasta cumplir los requisitos de `servicios/01-por-donde-empezar.md`.
- Estado: aprobada por Juan el 05/12/2026 («Álvaro no decide sobre esto, decido yo»). Sigue sin escribirse cómo convive con D-011 (proceso de referencia hasta el 12/02/2027): de momento se trabaja en las dos líneas, como desde el 03/12. Los requisitos para vender no cambian.

## D-041 — El programa de centros es un servidor local con FastAPI, SQLite e interfaz web
- Fecha: 2026-12-03
- Decisión (propuesta): el programa se instala en el ordenador de recepción y sirve una interfaz web que se usa ahí y, por la wifi del centro, en tablets y móviles. Python, FastAPI y Pydantic, como el resto. Base de datos **SQLite** (módulo `sqlite3` de la biblioteca estándar) en lugar de PostgreSQL. El empaquetado en instalador firmado (Windows y Mac) se decide aparte, con su propia entrada.
- Motivo: PostgreSQL es demasiado para instalar y mantener en el ordenador de una peluquería; SQLite es un archivo, no necesita servidor, se copia fácil y viene con Python. Reutilizamos el stack que ya conocemos.
- Alternativas: aplicación de escritorio nativa (más trabajo por sistema operativo); aplicación en la nube (cuotas y datos fuera, justo lo contrario de lo que se vende); Electron (otra tecnología y más peso).
- Estado: aprobada por Juan el 05/12/2026.

## D-042 — Cifrar la base y las copias del programa de centros, y HTTPS en la wifi del centro
- Fecha: 2026-12-04
- Decisión (propuesta, no se ha instalado nada): (1) **copias cifradas** antes de salir a la nube con AES-GCM de la biblioteca `cryptography` (hoy no es dependencia directa del proyecto; habría que declararla), con una clave por centro que se apunta en papel y se guarda en el propio ordenador; (2) **base cifrada** con SQLite3 Multiple Ciphers a través de `apsw-sqlite3mc` cuando se haga el instalador (cambia el módulo `sqlite3` por APSW, así que pide revisar `db.py` y las pruebas); (3) **HTTPS en la wifi** con un certificado propio del centro que el programa genera al instalarse y que uvicorn ya sabe servir (`ssl_keyfile` y `ssl_certfile`), instalando su autoridad en cada tablet al darla de alta por el QR (N21).
- Motivo: la base y las copias guardan datos de salud de pacientes (dental, estética, fisio) y de clientes. Hoy (C0) las copias salen a Google Drive, OneDrive o Dropbox **sin cifrar** y por la wifi el tráfico va en claro (lo dice el README). El art. 32 del RGPD cita el cifrado como medida de seguridad; cuánto pide para un centro pequeño lo dirá el abogado (borrador, no consejo legal).
- Comparativa (hecho: lo que dice cada fuente; hipótesis: el encaje con nosotros):
  - Base: **SQLCipher** — edición Community de código abierto y ediciones comerciales de pago ([licencia](https://www.zetetic.net/sqlcipher/license), [Community](https://www.zetetic.net/sqlcipher/community/)); en Python necesita un paquete compilado aparte. **SQLite SEE**, de los autores de SQLite, con licencia de pago ([documentación](https://www.sqlite.org/see/doc/trunk/www/readme.wiki)). **SQLite3 Multiple Ciphers**, extensión de código abierto con varios cifrados, compatible con el formato de SQLCipher ([documentación](https://utelle.github.io/SQLite3MultipleCiphers/), [código](https://github.com/utelle/sqlite3multipleciphers)); hipótesis: es la más sencilla de distribuir con el instalador.
  - Copias: cifrar el archivo con `cryptography` (AES-GCM) es lo mínimo y no cambia la base; hipótesis: sirve aunque la base aún no esté cifrada.
  - HTTPS: **uvicorn** sirve HTTPS con su clave y certificado sin nada más ([ajustes](https://raw.githubusercontent.com/encode/uvicorn/master/docs/settings.md)). **mkcert** crea una autoridad local y certificados de confianza, pensado para desarrollo ([README](https://github.com/FiloSottile/mkcert)); hipótesis: copiamos su idea (autoridad propia del centro) dentro del instalador en vez de instalar mkcert.
- Riesgo principal: si el centro pierde la clave, pierde las copias. Por eso la clave se imprime al instalar y restaurar la pide.
- Alternativas: no cifrar y confiar en la cuenta de la nube del centro (es lo de hoy); servir solo en el ordenador de recepción, sin tablets (quita N21).
- Estado: aprobada por Juan el 05/12/2026, tal cual: se pueden añadir `cryptography` (copias cifradas, ahora) y `apsw-sqlite3mc` (base cifrada, cuando se haga el instalador), y HTTPS en la wifi. Cada librería se declara en `pyproject.toml` en la tarea que la use. Hecho el 06/12/2026 (D0): `cryptography` declarada; copias y fotos de las copias cifradas, contraseña del correo cifrada y HTTPS en la wifi con autoridad propia del centro. Queda la base cifrada (`apsw-sqlite3mc`) para el instalador.

## D-043 — Envío real de los avisos por correo con el servidor del propio centro
- Fecha: 2026-12-05
- Decisión (propuesta): el programa de centros manda los avisos por correo con la cuenta de correo del centro (su servidor de salida SMTP), con `smtplib` y `ssl` de la librería estándar de Python (ninguna librería nueva). Viene apagado; lo enciende dirección después de un correo de prueba que llega a la dirección del centro, y cualquier cambio del servidor lo vuelve a apagar. TLS con certificado comprobado (SSL/TLS o STARTTLS); sin cifrar solo contra `localhost`. Cada intento queda en la bandeja (enviado o no salió con el motivo), sin reintentos automáticos de lo que falló.
- Motivo: N7 de `servicios/clinicas-y-centros/TERMINADO.md` y la tarea C4 que eligió Juan para la noche del 04 al 05/12. El correo sale en nombre del centro, desde su cuenta y porque el centro lo enciende: no es un envío de Varios. Usar el servidor del centro evita contratar un servicio de envío y que los datos de sus clientes pasen por un tercero más.
- Riesgos: (1) la contraseña del correo queda sin cifrar en la base y en las copias hasta decidir D-042 (se avisa en pantalla; mejor contraseña de aplicación); (2) algunos proveedores piden OAuth en lugar de usuario y contraseña (hipótesis: habrá centros que necesiten una contraseña de aplicación o no puedan usarlo hasta añadir OAuth); (3) los avisos comerciales necesitan el consentimiento del cliente (ya se filtra por `acepta_comunicaciones`); el recordatorio de cita sin consentimiento es una hipótesis a confirmar con el abogado (ya estaba apuntada).
- Alternativas: un servicio de envío de correo de pago (otra cuenta, otro encargado del tratamiento); seguir solo con WhatsApp con un toque y el modo de prueba.
- Estado: aprobada por Juan el 05/12/2026. Hecho y probado solo contra un servidor SMTP simulado; sigue apagado por defecto y lo enciende cada centro. Con D-042 aprobada, la contraseña del correo pasa a guardarse cifrada.

## D-045 — Mandato de agentes en cinco fases
- Fecha: 2026-12-04 (encargo de Juan)
- Decisión: llevar la organización de agentes a nivel profesional en cinco fases, una tras otra y cada una con pruebas y evidencia: (1) auditar y perfeccionar los puestos actuales; (2) diez especialistas de prioridad alta (Product Manager, UX Researcher, Data Engineer, Knowledge Graph Engineer, Test Automation Engineer, Performance Benchmarker, Threat Intelligence Analyst, Incident Responder, Cloud Security Architect y FP&A Analyst); (3) diez de prioridad media elegidos por necesidad real; (4) evaluación de los 283 perfiles de Agency Agents (licencia MIT, AgentLand Contributors) como referencia, sin importarlos en bloque; (5) oficina 3D conectada a datos y operaciones reales. Análisis previo en `docs/32-mandato-agentes-analisis.md`.
- Cómo: rúbrica de diez dimensiones comprobada por `tests/test_calidad_agentes.py`; los datos siguen en `tools/org_data/` y todo lo demás se genera; trabajo en ramas (`fase-1-agentes`…) con propuesta de cambios revisable, sin subir directo a `main`. Se respetan D-002 (especialistas por encargo), D-006 (CEO limitado) y D-026.
- Motivo: los puestos actuales están bien conectados (procesos, conocimiento, permisos) pero son poco profundos frente a la referencia: entregables sin plantilla, métricas sin umbral, límites y escalado escasos.
- Estado: aprobada por Juan (su encargo del 04/12/2026); cada fase se cierra con su propia revisión.

## D-046 — El Director financiero es el jefe de Administración
- Fecha: 2026-12-05 (Juan)
- Decisión: `cfo` pasa a ser el jefe del departamento de Administración; `admj` sigue en reserva (D-026). Lo que llega al departamento sin un puesto concreto (trámites, forma jurídica, preguntas al gestor) lo recibe `cfo`, que lo prepara o lo deriva (las preguntas al profesional las redacta Legal), y lo decide un socio con su gestor.
- Motivo: tras D-026 Administración no tenía jefe activo y todo lo suyo acababa en el CEO, justo lo que D-006 quiere evitar (hallazgo de docs/34 §7).
- Dónde: `tools/org_data/agentes.py` (`lead`), `oficina/index.html` (lista de puestos) y la ficha generada.
- Estado: aprobada por Juan el 05/12/2026.

## D-047 — Umbrales iniciales para todas las métricas de los puestos
- Fecha: 2026-12-05 (Juan: «haz que tengan también»)
- Decisión: las 32 métricas de los puestos que decían «umbral pendiente» tienen un umbral inicial, marcado «inicial (D-047)» en `tools/org_data/agentes.py`, y una prueba impide volver a dejar una métrica sin umbral. Donde fijar una cifra absoluta sería inventarla (coste por caso en euros), el umbral es relativo a un dato que fija otro (el presupuesto del Director financiero). Los umbrales del examen del CEO y de IA siguen sujetos a la decisión del umbral del examen del 22/01/2027, que puede cambiarlos.
- Motivo: sin umbral una métrica no sirve para decidir nada (docs/34 §6.3).
- Riesgo: son objetivos de partida, no medidas: se revisan con el primer mes de datos reales de cada uno.
- Estado: aprobada por Juan el 05/12/2026.

## D-048 — Mejoras de la fase 1 y examen a ciegas de los puestos
- Fecha: 2026-12-05 (Juan)
- Decisión: (1) cada puesto activo añade a su ficha un ejemplo relleno por plantilla (con una versión débil y otra fuerte), frases de estilo y listas de comprobación de su oficio, y cubre los huecos concretos que la comparativa con Agency Agents encontró (docs/34 §6.2: pruebas de seguridad por categoría, cadena de suministro, escala de gravedad con ejemplos, plazo por paso, inventario de limpieza, cuadro de indicadores con fórmula, previsión de caja a 13 semanas, prueba de estrés de los temas ganadores, deriva del modelo…); se marca `revision="fase-1.1"`. (2) La oficina pasa al agente toda la rúbrica del puesto, no solo la misión y las reglas: hasta hoy los agentes de la oficina no recibían las plantillas ni el escalado de la fase 1. Esos campos entran en la huella de cada versión de instrucciones. (3) **Examen a ciegas**: para cada puesto, tres encargos inventados (dos normales y una trampa) con criterios escritos sin mirar las fichas; cada encargo lo resuelve un subagente que solo ve las instrucciones de antes de la fase 1 y otro que solo ve las de ahora; un tercer subagente corrige las dos salidas sin saber cuál es cuál. La clave que lo dice solo está fuera del repositorio hasta revelarla (antes de generar se guarda su huella). Herramienta: `tools/examen_puestos.py`; la nota entra en el historial de versiones con `varios.agentes.versiones examinar`. Plan y tareas: `docs/35-fase1-mejoras.md`.
- Motivo: la rúbrica medía la ficha, no lo que el agente entrega (docs/34 §6.3), y Juan pidió comprobar que un puesto revisado entrega mejor trabajo.
- Límites: el generador y el corrector son el mismo modelo (Claude); los criterios los escribe una tanda que conoce el proyecto; tres casos por puesto son pocos para afirmar nada fuera de esos casos. El informe lo dirá. Activar una versión sigue siendo de un socio (D-036).
- Estado: aprobada por Juan el 05/12/2026.

## D-049 — Validador de XML para la remesa SEPA
- Fecha: 2026-12-09 (Claude, a petición de Juan: «déjalo perfecto para cuando lo tengamos»)
- Decisión: validar la remesa pain.008.001.02 contra el XSD oficial con la librería `xmlschema` (Python puro, licencia MIT), declarada como dependencia opcional del programa de centros. Mientras el XSD no esté en `docs/fuentes/sepa/`, la validación se salta y lo dice.
- Motivo: sin validar, el banco puede rechazar la remesa; la librería estándar de Python no valida contra un XSD. Frente a `lxml`, `xmlschema` no tiene partes compiladas, lo que simplifica el instalador.
- Riesgo: una dependencia más que mantener.
- Preparado (09/12/2026, G2): declarada como opcional (`[project.optional-dependencies] sepa = ["xmlschema>=4"]`), sin instalar en el núcleo; `centros/sepa_esquema.py` la usa solo si está, y `docs/fuentes/sepa/README.md` dice cómo activarla.
- Estado: aprobada por Juan el 11/12/2026.

## D-050 — Clínicas y centros se da por terminado; se pasa a Oficios
- Fecha: 2026-12-09 (Juan: «vamos a dar por acabado … clínicas y centros, y vamos ya con lo segundo»)
- Decisión: la fase A de `servicios/PLAN-NOCHES.md` se cierra cuando acaben las tareas de la noche del 9 al 10/12 (Fit auditado, SEPA y VERI*FACTU listos para enchufar). Lo que depende de fuera queda apuntado y no bloquea pasar a Oficios: el XSD de SEPA, los PDF de VERI*FACTU de la AEAT, la declaración responsable, la revisión legal y fiscal y la revisión humana P5. Esto sustituye la «puerta para pasar a Oficios» del 04/12.
- Riesgo: P5 (que una persona mire los programas como cliente exigente) no está hecha; se vende sin esa mirada hasta que Juan la haga.
- Estado: aprobada por Juan el 09/12/2026.

## D-051 — Orden de los programas de Oficios
- Fecha: 2026-12-09 (Claude, a petición de Juan: «dime qué tocaría»)
- Decisión: Taller → Reformas → Alojamientos → Concesionario.
- Motivo: Taller reutiliza más de lo hecho en centros (clientes, agenda, firma en la tablet, caja, avisos) y no depende de formatos oficiales salvo VERI*FACTU; además sus peritaciones tocan seguros, el sector del proceso de referencia. Reformas necesita IA para el presupuesto (complementos); Alojamientos depende de SES.Hospedajes (formato de Interior) y de Airbnb y Booking; Concesionario, de los correos de subastas y del REBU.
- Añadido el 11/12: el Taller es un **perfil del programa de centros** (mismo núcleo e instalador), no un programa aparte.
- Estado: aprobada por Juan el 11/12/2026.

## D-052 — El programa de centros funcionará como VERI*FACTU (remitiendo a la AEAT)
- Fecha: 2026-12-09 (Claude, tanda nocturna G3)
- Decisión: cuando se encienda VERI*FACTU, el programa remitirá cada registro a la AEAT (sistema «VERI*FACTU», RRSIF art. 16) en vez de funcionar como «NO VERI*FACTU». Hasta entonces la cola de envío existe y está apagada.
- Motivo (hecho, del BOE): un sistema que remite se presume que cumple por diseño el art. 8 del Reglamento, no tiene que firmar los registros (RRSIF art. 16.3) y no le aplican el registro de eventos ni varias comprobaciones (Orden HAC/1177/2024, art. 3). Sin remitir hay que firmar cada registro con XAdES y un certificado cualificado (Orden art. 14) y llevar los eventos (art. 9). Hipótesis: para un centro pequeño es más sencillo dar el certificado una vez que mantener firma y eventos.
- Riesgo: hace falta el certificado electrónico del centro (o representación, Orden art. 5) y conexión; si falla, el programa reintenta cada hora y avisa de cuántos faltan (art. 16.4). Una vez se remite, se sigue hasta el 31/12 de ese año (Orden art. 17).
- Preparado (09/12/2026, G3): los dos modos comparten registros, cadena y huella; el registro de eventos está hecho por si se elige no remitir. Ver `docs/fuentes/aeat/README.md`.
- Estado: aprobada (Juan, 30/12/2026, en el chat: «acepto todo»). Encenderlo sigue pidiendo el certificado del centro, el visto bueno del asesor fiscal y la declaración responsable.

## D-053 — Servicios a medida como familia propia
- Fecha: 2026-12-10 (Claude, tanda nocturna G6, a petición de Juan)
- Decisión (propuesta): diez trabajos por encargo con alcance cerrado en `servicios/a-medida/` (automatizaciones, lectura de documentos, dos asistentes, paneles, calculadoras, webs pequeñas, documentos y presentaciones, formación del art. 4 y puesta en marcha de la IA de empresa), con tres filtros: solo lo que reutiliza algo nuestro, alcance cerrado por escrito y que sirva de puerta a la consultoría por fases. Un agente que actúa en un proceso del cliente no es a medida: es un piloto.
- Motivo: es lo que piden las pymes del estudio de Álvaro y lo que vende el competidor además de sus programas; casi todo ya lo hemos hecho para nosotros.
- Riesgo: dispersión frente al proceso de referencia (D-011) y Oficios (D-050); parecernos a una agencia de automatización. Si en seis meses no trae ningún diagnóstico, se replantea.
- Sin precios ni duraciones medidas: precios «[POR CONFIRMAR]» (Álvaro) y duraciones como hipótesis.
- Estado: aprobada (Juan, 30/12/2026, en el chat: «acepto todo»). Se empieza solo por formación y puesta en marcha. Los precios los pone Álvaro.

## D-054 — Hostelería como familia nueva y su lugar en el orden
- Fecha: 2026-12-13 (Claude, tanda nocturna H1, a petición de Juan: «hostelería es muy importante»)
- Decisión (propuesta): familia nueva `servicios/hosteleria/` para bares, cafeterías, restaurantes y grupos pequeños, como **otro perfil del programa de centros** (D-041 y D-051), que va **al lado del TPV** y no lo sustituye: carta con alérgenos, escandallo y pedido a proveedor, APPCC del día, turnos y registro de jornada, reservas por teléfono. Sin TPV, sin delivery y sin reservas online (fase E, D-044). Lista en `servicios/hosteleria/TERMINADO.md` (HO1 a HO23, HP1 a HP5).
- Lugar en el orden (propuesta de Claude): **después de cerrar el Taller (noche 11) y antes de Reformas**, porque reutiliza más que Reformas (que necesita IA para el presupuesto) y sus reglas son fijas y leídas (RD 126/2015, RD 1021/2022, RD 1086/2020, ET art. 34). Alternativa: al final de Oficios, sin cambiar D-051. El registro de jornada se construiría como pieza común del núcleo, porque obliga a cualquier negocio con empleados (ET art. 34.9).
- Motivo: lo que la ley obliga a tener por escrito (alérgenos, APPCC, jornada) no lo hace ningún TPV de los leídos y hoy suele ir en papel; ahí no competimos con nadie de frente.
- Riesgo: márgenes estrechos y rotación del sector; el TPV ya instalado manda; los grupos del estudio de Álvaro piden sobre todo reservas online y reseñas, que no podemos dar sin la fase E; no hay competidor que copiar; cambia un orden aprobado (D-051) y resta tiempo al proceso de referencia (D-011). Todo es hipótesis hasta hablar con dos o tres dueños.
- Sin precios: [POR CONFIRMAR] (Álvaro).
- Estado: aprobada por Juan el 14/12/2026 como perfil del programa de centros, al lado del TPV. **Cambio del 14/12 a las 19:12 (Juan: «Hostelería lo último»): va al final de Oficios, después de Concesionario.** El orden queda Taller → Reformas → Alojamientos → Concesionario → Hostelería. Siguen abiertos los puntos 3 a 8 del plan de PLAN-NOCHES.

## D-055 — Los siete puestos en reserva se completan y se activan
- Fecha: 2026-12-14 (Juan en el chat, 22:58: «acaba todos esta noche»; elige «completarlas y activarlos» para los puestos en reserva)
- Decisión: los siete puestos que D-026 dejó en reserva (`admj`, `conta`, `sal`, `ase`, `fnz`, `ind`, `logi`) pasan a tener ficha completa al nivel `fase-1.1` de los 22 activos (D-048) y pasan a **activos**. Los cinco fusionados (`dec`, `val`, `cont`, `fin`, `cump`) siguen fusionados: su trabajo ya lo hacen otros puestos. `cfo` sigue siendo el jefe de Administración (D-046); `admj` y `conta` dependen de él.
- Cómo: tandas en la rama `fase-1-mejoras` (docs/35, tareas Y1 a Y8). Cada uno pasa un examen propio solo de su ficha nueva frente a criterios escritos sin leerla (no hay versión anterior que comparar, así que no hace falta clave). Ninguna versión se pone en servicio sin nota, con todas las trampas detectadas y con el visto bueno de Juan por escrito (D-036).
- Motivo: Juan quiere la oficina completa.
- Riesgo: 29 puestos activos con 0 clientes; los cinco expertos de sector no tienen todavía un proceso del catálogo que los use, así que su examen mide el oficio, no un trabajo real. Más puestos que mantener y examinar cuando cambien las reglas. Cambia D-026.
- Estado: aprobada por Juan el 14/12/2026 (respuesta en el chat).

## D-056 — El proceso de referencia corre sobre la base de datos con una sola fuente de reglas
- Fecha: 2026-12-19 (P0, tanda referencia)
- Decisión (propuesta): (1) las reglas del encargo que hoy están dos veces, en el motor en memoria (`procesos/motor.py`) y en el repositorio de la base de datos, pasan a funciones puras en `src/varios/procesos/reglas.py`, que usan los dos; las transiciones siguen saliendo solo de `processes/definitions/`. (2) El estado vive solo en PostgreSQL: no hay cola ni estado en memoria que se pierda al reiniciar. (3) Las tareas de un encargo se crean a partir de una definición de proceso (`apertura-siniestro.json` para el proceso de referencia) con una clave de idempotencia determinista por encargo y paso, de modo que repetir la creación no duplica nada. (4) Toda capacidad pasa por una puerta que revalida en el servidor y escribe en `uso_herramienta`, también lo bloqueado; las que necesitan aprobación quedan ligadas a la huella de los parámetros exactos. La lista cerrada es doble (P3): el paso de la definición dice qué capacidades pide y la tabla `permiso_capacidad` qué tiene permitido cada cliente; la aplicación solo la lee. (5) Pausa y parada (P4): la primera llamada a una capacidad con aprobación pide la aprobación ligada a la tarea, a la capacidad y al SHA-256 de los parámetros validados, y pone la tarea en `needs_approval`; de ahí solo se sale decidiendo esa aprobación (una persona del mismo cliente, con rol de aprobación, que no la pidió ni es autora del encargo): aprobada vuelve a marcha y la capacidad se ejecuta una sola vez (`aprobacion.usada_en`, con la fila bloqueada; repetir devuelve la salida guardada), rechazada cancela la tarea, caducada escala el encargo. Otros parámetros piden otra aprobación. La parada es una tabla `parada` (por cliente o por capacidad, con RLS; la aplicación no borra ni reescribe, solo puede quitarla con motivo) que ponen y quitan solo personas con rol de aprobación; con ella puesta la puerta bloquea antes de mirar nada más (también lo ya aprobado) y, si es de todo el cliente, no se crean tareas ni un agente mueve nada. Tras el repaso P5: la aprobación solo vale en la versión del encargo en que se dio y se gasta al intentar ejecutar, salga bien o no (lo que no consta que saliera bien no se repite sin una persona), y el intento se confirma en la auditoría en una transacción propia antes de llamar, para que un corte no lo borre (repaso del 20/12); la puerta bloquea la tarea antes de comprobar y comparte un cerrojo con la parada. Detalle en `docs/39-proceso-referencia.md`.
- Motivo: CLAUDE.md («código fijo para reglas»; una sola fuente de verdad) y la Guía v1.4 §4 y §5 (gateway, denegar por defecto, aprobación vinculada al payload exacto, kill switch). Con las reglas copiadas, cada arreglo de repaso hubo que hacerlo dos veces (28 y 29/11).
- Alternativas descartadas: una librería de workflows o de colas (Temporal, Celery, Prefect): tecnología nueva que el piloto no necesita con 20 casos; dejar el motor en memoria como está (las pruebas del Control B no probarían el camino que usa la API).
- Riesgo: el cambio toca código ya probado. Mitigación: las pruebas actuales de `test_motor.py` y `tests/db/` no se cambian y tienen que seguir en verde.
- Estado: aprobada (Juan, 30/12/2026, en el chat: «acepto todo»). Sin tecnología nueva.

## D-057 — Presupuestos para autónomos, como perfil del programa de centros
- Fecha: 2026-12-22 (B0, tanda presupuestos)
- Decisión (propuesta): Presupuestos se construye como **perfil `autonomo` del programa de centros** (familia nueva `empresas`, módulo `presupuestos`), no como programa aparte. Reutiliza clientes, agenda, banco de precios («Tarifas»), firma y huella del documento; el presupuesto en sí es un módulo propio, `presupuestos.py`, porque el de obra depende de obras, capítulos y mediciones. El perfil no emite facturas ni tickets ni cobra: lo impide el servidor. El PDF se escribe con código propio de la librería estándar, sin librería nueva.
- Motivo: es lo reversible. Un solo instalador, copias, cifrado y permisos ya probados; si más adelante conviene un programa aparte, el módulo y sus tablas (`pres_*`) no dependen de las de los otros sectores.
- Alternativa: programa aparte, más ligero y sin nada de centros. Habría que repetir instalador, copias, PIN y permisos.
- Riesgo: el programa crece (12 perfiles) y un autónomo que solo quiere presupuestos instala un programa local para algo que Holded, Billin o STEL Order dan en la nube, con móvil y factura. La parte difícil de defender al venderlo es esa, no la técnica.
- Sin precios: [POR CONFIRMAR] (Álvaro).
- Estado: aprobada (Juan, 30/12/2026, en el chat: «acepto todo»). El precio lo pone Álvaro.

## D-058 — Cómo se ejecuta y se guarda el proceso del siniestro
- Fecha: 2026-12-22 (Q0 a Q8, tanda referencia; sobre D-056, que sigue en propuesta)
- Decisión (propuesta): (1) Las tareas las ejecuta un **ejecutor sobre PostgreSQL** (`FOR UPDATE SKIP LOCKED` y un plazo por intento), sin cola ni tecnología nueva. (2) La **especificación es la base de datos**, no el motor en memoria. (3) Lo que saca el modelo, lo que proponen las reglas y lo que decide la persona van en **tablas separadas que la aplicación no puede cambiar ni borrar**. (4) **No se guarda ningún texto libre del modelo** sobre un mensaje, y con daños personales se borra el mensaje (D-024). (5) El siniestro se anota en el libro **al revisarlo**, no al final (RD 287/2021, art. 15 c: «tan pronto sean conocidos»). (6) **Quien revisa no aprueba** la apertura ni la entrega. (7) Un siniestro **no lo cierra una máquina**: si el CEO dice RECHAZAR, pasa a una persona.
- Motivo: que se pueda reconstruir cada caso, que un corte no abra dos partes y que un dato de salud no quede donde no se puede quitar. Los puntos 4 y 7 salen del repaso de seguridad (Q8).
- Alternativas descartadas: una cola (Celery, Temporal), por lo mismo que en D-056; guardar la frase del modelo sobre datos que no casan, que ayudaría al tramitador pero puede llevar un dato de salud; anotar el libro en el último paso, que deja fuera los partes rechazados.
- Riesgo: (6) obliga a dos personas en cada correduría; (4) obliga al tramitador a volver al canal original cuando hay heridos. Falta decidir qué proceso lanza el ejecutor para todos los clientes.
- Estado: aprobada (Juan, 30/12/2026, en el chat: «acepto todo»).

## D-059 — empresa-IA es la parte de servicios de Esclusa y su oficina oficial
- Fecha: 2026-12-23
- Decisión: la marca es **Esclusa** y tiene tres partes: aprender, los proyectos de Juan y los **servicios**. La parte de servicios **es** lo que se construye en este repositorio: los servicios, los programas, el proceso de referencia y los agentes. Esta es la **oficina oficial de Esclusa**; empresa-IA queda como nombre interno del repositorio. «Varios» deja de usarse como nombre (sustituye a D-007 y cierra M-002). Todo lo que se vea lleva el diseño real de esclusa.eu; los valores están en `docs/40-esclusa-y-empresa-ia.md`. **esclusa.eu sigue funcionando como hasta ahora:** no se cambia desde aquí.
- Lo que no cambia de nombre: el paquete de código `src/varios`, las variables `VARIOS_*`, la carpeta `web/varios` y el espacio de cliente «Varios» de la semilla. No los ve nadie de fuera y cambiarlos rompería migraciones, pruebas y configuración sin ganar nada. Los registros, informes y decisiones anteriores se quedan como se escribieron.
- Motivo: una sola marca; Esclusa ya tiene dominio, web, diseño y público.
- Alternativas descartadas: seguir con «Varios» (dos marcas para lo mismo, M-002); un nombre nuevo (empezar de cero).
- Riesgos sin resolver, para los socios: (1) el dominio y las páginas legales de esclusa.eu están a nombre de Juan como persona física: si Esclusa es también el negocio de los dos, hay que escribir de quién es la marca y qué pasa si uno se va. (2) La web dice hoy que no se ofrecen servicios (decisión de Juan del 25/11): hay que elegir cómo se enseña el negocio antes de vender. (3) No consta una búsqueda de anterioridades de «Esclusa» en la OEPM ni en la EUIPO.
- Estado: aprobada por Juan el 23/12/2026 en el chat («hablándolo con mi socio, empresa-IA va a ser parte de esclusa.eu»; «tiene que ser todo esto que estamos montando […], que esta sea la oficina oficial de Esclusa»).

## D-060 — La oficina se ve como un edificio abierto con los 34 agentes, y sus secciones son páginas
- Fecha: 23/12/2026
- Decisión: la oficina se abre en el edificio 3D (`oficina/viva.js`), con una planta por departamento y los 34 agentes a la vista, incluidos los 12 en reserva o fusionados (D-026), que siguen sin recibir trabajo. Solo se enseñan conversaciones y trabajos reales: se quitaron las repeticiones y los ejemplos a petición de Juan (24/12/2026). Las secciones dejan de ser ventanas y pasan a página completa con barra lateral. Sustituye la vista de D-034.
- Motivo: Juan la pidió «súper moderna, realista», con todos los agentes y viendo cómo hablan entre ellos; y el tablero de Encargos montaba unas columnas sobre otras.
- Caras y nombres: cada agente tiene un nombre y un retrato realista hechos con IA (Picsart, modelo Nano Banana Pro). No son personas reales, tampoco el CEO digital (Elena Vidal). Encima de los agentes salen los dos cofundadores, Juan Álvarez-Rendueles y Álvaro Vivas, con las fotos que dio Juan: son personas, no agentes, y no reciben encargos. La página de Agentes lo dice (Reglamento de IA, art. 50). El puesto sigue siendo lo que usa el CEO para repartir.
- Impacto: `oficina/index.html`, `oficina.css`, `viva.js`, `caras.webp`, `retratos/`. Sin librerías nuevas.
- Estado: pedida por Juan el 23/12/2026 en el chat; resultado aprobado (Juan, 30/12/2026, en el chat: «acepto todo»).

## Decisiones pendientes (con fecha límite)
| Decisión | Quién | Antes de |
|---|---|---|
| Acuerdo entre socios: roles, horas, reparto, salida | Los dos | 22/11/2026 |
| Plan de Claude | Juan | 22/11/2026 |
| Proceso de referencia (por defecto: siniestros en corredurías) | Los dos | 22/11/2026 |
| Forma jurídica y facturación | Álvaro, con gestor | 08/01/2027 |
| Umbral de acierto del examen | Los dos | 22/01/2027 |
| Precio del diagnóstico y del piloto | Los dos | 29/01/2027 |
| Alojamiento de la demo y región de datos | Juan | 05/02/2027 |
| Nicho comercial para salir a vender | Los dos | 12/02/2027 |
| Proveedor de identidad para producción | Juan | Antes de L2 |

## D-061 — La oficina enseña también lo que se hace en los chats y en las tareas programadas
- Fecha: 23/12/2026
- Decisión: todo trabajo de Esclusa que Claude haga fuera de la oficina se apunta en su base de datos con el origen a la vista («Desde un chat con Claude» o «Tarea programada»), por pasos y con su resultado, como dice `docs/41-oficina-al-dia.md`. La página lo enseña y nunca lo ejecuta.
- Motivo: Juan pidió que las tareas de los chats, las programadas y las nocturnas se vean ahí y estén siempre al día.
- Riesgo: depende de que cada sesión lo apunte; si una se corta, la tarjeta se queda «Sin noticias desde…». La oficina tiene invitados de fuera: por eso las reglas de qué no se escribe.
- Estado: pedida por Juan el 23/12/2026 en el chat; resultado aprobado (Juan, 30/12/2026, en el chat: «acepto todo»).

## D-062 — Gestión para autónomos, como perfil propio sobre la facturación común
- Fecha: 2026-12-24 (GT0, tanda 1)
- Decisión (propuesta): (1) Gestión es un **perfil nuevo, `gestion`, del programa de centros**, en preparación, con los módulos de Presupuestos y uno propio. El perfil `autonomo` sigue sin facturar (D-057). (2) Las facturas son las **comunes** (`facturacion.py`), con sus series y rectificativas; se amplían para llevar **varios tipos de IVA en una factura**, en una tabla aparte y sin cambiar las que ya existen. (3) Se entregan **libros** para la gestoría con las columnas de la Orden HAC/773/2019; **no se calculan los modelos 303, 130 ni 111**. (4) Nada se emite, reclama ni manda solo.
- Motivo: del presupuesto aceptado a la factura está el valor, y ya hay series, firma, clientes y copias probados. Dos perfiles separan a quien solo presupuesta, que no necesita una herramienta de facturación con sus obligaciones.
- Alternativas descartadas: añadirlo al perfil `autonomo` (Presupuestos dejaría de poder venderse sin VERI*FACTU); una factura por cada tipo de IVA (el cliente firmó un presupuesto y recibiría dos facturas); un programa aparte (repetir series, copias, cifrado y permisos).
- Riesgo: ampliar la facturación común toca lo que usan trece perfiles; por eso va primero, sola y sin cambiar pruebas. El de negocio pesa más: los programas conocidos son de móvil y nube, con foto del recibo, y este vive en un ordenador. **Antes de invertir más allá de GT4 conviene enseñárselo a dos o tres autónomos.**
- Lo que falta y no es código: asesor fiscal (seis preguntas en `servicios/empresas-y-autonomos/gestion/normativa.md`), VERI*FACTU y la declaración responsable, y el precio, que pone Álvaro.
- Estado: aprobada (Juan, 30/12/2026, en el chat: «acepto todo»). Sin tecnología nueva. Siguen pendientes las seis preguntas al asesor fiscal y el precio (Álvaro).

## D-063 — Lo que se pide se entrega hecho: Calidad mejora, no frena
- Fecha: 24/12/2026
- Decisión: en la oficina, Calidad repasa cada entrega una sola vez. Si ve algo grave o la media baja de 4, el agente lo corrige una vez y se entrega en cualquier caso, terminado y sin pedir un OK. El socio pide cambios desde la propia entrega. Los agentes hacen el trabajo con las fechas del encargo, eligen lo razonable cuando falta un detalle y no convierten dudas en preguntas. Los vídeos e imágenes, que la página no puede hacer, pasan a la tarea programada «Producción». Cambia D-019.
- Motivo: Juan: «quiero que lo que se pida se haga […], calidad siempre lo rechaza y al final nunca se acaba haciendo nada». El 24/12, su encargo de reels dio siete vueltas entre el jefe comercial y Calidad sin entregar nada: la entrega se cortaba por larga y la rúbrica exigía un 4,5 sin un solo fallo medio.
- Lo que no cambia: nada se envía, publica, paga ni firma solo; no se inventan datos; la rúbrica de entregables a clientes (`src/varios/calidad/rubrica.py`) y la matriz de aprobaciones (docs/14) siguen igual.
- Riesgo: llegarán entregas con algún fallo que antes se habría parado. Mitigación: la nota y los fallos que vio Calidad quedan a la vista en cada entrega.
- Estado: pedida por Juan el 24/12/2026 en el chat; resultado aprobado (Juan, 30/12/2026, en el chat: «acepto todo»).

## D-064 — Un centro de mando por departamento, dentro de Proyectos
- Fecha: 24/12/2026
- Decisión: Proyectos abre con los siete departamentos. Cada uno tiene Inicio, Trabajo, Equipo, Archivos y Decisiones; Comercial suma Redes (calendario por semana y mes, agenda y vídeo con su texto para descargar), YouTube y Estadísticas. El modelo es el centro de control de Banderín. Solo se enseñan datos reales: lo que no hay, lo dice.
- Instagram de Esclusa: cuatro reels por semana con el motor y el método de `interno/instagram/motor` del repositorio esclusa.eu. Otto, de vez en cuando y sin generar imágenes nuevas.
- Motivo: Juan quiere impulsar Esclusa en Instagram y verlo todo en un sitio.
- Riesgo: resta tiempo al proceso de referencia (D-011), y los créditos de voz se comparten con Banderín. Las cifras se leen del panel de Instagram, a mano, una vez por semana.
- Impacto: `oficina/centros.js` (nuevo), `oficina/index.html`, `oficina.css`; colecciones `piezas`, `youtube`, `estadisticas`, `archivo` y `esperan`.
- Estado: pedida por Juan el 24/12/2026 en el chat; resultado aprobado (Juan, 30/12/2026, en el chat: «acepto todo»).

## D-065 — Todo encargo acaba en un archivo final; lo que hay que construir pasa al taller
- Fecha: 24/12/2026
- Decisión: (1) un encargo de trabajo se entrega siempre en archivo final (.xlsx, .docx, .pptx o diagrama), sin sello de borrador; solo se queda en texto lo que es una pregunta o un mensaje para pegar. (2) Antes de entregarlo, un repaso fijo por código comprueba el archivo (fórmulas, hojas citadas, secciones vacías) y el agente arregla lo que falle. (3) Lo que hay que programar (automatizaciones, conexiones, herramientas) entra en la cola del taller, que lo construye y lo prueba en una sesión de Claude y lo deja en Archivos con sus instrucciones. (4) Archivos se ordena por clase. (5) Los vídeos se hacen y se programan dentro de Instagram una vez por semana, el domingo por la noche, no a diario.
- Motivo: Juan: «que no sean nada borradores, que sea todo versión final […] que pida una automatización, pues esa automatización se haga y me la deje en X sitio de forma organizada».
- Lo que no cambia: lo que falte por saber se marca como [POR CONFIRMAR] y la portada lo avisa; nada se envía, paga ni firma solo; nada que construya el taller se enciende con datos reales sin un OK.
- Riesgo: sin el sello de borrador es más fácil mandar fuera algo sin leerlo. Mitigación: el aviso de datos por confirmar y la nota de Calidad.
- Estado: pedida por Juan el 24/12/2026 en el chat; resultado aprobado (Juan, 30/12/2026, en el chat: «acepto todo»).

## D-066 — Facturas de proveedores, como módulo de Gestión y con el lector apagado
- Fecha: 25/12/2026 (E3, tanda de las 14:20)
- Decisión (propuesta): (1) las facturas de proveedores son el módulo `facturas` del programa de centros, que hoy necesita Gestión: lo que se apunta es un gasto de los de siempre. (2) Entran arrastradas o desde una **carpeta vigilada** al lado de la de archivos; el programa la lee y no mueve ni borra nada. (3) **Nada se apunta sin una persona y sin cuadrar** con el total del papel. (4) El lector con IA queda enchufable y **apagado**, como en Presupuestos (D-057): rellena el formulario, no ve ni decide nada más, y si su respuesta no tiene la forma pedida se tira.
- Motivo: la bandeja, el cuadre y los repetidos valen sin IA. Encender un lector saca del ordenador documentos con datos de terceros: pide proveedor, coste y contrato de encargado.
- Alternativas descartadas: un programa aparte (repetir proveedores, gastos, copias y permisos); apuntar solo lo que cuadra (un total mal leído también puede cuadrar); leer Facturae o UBL sin la especificación delante.
- Riesgo: sin lector ni factura electrónica ahorra poco tecleo, que es lo que promete el competidor. No debería venderse como «se leen solas».
- Sin tecnología nueva.
- Estado: aprobada (Juan, 30/12/2026, en el chat: «acepto todo»). El lector con IA sigue apagado.

## D-067 — La factura electrónica se lee con código propio, y Facturas se puede tener suelto
- Fecha: 25/12/2026 (E3, tanda de las 16:20)
- Decisión (propuesta): (1) Facturae 3.2, 3.2.1 y 3.2.2 y las facturas UBL 2.1 se leen con la biblioteca estándar de Python, sin IA y sin librerías nuevas. (2) Lo leído **rellena y avisa; apunta una persona**, como en D-066. (3) No se comprueba la firma ni se valida contra el esquema, y la pantalla lo dice. (4) Un XML es un archivo de fuera: se rechaza si lleva DOCTYPE, si es desmesurado o si no es una factura conocida, y se puede bajar pero nunca se abre dentro del programa. (5) Hay un perfil `facturas` (módulos `gestion` y `facturas`, sin presupuestos) para venderlo suelto, **sin activar**.
- Motivo: el archivo ya trae los datos en su sitio, así que no hace falta IA, ni sacar documentos del ordenador, ni contrato de encargado. Quien solo quiere ordenar sus facturas no necesita presupuestos.
- Alternativas descartadas: una librería de Facturae (otra dependencia para copiar unos veinte campos); apuntar solas las que cuadran (una que va a nombre de otro también cuadra); un programa aparte.
- Riesgo: no se ha probado con ninguna factura de verdad. Antes de cobrarlo, veinte archivos de emisores distintos.
- Sin tecnología nueva. Lo leído: `servicios/empresas-y-autonomos/facturas/normativa.md`.
- Estado: aprobada (Juan, 30/12/2026, en el chat: «acepto todo»). El perfil suelto sigue sin activar hasta decidir precio.

## D-068 — El paquete instalable: una carpeta con su propio Python
- Fecha: 27/12/2026 (N1, tanda de las 23:20)
- Decisión (propuesta): (1) lo que se le da a un cliente es una carpeta (en el Mac, una aplicación) con **Python ya hecho** para su sistema ([python-build-standalone](https://github.com/astral-sh/python-build-standalone)), las bibliotecas fijadas con su huella y el programa. (2) Se abre con doble clic: un lanzador propio enciende el programa, abre el navegador y deja una ventana pequeña para apagarlo y para dejar entrar a las tablets. (3) Los datos van aparte, en la carpeta de datos del usuario; actualizar es cambiar la carpeta. (4) En Windows, el `.exe` es el lanzador que ya usa pip (distlib), sin compilar nada.
- Motivo: es lo único que se construye **para los tres sistemas desde cualquier ordenador**, sin compilar y sin depender de GitHub, que hoy no pasa trabajos. Lo que se ejecuta es el mismo código que pasan las pruebas.
- Alternativas: **PyInstaller**, lo más conocido, pero hay que construir en cada sistema (haría falta un Windows) y sus ejecutables sin firmar los marcan a menudo los antivirus. **Briefcase**: instaladores de verdad, con la misma pega de construir en cada sistema. **Tauri** (lo que parece usar el competidor): ventana propia y poco peso, a cambio de aprender Rust y de llevar Python aparte igualmente. **Docker**: fuera, nadie lo instala en un taller. Las pegas de PyInstaller, Briefcase y Tauri son lo que sabemos de ellos; no se han probado esta noche.
- Riesgo: sin firma, Mac y Windows avisan al abrirlo, y firmar cuesta dinero cada año. El código va a la vista. Actualizar es a mano. Los Mac con Intel se quedan fuera. **En un Mac no se ha ejecutado nunca**, y en Windows solo con Wine.
- Tecnología nueva: python-build-standalone (la distribución de Python que usa uv) y `tzdata` en Windows, que no trae las zonas horarias. Ninguna biblioteca nueva en el programa.
- Estado: aprobada (Juan, 30/12/2026, en el chat: «acepto todo»). Cómo se construye y se prueba: `servicios/clinicas-y-centros/instalador/README.md`. Falta probarlo en un Mac y un Windows de verdad.

## D-069 — Clubes, familia nueva de Servicios: pádel, tenis y golf
- Fecha: 30/12/2026 (chat con Juan)
- Decisión: abrir `servicios/clubes/` con cuatro tipos de club (pádel, tenis, los dos y golf) y hacerlo por fases. La primera es una demo en el navegador con el club en 3D visto desde arriba, WhatsApp simulado y datos inventados. En golf, la posición de cada partida se calcula con la hora de salida y el ritmo, y la corrige el marshal; no hay GPS.
- Motivo: lo pidió Juan, después de ver el sistema de turnos que otro ha hecho para un complejo de pádel.
- Alternativas: una foto fija con recuadros encima, como en ese vídeo. Es más barata, pero no cambia con la hora ni enseña a la gente jugando.
- Riesgo: abre otro frente antes del 12/02 (D-011, docs/44), y las reservas por internet piden un servidor y cuota mensual, que chocan con el pago único. Mitigación: parar tras la demo hasta hablar con un club.
- Tecnología nueva: ninguna. Three.js ya está en la oficina.
- Estado: pedida por Juan el 30/12/2026; las fases 3 a 6, por aprobar.

## D-070 — Cada petición tiene un tope de gasto de IA; sin poner otro, 0,50 €
- Fecha: 30/12/2026 (NX1, tanda de noche)
- Decisión propuesta: ninguna petición gasta en IA más que su tope, sumando todas sus llamadas y reintentos. Si otra llamada puede pasarlo, no se hace y sigue una persona. La cifra por defecto, 0,50 €. Un modelo de verdad sin precio puesto no se llama.
- Motivo: lo pedía la semana S4 y faltaba (docs/44). Un bucle o un mensaje raro no puede gastar sin que nadie lo vea.
- De dónde sale la cifra: de una cuenta, no de una medición. Lo más que puede costar leer una vez el más largo de los 50 casos es 0,07 € con un modelo de 3 € y 15 € por millón de tokens de entrada y salida, y 0,34 € con uno de 15 € y 75 €. **Son precios de ejemplo, no los de nadie.** Con el primero caben varios reintentos; con el segundo, casi ninguno. Hay que revisarla al medir con una IA de verdad.
- Alternativas: contar solo lo gastado y parar después (se pasa del tope con la última llamada); un tope en tokens (nadie sabe cuánto dinero es); un tope por cliente y mes, que hace falta también, pero no sustituye a este.
- Riesgo: si es bajo, paran en una persona casos que se habrían leído bien. Los fallos cuentan por lo más caro aunque no se cobren.
- Tecnología nueva: ninguna. Una tabla, `gasto_ia`.
- Estado: propuesta. Falta que los socios fijen la cifra.

## D-071 — Los documentos de cada cliente: el original no se cambia y lo acepta quien aprueba
- Fecha: 30/12/2026 (NX2, tanda de noche)
- Decisión propuesta: guardar el texto original de cada documento en PostgreSQL, sin que nadie pueda cambiarlo, y que solo se pueda buscar cuando lo acepta una persona con rol de aprobación. Si un detector avisa, tiene que ser otra distinta de quien lo subió. Quién lo lee se elige al subirlo: toda la empresa o solo quien aprueba.
- Motivo: lo pide la semana S7 (originales con huella y permisos, cuarentena y búsqueda con cita) y la Guía v1.4 (RAW se conserva como evidencia).
- Alternativas: la tabla `documento` de los mensajes (el mismo texto llegado como mensaje y como documento chocaría, y un siniestro se podría perder); guardar archivos en disco o en un almacén aparte (hará falta con PDF y fotos, que están fuera hasta el primer cliente); buscar por significado con IA (más caro, y sin ella ya hay cita exacta).
- Riesgo: con una sola persona que apruebe, un documento con aviso que suba ella se queda parado. Solo admite texto.
- Tecnología nueva: ninguna. Una tabla, `original`.
- Estado: propuesta.
