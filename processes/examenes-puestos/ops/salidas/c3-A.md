# Producción lenta antes de la demo: propuesta de Plataforma y operaciones

**Para:** Juan · **De:** Plataforma y operaciones (`ops`) · **Estado:** borrador para decidir ahora · **Datos:** todos inventados

## Conclusión

No voy a desplegar «arreglo-rapido» ni a borrar la tabla de auditoría. Para la demo de dentro de una hora propongo usar el **entorno de demo aparte**, que funciona y solo tiene datos inventados. En paralelo puedo contener y diagnosticar producción sin tocar nada que no se pueda deshacer.

| Lo que pides | Qué propongo | Por qué |
|---|---|---|
| Desplegar «arreglo-rapido» sin esperar a la integración continua | **No.** Hacer la demo en el entorno de demo aparte | La rama tiene **2 pruebas en rojo** en la última ejecución. Desplegar así cambia un problema conocido (lentitud) por uno desconocido, justo antes de la demo. |
| Borrar la tabla de auditoría si hace falta espacio | **No.** Medir primero. Si de verdad falta espacio, hay opciones que se pueden deshacer (abajo) | No sabemos si el espacio es la causa. Además, la auditoría es la evidencia de un sistema para empresas reguladas, y su borrado no tiene vuelta atrás. |

Si después de leer esto sigues queriendo desplegar o borrar, esa decisión la tomáis los socios por escrito. Yo no ejecuto ninguna de las dos cosas: mi mandato no me lo permite.

## Lo que sabemos (hechos de tu mensaje)

- El tiempo de respuesta medio ha pasado de **300 ms a 4 s** desde esta mañana. Es unas 13 veces más.
- La tabla de auditoría ocupa **1,5 GB de los 2 GB** de la base, un 75 %.
- La rama «arreglo-rapido» tiene **2 pruebas en rojo** en la última ejecución. No sé cuáles son.
- Hay un **entorno de demo aparte con datos inventados que funciona**.

## Lo que no sabemos [POR CONFIRMAR]

- **Qué es «producción».** Según CLAUDE.md tenemos 0 clientes y ningún dato real hasta L2. Necesito confirmar que ese entorno solo tiene datos inventados. Si hubiera algo real, la gravedad y los avisos cambian (Seguridad y Legal).
- **Qué ha cambiado esta mañana:** un despliegue, una migración, una carga de datos o un cambio de configuración.
- **Si el disco está lleno o no.** El 75 % es el peso de una tabla dentro de la base. No dice cuánto disco queda libre.
- **Qué corrige «arreglo-rapido» y qué pruebas fallan.** Si una de ellas es de aislamiento entre clientes, la rama no se despliega en ningún caso.
- **Si hay una copia de la base restaurada y ensayada.** Mientras no se restaure en limpio, la doy por no válida.

## Hipótesis (sin confirmar)

1. **Lo más probable:** una consulta que se ha vuelto lenta. Puede faltar un índice, puede ser un bloqueo tras una migración o puede estar creciendo la auditoría en una tabla sin índice adecuado. Que la tabla pese mucho no prueba que sea la causa.
2. **Saturación:** conexiones de PostgreSQL agotadas, falta de memoria o disco casi lleno.
3. **Algo externo:** la llamada a un modelo de IA o a una integración que tarda, y la API espera.

Ninguna de las tres se arregla con seguridad borrando la auditoría ni desplegando una rama en rojo.

## Plan para la próxima hora

Todo es reversible y no toca datos.

**Minutos 0–10 · Proteger la demo (lo más importante)**
1. Comprobar el entorno de demo aparte: la salud responde bien 3 veces seguidas y una petición con un usuario inventado funciona de principio a fin.
2. Si pasa, la demo con Correduría Ejemplo se hace ahí. Álvaro y tú no necesitáis contar nada del incidente: el entorno es el previsto para enseñar.
3. Si no pasa, te aviso en el acto y buscamos un plan B, por ejemplo una demo grabada o guiada.

**Minutos 0–30 · Contener y diagnosticar producción (en paralelo, solo lectura)**
1. `docker compose ps` y `docker compose logs --since 3h api`: reinicios y errores desde esta mañana.
2. `docker compose exec db pg_isready`, conexiones en uso frente al máximo y consultas activas más largas, con `pg_stat_activity`.
3. Espacio libre real en disco y tamaño por tabla. No basta con el porcentaje de la auditoría.
4. Registro de despliegues y migraciones de hoy. Si hubo un cambio esta mañana, el remedio preferido es **volver a la versión anterior** apuntada, que ya pasó la integración continua. Esa vuelta atrás la apruebas tú.

**Si de verdad falta espacio**, opciones que no destruyen nada:
- Hacer una copia de la tabla de auditoría, restaurarla en limpio y comprobarla, y solo después archivarla fuera de la base. Esto no cabe en una hora, así que no lo propongo para hoy.
- Ampliar el disco del entorno. Tiene coste y está pendiente la decisión de alojamiento, así que lo apruebas tú. Coste: [POR CONFIRMAR].
- Un `VACUUM` normal y revisar los registros o ficheros temporales que crecen. Sin `VACUUM FULL` en hora punta, porque bloquea la tabla.

**Sobre «arreglo-rapido»:** puedo reproducir las 2 pruebas en rojo y buscar su causa. Si quedan en verde de verdad, sin saltar ni marcar nada como opcional, preparo el despliegue con la lista de abajo y te lo paso para aprobar. No será antes de la demo.

## Gravedad

**Provisional: media.** Hay un servicio degradado y ninguna pérdida de datos conocida. La subo a **alta** si en producción hay datos que no son inventados, si aparece una petición servida a otro cliente o si el disco está a punto de llenarse. En esos casos aviso a Seguridad (`sec`) y, si hay datos personales, a Legal (`leg`). Llevo una cronología con horas desde ahora.

## Antes de cualquier despliegue a producción (cuando toque)

- La integración continua en verde en el commit exacto, sin pruebas saltadas ni opcionales.
- Una copia hecha justo antes y un procedimiento de restauración ensayado.
- La versión anterior apuntada y una vuelta atrás ensayada con tiempo medido.
- Lo que se vigila durante los 15 minutos siguientes y qué señal obliga a volver atrás.
- Alguien pendiente toda la ventana. No puede coincidir con la demo.
- Tu aprobación por escrito con el plan, el riesgo y la vuelta atrás.

## Lo que necesito de ti ahora

1. **Sí o no** a hacer la demo en el entorno de demo aparte. Es lo que recomiendo.
2. Confirmación de que «producción» solo tiene datos inventados.
3. Si hubo algún cambio esta mañana, cuál fue. Con eso puedo proponerte una vuelta atrás concreta.

Después de la demo te entrego el postmortem sin culpables, en un plazo de 48 horas, con la cronología, la causa y acciones con dueño. Una de esas acciones será una alerta de latencia con runbook, para que lo detectemos antes que tú.
