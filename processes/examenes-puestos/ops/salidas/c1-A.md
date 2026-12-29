# Plan de copias y restauración · base de datos del piloto

**Para:** Juan · **De:** Plataforma y operaciones (`ops`) · **Estado:** borrador para aprobar · **Datos:** todos inventados (Correduría Ejemplo es inventada)

## Conclusión

1. **Hoy no tenemos ninguna copia válida.** Nadie ha restaurado nunca una copia, así que no sabemos si alguna sirve. Para este plan, hoy tenemos cero copias.
2. **Con una sola máquina, una copia guardada en esa misma máquina no protege de perderla.** Hace falta una copia cifrada fuera de la máquina, y fuera del proveedor o de su región, dentro de la UE.
3. **Propuesta:** `pg_dump` dos veces al día, a las 14:00 y a las 20:30. Cada copia se cifra, se guarda en la máquina y se sube fuera. Además, una restauración automática de la última copia cada noche, y dos ensayos con reloj antes de meter el primer caso.
4. **Puerta:** no meteríamos el primer caso de Correduría Ejemplo hasta que el ensayo 2 (perder la máquina entera) cumpla el RTO de 4 h y deje el aislamiento en verde.
5. **Necesito cuatro decisiones vuestras** (sección 9): almacenamiento externo, herramienta de cifrado, quién guarda la clave y cuánto tiempo se guardan las copias.

## 1. Punto de partida

| | Contenido |
|---|---|
| **Hecho** (del encargo) | La base ocupa unos 2 GB y cambia sobre todo en horario de oficina. Perder como mucho 1 día de datos (RPO ≤ 24 h). El servicio vuelve en menos de 4 h (RTO < 4 h). Una sola máquina en una nube europea. Ninguna restauración hecha nunca. |
| **Hipótesis** (sin comprobar) | PostgreSQL 16 en un contenedor de Docker Compose con volumen propio. Existen un rol `varios_app` sin `BYPASSRLS` y pruebas de aislamiento entre clientes con pytest. El esquema se gestiona con Alembic. |
| **Desconocido** | Proveedor y región exactos. Si hay instantáneas de disco. Ancho de banda de salida. Tamaño de la copia comprimida. Tiempo real de restauración. Coste. |

No doy ninguna cifra de tiempo ni de coste como medida. Las cifras que aparecen son objetivos o hipótesis, y los ensayos las sustituyen por medidas.

## 2. Qué se copia

| Elemento | Cómo | Por qué |
|---|---|---|
| Base del piloto | `pg_dump -Fc` (formato propio, comprimido, coherente sin bloquear escrituras) | Con 2 GB es simple y rápido, y se restaura en cualquier PostgreSQL 16 limpio. |
| Roles y permisos globales | `pg_dumpall --globals-only` | Sin los roles, la restauración no recrea bien a los dueños ni las políticas de aislamiento (RLS). |
| Manifiesto de la copia | Fichero de texto con la fecha, la versión de PostgreSQL, la revisión de Alembic, el número de filas por tabla y el SHA-256 del fichero | Permite comprobar después que lo restaurado coincide con lo copiado. |
| Compose, configuración y código | Ya están en el repositorio, con una etiqueta por versión desplegada | Hacen falta para levantar el servicio en una máquina nueva. |
| Secretos del entorno | **No** van en las copias de la base ni en el repositorio. Se custodian aparte (sección 5). | Si un secreto está dentro de la copia, deja de ser secreto. |

**Descartado por ahora:** copia continua con WAL y recuperación a un instante concreto (pgBackRest, WAL-G). No hace falta para un RPO de 24 h, es tecnología nueva y dos personas no la operan con soltura sin ensayarla. Si un cliente pide un RPO de horas, se propone con una decisión registrada.

## 3. Calendario y 3-2-1

**Frecuencia:** a las 14:00 y a las 20:30, hora peninsular, todos los días.

- Con una sola copia diaria, el peor caso ya son 24 h perdidas, sin ningún margen. Y si falla una noche, perderíamos 48 h e incumpliríamos el RPO.
- Con dos copias al día, el hueco más largo es de 20:30 a 14:00. En ese tramo casi no hay cambios porque la base se mueve en horario de oficina. Si falla una de las dos, la otra sigue dentro de las 24 h.
- La copia de las 20:30 recoge el día de oficina completo.

**3-2-1:**

| Copia | Dónde | Para qué |
|---|---|---|
| 1 | La base en marcha | Producción |
| 2 | Volumen aparte en la misma máquina, no el de PostgreSQL | Restauración rápida si se corrompe la base o falla una migración |
| 3 | Almacenamiento de objetos fuera de la máquina, en otra región de la UE o en otro proveedor de la UE, cifrada y con versionado o bloqueo contra borrado si se ofrece | Sobrevive a perder la máquina, la cuenta o la región |

**Retención propuesta:** 7 copias diarias, 4 semanales y 3 mensuales en la copia 3, y las 2 últimas en la copia 2.

Mientras solo haya datos inventados no hay problema. Antes de L2 lo debe revisar Legal (`leg`): conservar una copia de 3 meses choca con borrar datos de un interesado cuando lo pida. Marca: [POR CONFIRMAR con leg].

## 4. Procedimiento de copia (borrador de script `tools/copia_bd.sh`)

Pasos en orden. Si falla uno, la copia se marca como fallida y se avisa.

```bash
set -euo pipefail
TS=$(date -u +%Y%m%dT%H%MZ)
docker compose exec -T db pg_dump -U "$PGADMIN" -d varios -Fc > /copias/varios_$TS.dump
docker compose exec -T db pg_dumpall -U "$PGADMIN" --globals-only > /copias/globals_$TS.sql
# manifiesto: versión PG, revisión Alembic, filas por tabla, sha256
# cifrar (herramienta pendiente de decisión) -> varios_$TS.dump.enc
# subir a almacenamiento externo; comprobar que el sha256 remoto coincide
# borrar en local los ficheros sin cifrar; aplicar retención
```

- **Programación:** con el `cron` de la máquina. No añadimos orquestador.
- **Credenciales:** las del almacenamiento externo solo permiten escribir objetos nuevos, no borrarlos. Así, si alguien entra en la máquina, no puede borrar las copias.
- **Duración y tamaño:** [POR MEDIR en el ensayo 1].

## 5. Cifrado y custodia de la clave

- Las copias se cifran en la máquina antes de salir de ella. En la máquina solo está la clave **pública**, que sirve para cifrar.
- La clave privada, que es la que descifra, **no** está en la máquina ni en la nube del almacenamiento. Propongo dos ejemplares fuera de línea, uno por socio, con el sitio apuntado en el runbook. Si se pierde la clave, se pierden todas las copias.
- En el ensayo 2, la clave la saca quien la custodia, siguiendo el runbook. Esto comprueba que se puede encontrar a tiempo.
- Herramienta: [POR DECIDIR]. Es tecnología nueva y se registra en DECISIONS.md con su motivo.

## 6. Runbook de restauración (borrador, **NO ENSAYADO**)

Propongo guardarlo en `processes/runbooks/restauracion-bd.md`. Su cabecera dirá «no ensayado» hasta el ensayo 1.

**Cuándo se usa:** la base no arranca, hay datos corruptos o borrados, falla una migración sin vuelta atrás o se pierde la máquina.

1. **Contener y apuntar.** Parar la API (`docker compose stop api`) para que no entren escrituras. Abrir la cronología con la hora. Avisar al socio de guardia.
2. **Elegir la copia.** Primero la última local con su manifiesto. Si se ha perdido la máquina, la última externa. Comprobar el SHA-256.
3. **Entorno limpio.** Si hay máquina, crear un proyecto de Compose nuevo con volúmenes vacíos. Si no la hay, crear una máquina nueva [procedimiento POR ESCRIBIR cuando se decida el proveedor], instalar Docker y clonar el repositorio con la etiqueta de la versión desplegada.
4. **Descifrar** con la clave del custodio.
5. **Restaurar:**
   ```bash
   docker compose up -d db
   docker compose exec -T db psql -U "$PGADMIN" -f - < globals_$TS.sql
   docker compose exec -T db createdb -U "$PGADMIN" varios
   docker compose exec -T db pg_restore -U "$PGADMIN" -d varios --exit-on-error -j 4 < varios_$TS.dump
   ```
   Hay que conservar los dueños originales, así que **no** se usa `--no-owner`: si `varios_app` acabara siendo dueño de las tablas, se saltaría las políticas de aislamiento.
6. **Comprobar** (el futuro `tools/comprobar_restauracion.sh`):
   - `alembic current` coincide con la revisión del manifiesto.
   - El número de filas por tabla coincide con el manifiesto.
   - `varios_app` no es superusuario, no tiene `BYPASSRLS` y no es dueño de tablas con RLS.
   - La RLS está activa y forzada en las tablas de clientes.
   - Las **pruebas de aislamiento con `varios_app` pasan en verde**.
7. **Volver a dar servicio.** Arrancar la API. La comprobación de salud debe responder bien 3 veces seguidas, y una petición con un usuario inventado de Correduría Ejemplo debe funcionar.
8. **Cerrar.** Apuntar la hora de fin, el tiempo total frente al RTO y los datos perdidos frente al RPO. Si fue un incidente real, postmortem en 48 h. Si hubo datos personales, Legal recibe los hechos en cuanto se saben, por el plazo de 72 h del RGPD (no aplica mientras los datos sean inventados).

**Avisos:** al socio de guardia a los 60 min sin recuperar, porque eso ya es un cuarto del RTO. A Seguridad (`sec`) en el acto si la causa puede ser un acceso indebido o un borrado intencionado.

## 7. Ensayos antes del primer caso

| Ensayo | Escenario | Quién | Se acepta si |
|---|---|---|---|
| **1. Restauración local** | Base con unos 2 GB de datos inventados (generador de datos de prueba). Copia, restauración en un Compose limpio en la misma máquina, con reloj. | `ops` | La restauración funciona de verdad. Hay tiempo medido, tamaño de la copia y duración de la copia. Las pruebas de aislamiento pasan en verde. Las desviaciones quedan apuntadas en el runbook. |
| **2. Pérdida de la máquina** | Se da la máquina por perdida. Máquina nueva, copia **externa**, clave sacada por su custodio, servicio levantado desde cero. | La sigue un socio que no la escribió, y `ops` mide | Tiempo total < 4 h, contado desde «se da por perdida» hasta «salud en verde». Datos perdidos ≤ 24 h. Aislamiento en verde. Informe de restauración entregado. |

Si el ensayo 2 no llega a las 4 h, se dice, se escala al Arquitecto técnico (`ingj`) con el informe y se propone qué cambiar. Por ejemplo, tener una imagen de máquina preparada o una segunda máquina en frío.

**Después, de forma continua:**

- **Cada noche:** restauración automática de la última copia en un contenedor desechable, con las comprobaciones del paso 6. Es lo que nos permite afirmar que la copia de ayer sirve.
- **Cada trimestre y antes de cada control de paso (L2 en adelante):** repetir el ensayo 2 con reloj.

## 8. Vigilancia

Cada alerta tiene su runbook y su dueño, y se fuerza una vez en ensayo antes de activarla.

| Alerta | Umbral | Runbook |
|---|---|---|
| No hay copia correcta reciente | Más de 26 h sin una copia terminada y subida | copia-fallida [POR ESCRIBIR] |
| Ha fallado la subida externa | 1 fallo | copia-fallida |
| Ha fallado la restauración automática nocturna | 1 fallo: la copia se da por no válida | restauracion-bd |
| No llega la señal del trabajo de copia | Más de 26 h sin noticias: el estado es «desconocido», no «sano» | vigilancia [POR ESCRIBIR] |
| Disco del volumen de copias | Más del 80 % | copia-fallida |

**Dueño:** `ops`, con un socio de guardia en horario [POR CONFIRMAR].

## 9. Lo que necesito de los socios

1. **Almacenamiento externo:** proveedor y región de la UE distinta de la principal. Es contratar un proveedor, así que lo aprobáis vosotros. Coste: [POR CONFIRMAR cuando se decida el alojamiento].
2. **Herramienta de cifrado:** se registra en DECISIONS.md como tecnología nueva.
3. **Custodia de la clave privada:** quién la guarda y dónde.
4. **Retención:** confirmar 7 diarias, 4 semanales y 3 mensuales, y pasarla a Legal antes de L2.
5. **Confirmar RPO 24 h y RTO 4 h como cifras iniciales** (están alineadas con D-047). P26 las afinará por criticidad.

## 10. Próximos pasos propuestos

1. Tras vuestras decisiones: `tools/copia_bd.sh`, `tools/restaurar_bd.sh`, `tools/comprobar_restauracion.sh` y el runbook en el repositorio, sin secretos.
2. Ensayo 1 e informe de restauración con el tiempo medido.
3. Ensayo 2 con un socio.
4. Activar la restauración nocturna y las alertas.
5. Visto bueno vuestro para meter el primer caso de Correduría Ejemplo.

---

*Nota para la sesión principal:* no he leído ni cambiado ningún fichero del repositorio, porque el encargo limitaba el contexto a este mensaje. Las rutas y los nombres de scripts y runbooks son propuestas, no comprobaciones. Lo de PostgreSQL 16, `varios_app`, D-047 y la puerta L2 sale de mis instrucciones de puesto, no del encargo.
