# Oficina de agentes de Esclusa

Artefacto de Claude "Esclusa · Oficina de agentes". Archivos: `index.html`, `entregables.js`, `api.js` (adaptador con la API), `siniestros.js` (bandeja de siniestros), `conocimiento.js` (buscar en los documentos del cliente), `brain.json`, `oficina.css` (piel), `viva.js` (3D), `caras.webp` y `retratos/` (caras de los agentes) y `vendor/` (librerías; ver [LICENCIAS](vendor/LICENCIAS.md), D-015 y D-016).

Es una planta isométrica con siete departamentos y 34 agentes alrededor del cerebro. El séptimo departamento es **Sectores**: seis expertos (seguros, sanidad privada, asesorías y despachos, servicios financieros no bancarios, industria y logística). La priorización está en `knowledge/sectores/priorizacion.md`.

## Qué hace

- **Aprobaciones de Inicio (N4, [docs/25](../docs/25-portal-interno.md)):** «Editar y aprobar» (la original y la corrección van a la memoria), «Posponer» hasta mañana a las 9:00 y caducidad a las 72 horas, que nunca continúa: vuelve a Inicio como pregunta.
- **Guarda en la API cuando la hay (N3b, [docs/24](../docs/24-base-de-datos.md#la-oficina-sobre-la-api-n3b)):** servida por la API en http://localhost:8000/oficina/, `api.js` escribe cada encargo en PostgreSQL (alta, estados, petición de aprobación y decisión de un socio) y muestra los que llegan de fuera. Como artefacto o sin API funciona igual que antes.

- **La API, con los encargos que se retoman (R9):** borrar cancela, los reintentos no ensucian la auditoría, lo que no se pudo guardar se guarda al volver y los siniestros solo salen en su bandeja. Se ensaya con `python3 tools/ensayo_api.py`. Detalle: [docs/24](../docs/24-base-de-datos.md#la-oficina-sobre-la-api-n3b).

- **Conocimiento (NX2, [docs/39](../docs/39-proceso-referencia.md)):** con la API, buscar en los documentos del cliente y ver de qué documento, apartado y líneas sale cada cosa; añadirlos y decidir si valen (`conocimiento.js`). Se ensaya con `python3 tools/ensayo_api.py conocimiento`.
- **Siniestros (Q7, [docs/39](../docs/39-proceso-referencia.md)):** con la API, bandeja del tramitador para el proceso de referencia (`siniestros.js`): mensaje, hechos, reglas, revisión, aprobación, libro y parada. IA y aseguradora simuladas. Sin ninguno abierto enseña «Cómo va» (Q15): tiempo, leídos sin corregir, coste y los que lleva una persona. «Te esperan» cuenta solo lo que puede hacer quien mira, y al entrar se abre la bandeja si hay algo (NV4).

- **Secciones (F1, [docs/25](../docs/25-portal-interno.md)):** barra siempre visible con Inicio, Encargos, Proyectos, Clientes, Cerebro, Calendario y Agentes; las acciones (Nuevo proyecto, Decisiones, Reunión) van aparte. La oficina se abre en **Oficina** (el edificio); **Inicio** reúne lo que espera tu OK y las preguntas de los agentes, rutinas pendientes, lo que está en curso, lo próximo y las decisiones con fecha. **Clientes** agrupa los proyectos por cliente. La planta 2D/3D es la sección Agentes.

- **Fichas completas de los 34 agentes** (`agentes.json`, generado desde `tools/org_data/agentes.py`): misión, nivel, responsabilidades, entregables, cómo trabaja, reglas del puesto y de la oficina, habilidades con sus pasos, criterio senior, errores que evita, cómo se mide, con quién trabaja y límites. Se ven en la pestaña Ficha de cada agente y entran en su contexto en cada encargo. Fichas legibles en `knowledge/agentes/` y habilidades en `claude/habilidades/`.
- **Caso de práctica Atalaya** (`casos/atalaya.json`): diagnóstico completo de la apertura de siniestros en una correduría ficticia, 13 encargos para 12 agentes en 4 fases. Se carga desde Proyectos y se lanza entero con «Lanzar todo el plan»: cada encargo empieza cuando terminan los que necesita, cada agente hace uno a la vez y trabajan hasta 4 en paralelo. Detalle en `precedents/projects/caso-correduria-atalaya/`.
- **Volcado a GitHub (D-017), parado desde el 27/11/2026:** cuando corría, cada noche volcaba lo nuevo (encargos, conversaciones, chats, memoria, reglas y habilidades enseñadas) a `oficina/registro/` y `precedents/oficina/`, y publicaba el cerebro nuevo. GitHub Actions comprueba, regenera y avisa sin IA. Instrucciones en `registro/VOLCADO.md`.

- **Primero se puede trabajar (OF3):** el edificio se carga después y solo si se está viendo la Oficina. Sin tarjeta gráfica, o si va a menos de 9 imágenes por segundo, se queda el plano y se dice; «Edificio» lo abre igualmente. El índice del cerebro se hace a trozos. Se mide con `node tools/medir_oficina.mjs`.
- **Inicio (OF4):** la primera línea dice qué te espera, qué está parado, qué está en marcha y qué se ha terminado hoy, sin ceros. «En marcha» solo cuenta lo que alguien está haciendo.
- **Oficina en 3D (D-060):** `viva.js`, un motor con dos vistas. Sustituye a `edificio.js` y `oficina3d.js`, que se quedan en el repositorio pero ya no se cargan.
  - **El faro** (`faro.js`, 1/1/2027): la última planta, la del asistente personal de Juan. En la oficina solo está lo que se mueve siempre: su presencia, el edificio abierto planta a planta, un punto por documento y unas pantallas con datos que ya se ven en la oficina. El asistente (`faro/`, que no está en este repositorio público: vive en los archivos de la oficina; sin él, el resto funciona igual) usa este mismo edificio: la cámara sube hasta su planta y los mandos aparecen al llegar, sin cambiar de página. Se abre con «Asistente» en el menú o pulsando la planta, y solo lo abre el dueño. Lee el calendario y el correo con los conectores de quien lo abre; nada de eso se guarda donde lo vean los invitados. Sus notas, y los documentos que los invitados no ven (plan, precios, decisiones de socios), están en la zona privada del dueño, `data/users/<id>/lists/`, que solo puede leer él; esos documentos se preparan con `python3 tools/faro_privado.py` y hay que volver a subirlos cuando cambien. Al entrar, una vez al día, hace un resumen con una sola prioridad. Deja borradores, citas y encargos a los equipos preparados: no envía ni crea nada sin un sí. En conversación sigue escuchando hasta que se le dice «gracias» o pasa un minuto.
  - **Edificio** (la que se abre): forjados curvos con terrazas, muro cortina de cristal y una planta por departamento, más el Cerebro (un libro por documento) y la planta baja con «Tu mesa». Clic en una planta: el cristal se abre y la cámara entra. **Desde arriba:** todos en un piso. **Plano:** el dibujo 2D, que también es el respaldo sin WebGL 2.
  - Los 34 agentes están en su puesto. Cuando trabajan de verdad se levantan, cogen el ascensor, van al archivo y hablan con otros. Si algo espera tu OK, el agente baja a tu mesa con la carpeta.
  - **Solo cosas reales (Juan, 24/12):** se mueve y habla quien lo está haciendo de verdad (`En directo` o `Trabajando ahora`). Si no pasa nada, cada uno sigue en su mesa y la lista enseña «Lo último»: trabajos terminados y conversaciones que hubo, con su hora (`actividad` en `index.html`). No hay ejemplos ni repeticiones.
  - De día o de noche según el tema. Si el equipo va justo, baja solo la calidad. Con movimiento reducido nadie camina.
- **Piel y secciones (D-060):** `oficina.css` va después de los estilos de `index.html`: barra lateral, secciones a página completa, Encargos (tablero de cinco columnas y lista), Agenda (mes y semana), Agentes, Inicio y Cerebro por carpetas. `retratos/<id>.webp` (640 px) y `caras.webp` (tira de 6×6 en el orden de `A`, para los tamaños pequeños) son retratos de personas inventadas, hechos con IA (`juan.webp` y `alvaro.webp` son los cofundadores, personas reales); los nombres están en `GENTE`. Si cambian los agentes o su orden, hay que rehacer la tira. El aspecto de las figuras 3D está en `LOOK` (`viva.js`), a juego con cada retrato.
- **Organigrama** (`openOrg`, tecla O): cofundadores, CEO digital, equipo de dirección y seis departamentos. Sale solo de `A`, `DEP`, la auditoría de puestos (D-026), `colabora` de cada ficha y los documentos del cerebro: si cambia un agente ahí, cambia aquí.
- **Trabajo de fuera (D-061):** las tareas con `ext` las escribe Claude desde un chat o una tarea programada; ver [docs/41](../docs/41-oficina-al-dia.md). Se enseñan y no se ejecutan (`extVivo`, `extNota`, `extConvs`).
- **Planta anterior (`oficina3d.js`):** sigue disponible guardando `varios-3d = planta` en el almacenamiento del navegador; ahí están los paseos y conversaciones entre agentes, que aún no tiene el edificio.
- **Vista 3D clásica (detalle):**
  - la escena es `office.js` tal cual (Three.js r170), con un puesto fijo por agente; `oficina3d.js` pone los datos reales encima;
  - estados en HTML sobre cada persona: punto verde (trabajando), bocadillo naranja (espera tu OK), bocadillo morado (hablando), punto gris (libre); las píldoras de zona se apartan para no tapar a nadie;
  - cuando dos agentes hablan de verdad, el emisor se levanta, camina por los pasillos (rejilla de 0,5 m y A*), conversa con bocadillos alternos y vuelve con el documento; como mucho tres paseos a la vez, el resto espera en cola, y si el receptor está ocupado espera en el pasillo;
  - clic en cualquiera de los dos abre la conversación con sus mensajes reales; clic en una píldora abre la zona con las tarjetas de cada agente («Dar el OK», «Ver detalle») y la lista del departamento;
  - panel lateral con Hoy, Te esperan y Departamentos; «Simular conversación» ensaya un paseo sin datos reales;
  - con movimiento reducido, el agente aparece en destino y la ruta se ve punteada un segundo.

- **Proyectos (J) y nuevo proyecto (N):**
  - cada proyecto guarda su informe (objetivo, contexto, alcance, interlocutores, restricciones, criterio de éxito), sus documentos, sus encargos, sus entregables y su memoria;
  - la página de nuevo proyecto admite documentos subidos (PDF, Word, Excel, PowerPoint, texto, CSV) y una carpeta de Google Drive;
  - el CEO propone un plan con fases y encargos, que se lanzan con un clic.
- **Entregables reales con la misma plantilla:**
  - presentación `.pptx`, hoja de cálculo `.xlsx` con fórmulas de total, documento `.docx` y diagrama de proceso de carriles (`.svg`, `.png` y pasos en `.xlsx`);
  - el CEO elige el formato o lo eliges tú;
  - cada entregable tiene vista previa, versiones y «pedir un cambio» (crea una versión nueva y conserva la anterior).
- **Memoria (M):**
  - antes de cada encargo, el CEO y el agente consultan el histórico de encargos parecidos, lecciones, correcciones y decisiones;
  - al terminar, se guarda un precedente y, con Claude, una lección;
  - las aprobaciones, los rechazos y las correcciones de los socios también quedan en la memoria.
- **Experto de sector:** si el encargo es de un sector, su experto aporta primero las claves (vocabulario, normas con fuente, excepciones y lo que la IA no debe decidir), y el agente trabaja con ellas.

- **Grafo de conocimiento (D-018).** El cerebro es también un grafo: cada relación lleva su confianza (EXTRACTADA, INFERIDA o AMBIGUA). Cada agente recibe, además de las secciones que encajan, las decisiones, procesos y fuentes que esas secciones citan y las secciones relacionadas. La vista del cerebro enseña nodos centrales, comunidades, puentes, huecos y preguntas sugeridas, y traza el camino entre dos cosas. Informe: `knowledge/grafo/INFORME.md`.
- **Cerebro real.** `brain.json` contiene los Markdown de este repositorio troceados por secciones (sin `archive/`, `site/` ni `oficina/`), sus enlaces, las decisiones de `DECISIONS.md`, las pendientes y el catálogo P01–P38. Antes de cada encargo, chat o decisión, la oficina busca por texto las secciones que encajan y se las da al agente. Cada entrega guarda qué secciones leyó.
- **CEO con contrato de tarea** (`docs/03`, `docs/14`): objetivo, datos confirmados, inferidos y desconocidos, proceso, riesgo, una de las cinco decisiones y criterio de aceptación.
- **Contexto de cada encargo (EN2):** el agente recibe la fecha y la semana del plan (`hoyTxt`), las normas vigentes que tocan (`NORMAS`, `esFuente`) y lo que sigue a la sección encontrada si es solo una cabecera. Las dos líneas para el socio van aparte (`sinPie`, campo `pie`). Detalle: [docs/18](../docs/18-flujo-de-calidad-y-aprendizaje.md).
- **Se entrega hecho (D-063):** Calidad repasa una vez con su rúbrica, el agente corrige una vez si hace falta y se entrega siempre. Si la respuesta se corta por larga, se pide el resto y se une. Los vídeos e imágenes pasan a la tarea «Producción» (`ext: produccion`).
- **Centros de mando (D-064):** `centros.js`, dentro de Proyectos: un centro por departamento, y en Comercial el calendario de Instagram. Flujo completo: `docs/18-flujo-de-calidad-y-aprendizaje.md`.
- **Nada se queda colgado (OF1, 28/12/2026).** Si la página se cierra a mitad, Claude falla o llega a su límite, el encargo se retoma solo al abrir la oficina y cada 30 segundos mientras esté abierta:
  - **Una sola página a la vez.** Quien trabaja tiene un turno (`acquire` de la base, colección `turnos`), que renueva y caduca a los tres minutos si desaparece. Vale entre pestañas y entre equipos.
  - **Tres intentos.** Un fallo espera 2 y 10 minutos; el límite de uso, 30 minutos y 2 horas. Después queda parado, en «Te esperan», con el motivo y «Volver a intentarlo».
  - **Sigue donde estaba:** no repite lo ya escrito ni las piezas del equipo ya hechas, y conserva la corrección que se pidió (`avance`, `extra`).
  - **Solo se retoma solo lo que pidió quien tiene la oficina abierta** (`de`): lo de otra persona gastaría su Claude. Eso, y lo que lleve más de siete días, sale en Inicio, en «Parados», con un botón. No es una barrera de seguridad: quien puede escribir en la base puede escribir también ese campo.
  - **Lo que pide un socio se guarda antes de llamar a Claude (R5):** una corrección o una respuesta no se pierde al cerrar la página (`aMedias`). Si dos personas escriben a la vez sobre el mismo encargo, la segunda recibe un aviso y conserva su texto (`siLibre`).
  - **Contestar una pregunta no se salta el camino (R5):** lo programado espera a su hora, y los vídeos y lo que hay que construir van a su tarea (`destino`).
  - **Un aviso de la base no deshace lo que se está guardando (R7):** cada aviso trae la lista entera y puede ser anterior a lo último; `conLoMio` conserva lo que esta página tiene a medio guardar o borrar.
  - **«Parar y borrar» (R5):** quien pidió un encargo puede pararlo mientras se hace. Borrar pide confirmación, se lleva las piezas del equipo y lo que llegue después no lo resucita. Los encargos de un plan se paran pausando el plan.
  - **Lo que pregunta un chat o una tarea programada no se contesta en la página** (`contesta`, cierre del 29/12): al responder, el encargo pasaba a «En marcha» sin nadie detrás y se perdía la pregunta. Ahora dice que se conteste en el chat. Lo de `produccion` sí se contesta y vuelve a su cola.
  - Lo de fuera (`ext`) no se toca. Sin permiso para usar Claude, el encargo espera; ya no se entrega el texto de demostración como si estuviera hecho.
  - Pruebas: `node tools/ensayo_oficina.mjs` (Claude simulado que se corta, falla y llega al límite, con varias páginas a la vez) y `tests/test_oficina_retomar.py`.
- **Un cambio pedido en un archivo se guarda antes de hacerlo (R10):** campos `pide`, `pideT` y `pideDe` del entregable. Si no se termina, sale en «Parados»; no se repite solo.
- **Lo que leyó cada encargo se guarda por su nombre (R8):** campo `leido` (`ruta › apartado`). Antes era la posición en el cerebro, que cambia con cada cerebro nuevo; de los encargos anteriores se dice cuántas secciones fueron, no cuáles.
- **Lo que se está escribiendo no se pierde y nadie te cambia de pantalla (R6):** cuando llega un plan, una propuesta, una respuesta del chat o una versión nueva, se avisa y se queda donde toca. Se prueba con `node tools/ensayo_secciones.mjs` (proyectos, rutinas, agenda, decisiones, reglas, chat, memoria y reunión) y `tests/test_oficina_secciones.py`, que también comprueba cómo se leen los Word y Excel subidos.
- **Quien solo puede ver, y lo que no cabe (R11):**
  - A quien solo puede ver, la base le contesta vacía. La oficina lo dice («Solo mirar»), no usa su Claude y no borra lo que escriba. Igual si la base no se abre o no se ha iniciado sesión (`S.mira`, `soloMira`): dentro de Claude ya no se trabaja en modo de demostración ni se guarda solo en ese navegador.
  - Si la base deja de mandar cambios, sale un aviso que se queda (`#aviso`) y nada se lanza ni se retoma solo.
  - Si se corta la conexión al guardar o borrar, se repite durante algo más de un minuto y se dice mientras tanto (`insiste`, R14). Si no vuelve, avisa de que no se ha guardado. Antes de repetir un guardado mira si alguien ha cambiado lo mismo entretanto: si es así, se queda lo suyo y se dice (`VISTO`, R17).
  - Una lista que dejó de llegar porque el equipo se durmió se pide otra vez al volver a la pestaña, al recuperar la red o cada diez minutos (`reoye`, R14). Con lo demás hay que recargar.
  - Un documento de la base admite 256 KB (`cabe`): el chat pierde lo más antiguo, una entrega enorme se corta y lo dice, y un encargo que no cabe vuelve a la caja.
  - Pruebas: `node tools/ensayo_limites.mjs` y `tests/test_oficina_limites.py`.
- **Una entrega larga, entera (R13):** Calidad, el archivo y las correcciones leen la entrega completa (`entera`, hasta 90.000 caracteres). Un documento largo se maqueta por partes y se une (`maquetaEntera`, `trozos`), y al pedir un cambio en él Claude devuelve solo lo que cambia (`aplicaCambios`); el resto se queda como estaba. Repasado en R15: si una parte sale mal se repite solo esa, una tabla partida conserva su cabecera, arreglar un fallo en un documento largo no lo acorta, y en Word las tablas de más de seis columnas salen en dos.
- **Cuánto lee Claude (NV2):** `CEREBRO=<cerebro de invitados> node tools/medir_encargos.mjs` lo mide paso a paso. Calidad recibe de su ficha solo lo que usa al repasar (`contextoDe`), y el CEO, una frase por puesto (`enCorto`). Una ficha corta llega con sus cinco partes (`esCorta`). Si el encargo pide un número de páginas y el documento no cabe, se devuelve para recortar (`pidePaginas`). Resultado: [docs/18](../docs/18-flujo-de-calidad-y-aprendizaje.md).
- **Recorrido de pantallas (OF2):** `node tools/recorrido_oficina.mjs [carpeta]` abre cada sección y cada ficha en 1440, 820 y 390, en claro y oscuro, y avisa de errores, textos rotos, lo que se sale, lo que no tiene contraste para leerse y las casillas sin nombre (R12). Con `DATOS` y `CEREBRO` se hace con una copia de los datos de verdad, que no se guarda en el repositorio.
- **Botón a botón (R5):** `node tools/botones_oficina.mjs [ancho]` pulsa cada botón de cada pantalla y avisa de los que no hacen nada o dan error. Lo que genera la página no puede llevar un `id` que ya exista en ella: lo comprueba `tests/test_oficina_retomar.py`.
- **Flujo visible** de cada encargo, en los once pasos de `docs/03`.
- **Decisiones (D):** registro del repositorio, pendientes con días restantes, propuestas redactadas por el agente Registro de decisiones, y aceptar, descartar o copiar en formato `DECISIONS.md`.
- **Enseñar a los agentes:**
  - editar su ficha (nombre, qué hace, cómo trabaja, habilidades);
  - reglas fijas que salen de las revisiones (el CEO decide si una corrección es puntual o regla) y que se pueden editar o borrar;
  - habilidades propias por agente o departamento;
  - entrevista de cinco preguntas del jefe de departamento (escribe "prepara" en su chat).
- **Rutinas:**
  - se crean escribiendo "cada lunes a las 9, …", con el botón Repetir o desde un día del calendario;
  - se entiende como se habla: «los lunes a las 5 de la tarde», «de lunes a viernes a las 8 y media»; si falta la hora, avisa de que se hará una sola vez (R6);
  - se pueden pausar, reanudar, borrar, o ejecutar ya;
  - también hay encargos programados para un día y hora.
- **Equipos:** el jefe reparte en piezas, cada compañero trabaja a la vez, pueden dejarse notas (`@Nombre: …`) y el jefe une el resultado. En Sectores reparte y firma el experto que eligió el CEO, con compañeros de otros departamentos (`equipoDe`, NV1).
- **Reunión (X):** dos agentes hablan de un tema y uno redacta el acta.
- **Teclas:** I (inicio), L (clientes), A (agentes), 1–7, J (proyectos), N (nuevo proyecto), M (memoria), B, P, G, D, C (chat con el jefe), X, V (foco), Esc.

## Lo que no hace, a propósito

- **Solo un conector, de lectura:** Google Drive (`search_files` y `read_file_content`) para traer documentos a un proyecto. Pide permiso la primera vez y no escribe nada en Drive. Ninguna acción externa ocurre sin un socio (`CLAUDE.md`).
- **No escribe en GitHub por sí misma.** Lo hacía el volcado nocturno (D-017), que está **parado desde el 27/11/2026**: hoy nada de la oficina se copia solo a GitHub. Las decisiones aceptadas en la oficina se pasan a `DECISIONS.md` por propuesta de cambios.
- **Cómo se escribe una rutina:** el día y la hora van delante («cada lunes a las 9, …», «cada mañana a las 8», «de lunes a jueves a mediodía», «los fines de semana a las 10», «entre semana a las 9»). Si se dice al final, sin hora o con dos horas, se hace una sola vez y la caja lo avisa antes de pedirlo; si se dice otro día («mañana a las 9»), avisa de que se hace ahora y de que eso va en Agenda (R14).
- **Las rutinas solo corren con la oficina abierta y Claude activo.** Si una tocaba en las últimas 24 horas, se ejecuta una vez al abrir, marcada con retraso. Si pasó más tiempo, no sale sola: Inicio dice qué día no salió y ofrece «Hacerla ahora» o «Saltar». Se da por lanzada cuando su encargo está guardado, no antes. Para que las cuatro fijas salgan sin la página: [docs/43](../docs/43-rutinas-desde-fuera.md).

## Mantenerla al día

Cuando cambien los documentos, regenera el cerebro del repositorio (el que se publica es otro, el de invitados, más abajo):

```
python3 tools/brain_build.py oficina/brain.json
```

**Cerebro para invitados (O1, 27/12/2026).** `python3 tools/brain_build.py --invitados /tmp/invitados.json` hace otro sin lo de los socios, el dinero, las empresas reales, los planes internos ni los exámenes de los agentes: la lista está en `PRIVADO`. Se niega a guardarse si encuentra el nombre de una empresa del estudio o una frase copiada de esas carpetas. También quita, línea a línea, lo que un documento que sí se enseña dice de los socios (de quién es la marca, precios sin decidir, riesgos de las decisiones; R4). **Es el que está publicado desde el 28/12/2026**, con el sí de Juan, para todos: también para los socios y para los agentes de la página. Cada vez que se publica se genera de nuevo con `--invitados`; `oficina/brain.json` no se sube nunca.

Los datos de uso (encargos, reglas, fichas, habilidades, decisiones de la oficina, chats) se guardan con la capacidad `db` del artefacto. Sin ella, se guardan en el navegador.

**Quién puede escribir (repaso del 24/12/2026).** La base la comparten todos los que entran con permiso para interactuar, también los invitados de fuera, y las tareas programadas. Por eso:

- Cada documento pasa por `sano` (`index.html`) antes de usarse: la clave manda sobre el campo `id`, los tipos se corrigen, un estado desconocido vuelve a una persona como pregunta y lo que no se entiende no se enseña. Lo que se pinta pasa por `esc`. Un campo nuevo se apunta en la tabla `SANO`. Prueba: `tests/test_oficina_datos.py`.
- **Lo que esto no arregla:** la base no distingue a un socio de un invitado. Quien puede escribir puede dar un OK, cambiar las reglas de un agente o crear una rutina, que se ejecuta con el Claude de quien tenga la oficina abierta. El «Aprobado por un socio» de la oficina no prueba quién fue; en el proceso de referencia sí, porque decide la API. Se cierra con los permisos del artefacto (docs/21, «Pendiente de tu aprobación»).

Inspirada en la idea de Agents Office (github.com/ajsahni/agents-office), pero es código propio: aquel proyecto tiene una licencia no comercial que prohíbe renombrarlo o usarlo como producto de otra empresa, así que no se ha copiado nada de él.
