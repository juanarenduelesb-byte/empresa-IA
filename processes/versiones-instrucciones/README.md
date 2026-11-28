# Versiones de las instrucciones de los agentes (S4b)

Un archivo por agente (`<agente>.jsonl`), de solo añadir: cada línea es un hecho con su fecha y la huella de la línea anterior (D-030 reglas 4 y 5; D-036 propuesta). Lo gestiona `src/varios/agentes/versiones.py`; no se edita a mano.

| Línea | Qué guarda |
|---|---|
| `version` | Número, fecha, quién la propone, por qué, la huella SHA-256 de las instrucciones y las instrucciones (misión, responsabilidades, procedimiento, reglas, criterio, errores, límites, lectura y habilidades de `tools/org_data/agentes.py`) |
| `examen` | La nota de esa versión: banco y su huella, aciertos, trampas detectadas y modelo |
| `aprobacion` | Una persona (nunca un agente, nunca quien la propuso) la da por buena |
| `activacion` | Una persona la pone en servicio. Hace falta nota, **todas** las trampas detectadas y dos aprobaciones. Volver atrás es activar otra vez una versión anterior (queda `desde`) |

**Qué está prohibido en código** (`tests/test_versiones_instrucciones.py`): activar sin nota, sin las dos aprobaciones o con una trampa que acaba en CONTINUAR; que apruebe o active un agente o quien la propuso; cambiar, quitar o reordenar una línea (el historial deja de cargarse) y guardar encima de otra historia. CI comprueba además que las instrucciones de hoy de cada agente con historial son una versión guardada: si cambias las del CEO, guarda la nueva con `python -m varios.agentes.versiones proponer ceo --autor … --motivo …` y examínala con `python -m varios.agentes.versiones examinar ceo <n>`.

**Lo que no detecta:** que alguien quite las últimas líneas (la cadena sigue cuadrando hasta donde llega). Eso lo ve la revisión de cada cambio en GitHub; un sitio aparte donde apuntar la última huella sería la mejora (propuesta en D-036).

**Hoy:** `ceo.jsonl` tiene la versión 1 (las instrucciones del CEO digital del 28/11/2026) con su nota en el Control A con el modelo simulado oráculo: 25/25 y 5/5 trampas. Esa nota mide las reglas fijas y los detectores, no el texto: el modelo simulado no lee las instrucciones; con el adaptador de S4a el modelo real sí. **No está activada:** activarla es de los dos socios. Nada evoluciona solo todavía.

Patrón copiado de la gestión de versiones de Langfuse (`LANGFUSE-VERSIONES`): versiones numeradas e inmutables y una etiqueta que se mueve para volver atrás.
