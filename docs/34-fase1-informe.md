# Fase 1 del mandato de agentes · Informe de cierre

Fecha: 05/12/2026. Rama `fase-1-agentes` (sin fusionar con `main`). Mandato: D-045 y [docs/32](32-mandato-agentes-analisis.md); lista de trabajo y registro de cada tanda: [docs/33](33-fase1-tareas.md). **Hecho** es lo comprobado en el repositorio o con una prueba; **propuesta** es lo que necesita a un socio.

## 1. Resumen

- **Hecho:** los 22 puestos activos de D-026 tienen la rúbrica de diez dimensiones completa y `revision="fase-1"`, y una prueba nueva impide cerrar la fase con alguno sin revisar. Los 5 puestos fusionados pasaron su trabajo a su destino y los 7 retirados siguen en reserva; no se ha borrado ninguna ficha.
- **Hecho:** la oficina y el cerebro muestran el estado de auditoría de cada puesto (activo, fusionado en…, en reserva) y la oficina ya no asigna trabajo a puestos fusionados ni en reserva.
- **Hecho:** `bash tools/comprobar.sh` en verde con 743 pruebas al cerrar F8 y con 796 tras fusionar `main` en la rama (comprobación final del 05/12, apartado 8).
- **Comparativa con Agency Agents (seis puestos, uno por departamento):** ganamos con claridad en seguridad, trazabilidad, colaboración, integración y mantenibilidad; perdemos en profundidad de plantillas y en métodos técnicos frente a los mejores perfiles de la referencia (Workflow Architect, Security Architect, Chief Financial Officer y Proposal Strategist).
- **Necesita a un socio:** aprobar y activar las 23 versiones de instrucciones propuestas (ninguna está activa), fijar 31 umbrales de métrica pendientes y revisar y fusionar la propuesta #26 (el conflicto de `DECISIONS.md` ya está resuelto, apartado 8).

## 2. Qué se ha hecho, tanda a tanda

| Tarea | Commit | Puestos | Qué quedó |
|---|---|---|---|
| F0 · Base | `c119078`, `25fddff` | `ceo` (modelo) | Análisis (docs/32), D-026 aprobada por Juan, D-045, esquema ampliado en `tools/org_data/agentes.py`, `tests/test_calidad_agentes.py`, referencia `referencias/agency-agents/` (MIT) fuera del cerebro |
| F1 · Dirección | `b7f342c` | `pmo` (absorbe `dec`), `bib` | RAID, control de paso, acta en cuatro partes, entradas de DECISIONS.md y análisis de opciones |
| F2 · Comercial | `42c27ce` | `comj` (absorbe `val` y `cont`), `pros`, `prop`, `exito` | Temas ganadores con prueba, matriz de requisitos, propuesta 50/50 con métrica firmada |
| F3 · Procesos | `69c2257` | `proj`, `dat`, `kpi` | Árbol de ramas por paso, contrato de traspaso, recuento cuadrado de datos, métrica atada a una decisión |
| F4 · Ingeniería 1 | `9f5add6` | `ingj`, `back`, `ia` | Dos opciones con lo que se sacrifica, defensa en profundidad entre clientes, un cambio cada vez con regresión |
| F5 · Ingeniería 2 | `20f2784` | `int`, `ops`, `ux` | Lista cerrada de herramientas, objetivo de servicio con margen de errores, accesibilidad con criterio WCAG |
| F6 · Calidad | `2ed9c07` | `calj`, `sec`, `leg` (absorbe `cump`) | «No cumple» por defecto, STRIDE más inyección de instrucciones, mapa obligación → control → evidencia |
| F7 · Administración y sectores | `55f942a` | `cfo` (absorbe `fin`), `prov`, `seg` | Coste unitario, pausa al 100 % del presupuesto, plan de salida de proveedor, excepciones de siniestro con reloj |
| F8 · Cierre | este commit | ninguno | Prueba de cierre, comparativa, oficina con estado de auditoría, este informe y comprobación de fusión |

**Cifras de los 22 puestos activos (hecho, contadas en `agentes.py`):** 95 plantillas de entregable (una por entregable, con apartados y criterio de aceptación), 109 casos de uso, 107 escalados con disparador, destinatario y entrega, 88 límites y 92 métricas, de las que 31 tienen el umbral pendiente con quién lo fija.

## 3. Archivos

- **Datos fuente:** `tools/org_data/agentes.py` (22 puestos revisados; los 12 fusionados o en reserva sin cambios salvo lo que absorben sus destinos).
- **Generados:** `knowledge/agentes/*.md`, `claude/habilidades/*.md`, `oficina/agentes.json`, `oficina/brain.json`, `knowledge/grafo/` y lo que genera `tools/org_gen.py`.
- **Versiones de instrucciones:** `processes/versiones-instrucciones/<puesto>.jsonl` (22 archivos).
- **Pruebas:** `tests/test_calidad_agentes.py` (rúbrica y cierre de fase) y `tests/test_auditoria_agentes.py` (D-026 y oficina).
- **F8:** `tools/agentes_gen.py` (estado de auditoría en `agentes.json`), `tools/brain_build.py` (estado de auditoría en `brain.json`), `oficina/index.html` (reparto y vista), este documento, `docs/33`, `docs/09` y `README.md`.

## 4. Decisiones

- **D-026** pasó a **aprobada** el 04/12/2026 (Juan, en F0). **D-045** está aprobada (encargo de Juan).
- No se ha registrado ninguna decisión nueva en la fase. Lo que algún puesto necesitaría y no tiene (por ejemplo, promptfoo para `ia`) se dejó fuera de la ficha y está apuntado en el registro de docs/33, no concedido.
- D-002 (especialistas por encargo) y D-006 (CEO limitado) se respetan: la prueba `test_ceo_limitado_por_d006` sigue en verde y los permisos de cada puesto salen solo de su ficha de conocimiento (`test_seguridad_sin_ampliar_permisos`).

## 5. Pruebas

| Comprobación | Resultado |
|---|---|
| `bash tools/comprobar.sh` al empezar F8 | Verde, 741 pruebas |
| `bash tools/comprobar.sh` al cerrar F8 | Verde, 743 pruebas (dos nuevas) |
| Nueva: `test_cierre_fase_1_todos_los_activos_revisados` | Verde: los 22 activos tienen `revision="fase-1"` |
| Nueva: `test_la_oficina_y_el_cerebro_conocen_el_estado_de_auditoria` | Verde: los 34 puestos llevan su estado en `agentes.json` y `brain.json`, los fusionados apuntan a un destino activo y la oficina conserva el filtro |
| Reparto de la oficina con Node (fuera de la batería) | Los fusionados van a su destino (`dec`→`pmo`, `val` y `cont`→`comj`, `fin`→`cfo`, `cump`→`leg`); los cinco expertos de sector en reserva, a `seg`; `admj` y `conta`, al CEO; 22 puestos en la lista que ve el CEO al repartir |
| Oficina en Chromium (fuera de la batería) | Sin errores de JavaScript; las 12 mesas fusionadas o en reserva salen atenuadas |
| Ensayo de fusión con `main` en una copia aparte | Con el conflicto de `DECISIONS.md` resuelto conservando las dos entradas y los generados regenerados, `comprobar.sh` en verde |

Ninguna prueba existente se ha cambiado ni relajado.

## 6. Comparativa de calidad frente a Agency Agents

**Cómo se ha hecho.** Un puesto por departamento, frente al perfil de la referencia que más se le parece, con las diez dimensiones de la rúbrica (docs/32 §3) y nota de 1 a 5: **1** no existe; **2** mencionado sin método; **3** presente pero genérico o incompleto; **4** concreto y aplicable; **5** concreto, con formato o umbral comprobable y sin huecos. Sectores (`seg`) queda fuera: la referencia no tiene un perfil de seguros comparable.

**Aviso sobre la nota.** La puntuación la ha puesto la misma tanda que conoce cómo se hicieron los puestos, así que puede ir inflada a nuestro favor. Propuesta: que un socio, o un revisor que no haya visto el trabajo, repita dos de las seis comparativas (sugerencia: `proj` y `sec`, las más ajustadas).

### 6.1 Notas

| Dimensión | `pmo` / Senior PM | `prop` / Proposal Strategist | `proj` / Workflow Architect | `ia` / AI Engineer | `sec` / Security Architect | `cfo` / Chief Financial Officer |
|---|---|---|---|---|---|---|
| Especialización | 4 / 2 | 4 / 5 | 4 / 5 | 5 / 2 | 4 / 5 | 4 / 4 |
| Diferenciación | 5 / 2 | 4 / 3 | 4 / 4 | 4 / 2 | 4 / 4 | 4 / 3 |
| Metodología | 4 / 2 | 4 / 5 | 4 / 5 | 5 / 2 | 4 / 5 | 4 / 4 |
| Entregables | 4 / 3 | 4 / 4 | 4 / 5 | 4 / 1 | 4 / 5 | 4 / 5 |
| Calidad | 4 / 2 | 3 / 3 | 3 / 4 | 4 / 3 | 4 / 4 | 4 / 5 |
| Seguridad | 4 / 1 | 5 / 2 | 4 / 3 | 5 / 3 | 5 / 4 | 5 / 3 |
| Trazabilidad | 5 / 2 | 5 / 2 | 5 / 4 | 5 / 1 | 5 / 2 | 5 / 3 |
| Colaboración | 5 / 1 | 5 / 1 | 5 / 4 | 5 / 1 | 5 / 3 | 5 / 1 |
| Integración | 5 / 1 | 5 / 1 | 5 / 2 | 5 / 1 | 5 / 2 | 5 / 1 |
| Mantenibilidad | 4 / 2 | 4 / 2 | 4 / 3 | 5 / 2 | 4 / 3 | 4 / 2 |
| **Total (de 50)** | **44 / 18** | **43 / 28** | **42 / 39** | **47 / 18** | **44 / 37** | **44 / 32** |

Primera cifra: nuestro puesto; segunda: la referencia. Referencias: `project-management/project-manager-senior.md`, `sales/sales-proposal-strategist.md`, `specialized/specialized-workflow-architect.md`, `engineering/engineering-ai-engineer.md`, `security/security-architect.md` y `specialized/chief-financial-officer.md`.

### 6.2 Qué tenemos mejor y qué peor, puesto a puesto

**Dirección · `pmo` frente a Senior Project Manager.** *Mejor:* la referencia es un generador de tareas para webs con Laravel y FluxUI; no tiene riesgos, decisiones, controles de paso ni escalado. Nuestro PMO exige evidencia para cada verde, lleva el RAID con dueño y fecha y prepara las decisiones con su fecha límite. *Peor:* la referencia dimensiona cada tarea (30 a 60 minutos) y cita literalmente el requisito en cada una; el nuestro no pide tamaño ni cita literal al convertir el plan en tareas (eso lo hace hoy `ingj`, sin regla de tamaño).

**Comercial · `prop` frente a Proposal Strategist.** *Mejor:* la referencia no tiene límites: nada sobre quién fija precios, quién envía ni qué pasa con un requisito legal o de seguridad; propone influir en el pliego antes de publicarse y usar el miedo a perder en la redacción, que no encaja con D-012 ni con la voz de Varios. Nuestro puesto no envía, no fija precios, escala lo legal y lo de seguridad y no marca un requisito como cumplido sin evidencia. *Peor:* su método es más fino: prueba de estrés de cada tema ganador (¿es de este cliente?, ¿se puede probar?, ¿un competidor podría decir lo mismo?), ejemplos de frase débil y fuerte, y revisión por rondas antes de entregar. Dos de nuestras cuatro métricas siguen sin umbral.

**Procesos · `proj` frente a Workflow Architect.** Es la comparación más ajustada. *Mejor:* nuestro puesto está atado a los procesos del catálogo, al techo de autonomía (D-027), a Legal y a Seguridad con disparadores concretos, y decide qué automatizar con un dictamen; la referencia no trata la aprobación humana. *Peor:* la referencia es más exigente en el detalle de cada paso: plazo máximo por paso, estados visibles en cuatro sitios (cliente, operador, base de datos y registros), inventario de lo que hay que deshacer si el proceso falla a medias, un caso de prueba por rama y un registro de flujos con cuatro vistas y estado «sin especificar» como alarma. Tenemos el árbol de ramas y los estados visibles, pero no el plazo por paso ni el inventario de limpieza. Tres de cuatro métricas siguen sin umbral.

**Ingeniería · `ia` frente a AI Engineer.** *Mejor:* la referencia es un catálogo de tecnologías de aprendizaje automático sin plantillas ni método aplicable a un proceso con documentos; sus umbrales (85 % de acierto, menos de 100 ms) son genéricos. El nuestro trata las instrucciones como código versionado, el contenido externo como dato, mide con un examen de campos separados y trampas, y nunca ajusta con los casos de reserva. *Peor:* la referencia vigila la deriva del modelo en producción y la disponibilidad del servicio; nosotros aún no lo tenemos para la fase Operar. Dos de nuestras cuatro métricas siguen sin umbral.

**Calidad, seguridad y legal · `sec` frente a Security Architect.** *Mejor:* nuestro puesto no acepta riesgos ni firma excepciones, no ve secretos de producción, escala a Legal lo que toca datos personales y añade la inyección de instrucciones al modelo de amenazas desde el principio; la referencia no tiene permisos ni aprobación. *Peor:* la referencia trae una lista de comprobación de pruebas por categoría (autenticación, autorización, validación de entradas, inyección, cabeceras, límites de peticiones, errores, sesión, lógica de negocio y subida de archivos), una escala de gravedad con ejemplos de cada nivel y un apartado de cadena de suministro (inventario de dependencias, versiones fijadas). Nuestra escala de gravedad no tiene ejemplos y la cadena de suministro no está en el puesto.

**Administración · `cfo` frente a Chief Financial Officer.** *Mejor:* la referencia está pensada para una empresa grande y cotizada en EE. UU. (SOX, fusiones y adquisiciones, relación con inversores); casi nada de eso sirve a Varios con 0 clientes. El nuestro está hecho a su medida: coste por caso con revisión humana y excepciones, pausa automática al 100 % del presupuesto (P29), tres escenarios con la decisión en el prudente, y no firma, no paga ni presenta nada ante Hacienda. *Peor:* la referencia tiene un cuadro de indicadores con fórmula y umbral de alerta para cada uno, una previsión de caja a 13 semanas revisada cada semana con un objetivo de precisión, y un umbral fijo para explicar desviaciones (más del 5 %). Nuestra previsión semanal espera a la primera factura y el umbral de desviación lo fijarán los socios.

### 6.3 Conclusiones para las fases siguientes (propuesta)

1. **Lo que tenemos y la referencia no:** permisos y límites por puesto sacados de la ficha de conocimiento, «qué no le corresponde», escalado con disparador, trazabilidad a procesos y decisiones, una prueba automática de la calidad mínima y el encaje con España y la UE. Se mantiene en las fases 2 y 3.
2. **Lo que nos falta, en todos los puestos:** (a) las plantillas son listas de apartados con criterio de aceptación, sin un ejemplo relleno ni un ejemplo de versión débil y fuerte; (b) el estilo no trae frases de ejemplo; (c) 31 de 92 métricas siguen sin umbral; (d) faltan listas de comprobación técnicas del oficio (pruebas de seguridad por categoría, cadena de suministro, plazo por paso de un proceso). Propuesta: ampliar el esquema con `ejemplos` por plantilla en la fase 2 y exigirlo en la prueba de calidad solo para los puestos nuevos, para no reabrir los 22.
3. **Lo que no podemos afirmar todavía:** que los puestos produzcan mejores entregas. La rúbrica mide la ficha, no el resultado. Solo el CEO tiene un examen de sus instrucciones; propuesta: un examen corto con casos inventados para `proj`, `ia`, `sec` y `cfo` antes de activar sus versiones.

## 7. Oficina y cerebro (tarea c)

- **Hecho:** `oficina/agentes.json` lleva por puesto `auditoria` (estado, destino y texto) y `revision`; `oficina/brain.json` lleva el mapa `auditoria` de los 34 puestos.
- **Hecho:** en la oficina, el CEO solo ve los 22 activos al repartir; si el reparto, el plan de un proyecto, una rutina o el modo sin Claude eligen un puesto fusionado, el encargo pasa a su destino; si eligen uno en reserva, pasa al jefe activo de su departamento o, si no lo hay, al CEO, y el motivo queda en el registro del encargo. El trabajo en equipo, las reuniones y «Preparar el departamento» solo usan puestos activos. No se pide la opinión de un experto de sector en reserva; su sector se trata con su ficha de conocimiento.
- **Hecho:** la planta 2D atenúa las mesas de los 12 puestos fusionados o en reserva; la cabecera y la pestaña «Ficha» del agente dicen su estado; el contador de cada departamento cuenta solo activos.
- **Pendiente para la fase 5:** la vista 3D (`oficina3d.js`, `edificio.js`) no distingue todavía los puestos en reserva; las mesas siguen en su sitio.
- **Hallazgo:** tras D-026, **Administración no tiene jefe activo** (`admj` está en reserva), así que lo que cae en ese departamento sin un puesto concreto va al CEO. Resuelto el 05/12/2026: `cfo` es el jefe de Administración (D-046, aprobada por Juan).

## 8. Fusión con `main` (tarea e)

- **Hecho:** `main` lleva 12 commits que la rama no tiene (programa de centros C0 a C2 y regeneraciones automáticas) y la rama lleva 18 que `main` no tiene. Una fusión directa da conflictos en 10 archivos:
  - 9 **generados** (`oficina/brain.json`, `knowledge/grafo/INFORME.md` y 7 mapas de `knowledge/grafo/mapas/`): se resuelven regenerando con `python3 tools/brain_build.py oficina/brain.json` después de fusionar.
  - 1 **de datos**, en `DECISIONS.md`: `main` añade **D-042** (cifrado del programa de centros) y la rama añade **D-045** en el mismo sitio, justo antes de «Decisiones pendientes». No se contradicen; la resolución natural es conservar las dos, D-042 antes que D-045.
- **Hecho:** el ensayo en una copia aparte, con esa resolución y los generados regenerados, pasa `comprobar.sh` en verde.
- **Resuelto el 05/12 con el visto bueno de Juan:** se fusionó `main` en `fase-1-agentes` conservando D-042 y D-045 (en ese orden) y regenerando los generados; `comprobar.sh` en verde con 796 pruebas (las 743 de la rama más las que trae `main`).
- **Comprobación final (tanda programada, 05/12):** `comprobar.sh` en verde (796 pruebas, generados al día), `tests/test_calidad_agentes.py` en verde (181 pruebas), los 22 activos de D-026 con `revision="fase-1"` y ninguno más, y `origin/main` ya está contenido en la rama: el ensayo de fusión en una copia no da conflictos. La propuesta #26 sigue abierta como borrador y GitHub la marca como fusionable.

## 8 bis. Lo que pasó después (05/12/2026)

Juan pidió cerrar todo lo que este informe dejaba abierto: las mejoras que faltaban frente a Agency Agents, el examen de lo entregado, los 31 umbrales (eran 32: el CEO tiene dos), el jefe de Administración y el registro de F1 (decía 717 pruebas; eran 589). Plan y tareas en [docs/35](35-fase1-mejoras.md); decisiones D-046, D-047 y D-048. Resultado del examen a ciegas en [docs/36](36-examen-puestos.md). Hallazgo del 05/12: hasta hoy la oficina no pasaba a los agentes las plantillas, el escalado ni los casos de la fase 1 (solo misión, reglas, criterio, errores y límites); arreglado en la misma subida.

## 9. Necesita aprobación de un socio

1. **Versiones de instrucciones (23, ninguna activa).** Versión 1 propuesta, al día con su puesto, para `back`, `bib`, `calj`, `cfo`, `comj`, `dat`, `exito`, `ia`, `ingj`, `int`, `kpi`, `leg`, `ops`, `pmo`, `proj`, `prop`, `pros`, `prov`, `sec`, `seg` y `ux`; el CEO tiene la versión 1 examinada y la 2 propuesta. Aprobar y activar lo hace una persona identificada (`processes/versiones-instrucciones/`).
2. **Umbrales pendientes:** 31 métricas dicen quién fija su umbral (casi siempre los socios, algunas al cerrar el Control A o con el primer cliente).
3. **Jefe de Administración** tras D-026 (apartado 7).
4. **Fusión con `main`:** el conflicto de `DECISIONS.md` ya está resuelto (apartado 8); falta revisar y fusionar la propuesta #26.
5. **Revisión independiente** de dos de las seis comparativas (apartado 6).

## 10. Pendientes que pasan a otras fases

- Fase 2: esquema con `ejemplos` por plantilla para los puestos nuevos; listas de comprobación técnicas del oficio (apartado 6.3).
- Fase 5: la vista 3D muestra el estado de auditoría.
- Sin fecha: examen corto de instrucciones para `proj`, `ia`, `sec` y `cfo`; plazo por paso e inventario de limpieza en `proj`; escala de gravedad con ejemplos y cadena de suministro en `sec`; previsión de caja semanal en `cfo` cuando llegue la primera factura.
