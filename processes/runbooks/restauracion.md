# Restauración de copias

**Proceso:** P26 · **Estado:** draft · **Ensayado el 27/12/2026** por Claude con el sistema de referencia, en Docker sobre Linux y con datos inventados: copia, base destruida entera, base nueva y restaurada, 2 segundos con 1.251 filas. Repetido esa noche por otra tanda siguiendo esta hoja, también en un «ordenador nuevo» (otras contraseñas) y con un parte aprobado antes de la copia y abierto después. Sin ensayar: en el Mac de Juan, con una persona y con una base grande.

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
   Comprueba la huella del archivo, compara tabla a tabla y mira que siga la separación entre clientes. Si dice que algo no casa, **no la uses**. Si dice que ya existe, pon otro nombre.
5. Cámbiala por la que había, que se queda guardada como `varios_vieja_1`. Si ya restauraste otra vez, usa `_2`, `_3`…:
   ```
   docker compose stop api
   docker compose exec -T db psql -v ON_ERROR_STOP=1 -U postgres -d postgres -c "ALTER DATABASE varios RENAME TO varios_vieja_1" -c "ALTER DATABASE restaurada RENAME TO varios"
   docker compose start api
   ```
   Tiene que salir `ALTER DATABASE` dos veces. **Si sale `ERROR`, no se ha cambiado nada** y sigues con la base de antes.
6. Abre http://localhost:8000/health: tiene que decir `"base_de_datos":"ok"`. Eso no dice **qué** base es: entra en Siniestros y mira que ponga «Todo parado… Restaurado de la copia del…», con la hora de tu copia.

## Antes de quitar la parada
Lo restaurado arranca **parado para todos los clientes**, a propósito. Si un parte se aprobó antes de la copia y se abrió después, el programa no lo sabe y **lo abriría otra vez**. Una persona:
- mira con la aseguradora qué partes se abrieron desde la hora de la copia;
- **empieza por los aprobados y sin abrir:** el aviso rojo de la parada dice cuáles son y están en «En marcha». Si la aseguradora ya lo tiene, «Cerrarlo sin abrir» y se lleva a mano;
- en los que aún esperan revisión o aprobación, mira lo mismo antes de aprobar: si ya está abierto, se rechaza la apertura y se cierra;
- los mensajes que llegaron después no están, y **hoy no hay pantalla para meterlos**: se llevan a mano desde el correo o el teléfono;
- rechaza o cierra otra vez los siniestros que se habían rechazado o cerrado: así se vuelve a borrar su texto. El de uno con heridos se borra solo al leerlo.

Después, quita la parada con su motivo. Queda en la historia.

## Al acabar
Apunta la hora de la copia, lo que se perdió y lo que se tardó. Cuando ya no haga falta la base vieja, se borra: lleva datos.

## No hacer
- Restaurar directamente sobre producción sin probar.
- Quitar la parada para «ir tirando».
- Dar por buena una copia que nadie ha restaurado.
