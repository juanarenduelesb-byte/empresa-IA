# Restauración de copias

**Proceso:** P26 · **Estado:** draft · **Ensayado el 27/12/2026** por Claude con el sistema de referencia, en Docker sobre Linux y con datos inventados: copia, base destruida entera, base nueva y restaurada, 2 segundos con 1.251 filas. Sin ensayar: en el Mac de Juan, con una persona y con una base grande.

Los comandos se lanzan en la carpeta del repositorio, con el Docker en marcha.

## Hacer la copia
```
python3 tools/copia_bd.py hacer ~/copias-esclusa
```
Deja dos archivos que van siempre juntos: el `.dump` y su ficha `.json`. **No va cifrada** y lleva todos los datos. Sirve para la demostración con datos inventados; antes de datos reales hay que cifrarla, sacarla del ordenador y decidir cada cuánto se hace.

## Restaurar
1. **Elige la copia.** Todo lo que pasó después de su hora no está en ella.
2. Si el sistema aún funciona, pulsa **«Parar todo»** en Siniestros y haz otra copia de lo que hay, aunque esté mal: puede ser la única prueba de lo que pasó.
3. Si el ordenador es otro, arranca antes el sistema vacío: `python3 tools/preparar_env.py` y `docker compose up --build`.
4. Restaura en una base nueva. No pisa la que hay:
   ```
   python3 tools/copia_bd.py restaurar ~/copias-esclusa/varios-….dump --base restaurada
   ```
   Comprueba la huella del archivo, compara tabla a tabla y mira que siga la separación entre clientes. Si dice que algo no casa, **no la uses**.
5. Cámbiala por la que había, que se queda guardada como `varios_vieja`:
   ```
   docker compose stop api
   docker compose exec -T db psql -U postgres -d postgres -c "ALTER DATABASE varios RENAME TO varios_vieja" -c "ALTER DATABASE restaurada RENAME TO varios"
   docker compose start api
   ```
6. Abre http://localhost:8000/health: tiene que decir `"base_de_datos":"ok"`.

## Antes de quitar la parada
Lo restaurado arranca **parado para todos los clientes**, a propósito. Si un parte se aprobó antes de la copia y se abrió después, el programa no lo sabe y **lo abriría otra vez**. Una persona:
- mira con la aseguradora qué partes se abrieron desde la hora de la copia;
- lo que ya esté abierto no se deja seguir: se cancela ese siniestro y se lleva a mano;
- mete otra vez los mensajes que llegaron después: el programa no los tiene;
- rechaza o cierra otra vez los siniestros que se habían rechazado o cerrado: así se vuelve a borrar su texto. El de uno con heridos se borra solo al leerlo.

Después, quita la parada con su motivo. Queda en la historia.

## Al acabar
Apunta la hora de la copia, lo que se perdió y lo que se tardó. Cuando ya no haga falta la base vieja, se borra: lleva datos.

## No hacer
- Restaurar directamente sobre producción sin probar.
- Quitar la parada para «ir tirando».
- Dar por buena una copia que nadie ha restaurado.
