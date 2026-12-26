# Medir con una IA de verdad (dos minutos)

Para Juan. Manda los 20 mensajes **inventados** a Claude y dice, campo por campo, en qué acierta. Gasta dinero de tu cuenta: por eso la lanzas tú, en tu ordenador, y pide un tope. **No pegues la clave en ningún chat,** tampoco en este.

1. **La clave.** Crea una en la consola de Anthropic, solo para esto, con un límite de gasto bajo si la consola te deja ponerlo. En tu copia del repositorio, abre `.env` (si no existe, créalo con `python3 tools/preparar_env.py`) y ponla detrás de `VARIOS_ANTHROPIC_API_KEY=`. Ese archivo no se sube a GitHub.
2. **El modelo y su precio.** Mira en la web de Anthropic el nombre exacto del modelo y lo que cuesta un millón de tokens de entrada y de salida. Pásalo a euros. Aquí no hay ningún precio puesto, para no fiarnos de uno viejo.
3. **Primero, un caso.** Con Docker abierto, en la carpeta del repositorio (cambia lo que va en mayúsculas):

   ```
   docker compose run --rm --no-deps --env-from-file .env --user "$(id -u)" -v "$PWD:/salida" api python -m varios.seguros.medicion --claude MODELO --precio-entrada N --precio-salida N --tope-eur 1 --casos S01
   ```

   Te dice cuánto costaría como mucho y espera a que escribas `SÍ`. La primera vez tarda más, porque construye el programa.
4. **Después, los 20,** sin `--casos` y con `--guardar /salida/medicion.md` al final: el informe queda en esa misma carpeta. No lo subas sin mirarlo.
   Si va bien, `--banco 50` mide además los 30 casos nuevos, más difíciles (gasta algo más del doble).
5. **Al acabar,** borra la clave en la consola si no la vas a usar más.

**Sin Docker:** instala antes el programa con `python3 -m pip install -e .` y empieza la orden en `python3 -m varios.seguros.medicion`.

**Probado el 24/12/2026** con Docker: la orden arranca, encuentra la clave del `.env` y guarda el informe con el modelo simulado. Con una clave de verdad, no.

## Cómo leerlo

| Línea | Qué mirar |
|---|---|
| Se abriría un parte que no toca, sin que nada avise | Tiene que ser **0**. Ninguna regla lo para |
| Se abriría el parte que toca con un dato equivocado | La póliza, la fecha, el ramo o la causa están mal leídos. Lo tiene que cazar quien revisa |
| Inventado | El mensaje no lo dice y la IA da un valor. Es peor que «perdido»: lo perdido lo rellena una persona |
| Acción correcta | Si, con lo que leyó la IA, las reglas mandan el siniestro a donde toca |
| Sin una respuesta válida | Si salen todos, copia el motivo del final: suele ser la forma de la respuesta, no lo que entiende |
| Fallan las reglas aunque se lea perfecto | Con los 50, S48, S49 y S50: no es culpa del modelo, falta una regla. S49 cuenta también como «parte que no toca» |
| Coste | Una cuenta con el precio que diste. La factura es la de la consola |

## Lo que tienes que saber
- **El tope no se pasa:** antes de cada caso se suma lo peor que puede costar, con sus reintentos, y si no cabe se para y lo dice. Con un tope muy bajo puede pararse antes de los 20 aunque el gasto real sea menor.
- **20 casos inventados son pocos** y los escribimos nosotros. Sirve para ver fallos y comparar modelos, no para prometer un porcentaje a un cliente.
- **La llamada a la API no se ha probado de verdad:** sin clave, las pruebas usan una API falsa. Si el primer caso falla con un error 400, es lo primero que hay que mirar.
- Si sale «PARADO» y un 401, la clave está mal. No la pegues en el chat para que la miremos: haz otra.
