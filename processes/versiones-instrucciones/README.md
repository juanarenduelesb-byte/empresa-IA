# Versiones de las instrucciones de los agentes (S4b)

Un archivo por agente (`<agente>.jsonl`), de solo añadir: cada línea es un hecho con su fecha y la huella de la línea anterior (D-030 reglas 4 y 5; D-036 propuesta). Lo gestiona `src/varios/agentes/versiones.py`; no se edita a mano.

| Línea | Qué guarda |
|---|---|
| `version` | Número, fecha, quién la propone, por qué, la huella SHA-256 de las instrucciones y las instrucciones (misión, responsabilidades, procedimiento, reglas, criterio, errores, límites, lectura y habilidades de `tools/org_data/agentes.py`). Quien la propone se nombra igual que quien aprueba (`juan`) o es un agente o una tanda (`agente:…`, `claude:…`): con «Juan» podía aprobarla «juan» (repaso del 29/11) |
| `examen` | La nota de esa versión: banco y su huella, aciertos, trampas detectadas y modelo |
| `aprobacion` | Una persona (nunca un agente, nunca quien la propuso) la da por buena. Se nombra con un identificador en minúsculas y sin espacios (`juan`, `alvaro`): «Juan» o « juan» no cuentan como otra persona, se rechazan |
| `activacion` | Una persona la pone en servicio. Hace falta nota, **todas** las trampas detectadas y las aprobaciones: una mientras no haya datos reales de clientes y dos desde la puerta L2 (D-036, aprobada por Juan el 05/12/2026). Volver atrás es activar otra vez una versión anterior (queda `desde`) |

**Qué está prohibido en código** (`tests/test_versiones_instrucciones.py`): activar sin nota, sin las dos aprobaciones o con una trampa que acaba en CONTINUAR; que apruebe o active un agente o quien la propuso; cambiar, quitar o reordenar una línea (el historial deja de cargarse) y guardar encima de otra historia. CI comprueba además que las instrucciones de hoy de cada agente con historial son una versión guardada: si cambias las del CEO, guarda la nueva con `python -m varios.agentes.versiones proponer ceo --autor … --motivo …` y examínala con `python -m varios.agentes.versiones examinar ceo <n>`.

**Al cargar se repasan también las reglas** (repaso del 28/11): la cadena de huellas no lleva secreto, así que quien edite el archivo a mano puede recalcularla entera. Por eso una aprobación o una activación escrita a mano que no cumpla las reglas (sin nota, sin las dos aprobaciones, de una tanda de Claude o de un agente —identificadores `claude:` y `agente:`—, de quien la propuso) o una versión cuya huella no es la de sus instrucciones dejan el historial sin cargar y CI falla.

**Lo que no detecta:** que alguien quite las últimas líneas (la cadena sigue cuadrando hasta donde llega), ni una línea a mano que cumpla las reglas pero ponga el nombre de otra persona (el archivo no sabe quién lo escribe). Eso lo ve la revisión de cada cambio en GitHub; un sitio aparte donde apuntar la última huella, y aprobar desde la API con la identidad de S3b, sería la mejora (propuesta en D-036).

**Hoy:** `ceo.jsonl` tiene la versión 1 (las instrucciones del CEO digital del 28/11/2026) con su nota en el Control A con el modelo simulado oráculo: 25/25 y 5/5 trampas. Esa nota mide las reglas fijas y los detectores, no el texto: el modelo simulado no lee las instrucciones. **Y el real tampoco las leería todavía** (repaso del 28/11): con el adaptador de S4a, `varios.ceo.modelo_adaptador` le manda su propio texto fijo (`SISTEMA`, el del extractor de señales), no las instrucciones versionadas aquí, y la huella del examen es la del banco, no la de ese texto. Hasta que se decida qué lee el modelo (estas instrucciones, el texto del extractor o los dos) y se versione eso, la nota no dice nada de las instrucciones guardadas. **No está activada:** activarla es de un socio (D-036). Nada evoluciona solo todavía.

Patrón copiado de la gestión de versiones de Langfuse (`LANGFUSE-VERSIONES`): versiones numeradas e inmutables y una etiqueta que se mueve para volver atrás.

**Desde el 05/12/2026:** la versión incluye también la rúbrica del puesto (estilo, plantillas, ejemplos, escalado, casos, métricas…), porque la oficina ya se la pasa al agente; las versiones anteriores conservan su huella. Los puestos que no son el CEO sacan su nota del examen a ciegas de D-048 (`processes/examenes-puestos/`, `docs/35-fase1-mejoras.md`).

**Desde el 28/12/2026 (AG3): activar decide.** `tools/agentes_gen.py` escribe en `oficina/agentes.json` las instrucciones de la versión **activada** de cada puesto, con su número en `version`, y no la ficha de trabajo de `tools/org_data/agentes.py`. Cambiar esa ficha no cambia la oficina hasta que alguien la guarde como versión, la examine y un socio la active. Las fichas legibles de `knowledge/agentes/` siguen siendo las de trabajo.
