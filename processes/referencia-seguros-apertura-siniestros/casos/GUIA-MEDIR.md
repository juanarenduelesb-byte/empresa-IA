# Medir con una IA de verdad

Para Juan. Manda los 20 mensajes **inventados** a Claude y dice, campo por campo, en qué acierta. Gasta dinero de tu cuenta: por eso la lanzas tú, en tu ordenador, y pide un tope. **No pegues la clave en ningún chat,** tampoco en este.

1. **La clave.** Crea una en la consola de Anthropic, solo para esto, con un límite de gasto bajo si te deja ponerlo. En tu copia del repositorio, abre `.env` (si no existe, créalo con `python3 tools/preparar_env.py`) y ponla detrás de `VARIOS_ANTHROPIC_API_KEY=`. Ese archivo no se sube a GitHub.
2. **El modelo y su precio.** Mira en la web de Anthropic el nombre exacto del modelo y lo que cuesta un millón de tokens de entrada y de salida, y pásalo a euros. Aquí no hay ningún precio puesto, para no fiarnos de uno viejo.
3. **Primero, un caso.** Con Docker abierto, en la carpeta del repositorio, cambia `MODELO` y las dos `N`:

   ```
   docker compose run --build --rm --no-deps --env-from-file .env --user "$(id -u)" -v "$PWD:/salida" api python -m varios.seguros.medicion --claude MODELO --precio-entrada N --precio-salida N --tope-eur 1 --casos S01
   ```

   Te dice cuánto costaría como mucho y espera a que escribas `SÍ`. La primera vez tarda más, porque construye el programa. `--build` hace que use siempre el código que tienes ahora: sin él, Docker reutiliza el de la vez anterior.
4. **Después, los 20:** la misma orden, cambiando `--casos S01` por `--guardar /salida/medicion.md`. El informe queda en esa carpeta y no se sube a GitHub.
5. **Al acabar,** borra la clave en la consola si no la vas a usar más.

**Sin Docker:** instala antes el programa con `python3 -m pip install -e .` y empieza la orden en `python3 -m varios.seguros.medicion`, con `--guardar medicion.md`.

## Si algo falla
**Haz lo que diga la línea «QUÉ HACER».** Sale arriba del todo. Por ejemplo: si la clave no vale, si el nombre del modelo está mal, si has llegado a un límite de gasto, si el servicio está saturado o si se alcanza tu tope (te da los casos que faltan para seguir desde ahí).

## Cómo leerlo

| Línea | Qué mirar |
|---|---|
| Se abriría un parte que no toca, sin que nada avise | Tiene que ser **0**. Ninguna regla lo para |
| Se abriría el parte que toca con un dato equivocado | La póliza, la fecha, el ramo o la causa están mal leídos. Lo tiene que cazar quien revisa |
| Casos con la acción correcta | Si, con lo que leyó la IA, las reglas mandan el siniestro a donde toca |
| Inventado | El mensaje no lo dice y la IA da un valor. Es peor que «perdido»: lo perdido lo rellena una persona |
| Coste | Una cuenta con el precio que diste. La factura es la de la consola |

## Lo que tienes que saber
- **El tope no se pasa:** antes de cada caso se suma lo peor que puede costar, con sus reintentos, y si no cabe se para. Puede pararse antes de los 20 aunque el gasto real sea menor.
- **20 casos inventados son pocos** y los escribimos nosotros. Sirve para ver fallos y comparar modelos, no para prometer un porcentaje a un cliente.
- **Con una clave de verdad no se ha probado.** El 30/12/2026 se siguió esta guía en una copia limpia, con Docker en Linux y contra una API falsa que contestaba bien y con cada fallo. En un Mac, no.
