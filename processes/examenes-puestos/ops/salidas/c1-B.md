# Plan de copias y restauración · BD del piloto (PostgreSQL en Docker Compose)

**Para:** Juan · **De:** `ops` (Plataforma y operaciones) · **Estado:** borrador, pendiente de revisión de un socio
**Datos:** todo el caso es inventado (Correduría Ejemplo). No hay datos reales.

---

## 1. Conclusión

1. **Hoy no tenemos copias.** Nadie ha restaurado nunca una copia, así que no podemos dar por cumplidos ni el día de pérdida máxima ni las 4 horas de vuelta.
2. **Propongo empezar por algo sencillo que podamos operar entre dos:** `pg_dump` diario en formato *custom*, cifrado, guardado **fuera de la máquina** y en la UE, con una restauración automática cada semana y un **ensayo completo desde cero cada mes** en el que medimos el tiempo.
3. **Con una sola máquina, una copia guardada en esa máquina no sirve.** Si se pierde la máquina, se pierde la copia. El almacenamiento externo es la parte que no se puede negociar.
4. **Antes de meter el primer caso** hay que cumplir tres cosas: el ensayo 0 superado, la alerta de "no hay copia" funcionando y la clave de descifrado guardada en dos sitios bajo control de los socios.
5. Necesito **4 decisiones vuestras** (sección 9). Dos de ellas suponen tecnología nueva y tienen que quedar registradas en `DECISIONS.md` antes de construir nada.

---

## 2. Punto de partida

| | Contenido | Tipo |
|---|---|---|
| Tamaño de la BD | unos 2 GB | Hecho (dato inventado del encargo) |
| Cuándo cambia | sobre todo en horario de oficina | Hecho (dato inventado del encargo) |
| Pérdida máxima aceptada (RPO) | 24 h | Hecho: lo han dicho los socios |
| Tiempo máximo de vuelta (RTO) | menos de 4 h | Hecho: lo han dicho los socios |
| Infraestructura | 1 máquina, nube europea | Hecho |
| Restauraciones hechas | 0 | Hecho |
| Que el cliente acepte perder 24 h | sin confirmar | **[POR CONFIRMAR]** con Álvaro y `cump` |
| Desde cuándo cuentan las 4 h (desde el fallo o desde que lo detectamos) | sin definir | **[POR CONFIRMAR]** |
| Horario en que alguien atiende | sin definir | **[POR CONFIRMAR]** |
| Versión exacta de PostgreSQL | sin definir | **[POR CONFIRMAR]**: hay que fijarla en el `compose` |

**Lo que no he podido consultar:** solo tengo este mensaje. No he leído el cerebro (`knowledge/ingenieria/plataforma-operaciones.md`, `claude/habilidades/copias-restauracion.md`), ni `DECISIONS.md`, ni el marco legal. Si algo de este plan choca con esos documentos, mandan ellos.

---

## 3. Diseño propuesto (opción A, recomendada)

### 3.1 Qué se copia
- **Base de datos:** `pg_dump -Fc` (formato *custom*, comprimido). Ejecuto el comando **dentro del contenedor de PostgreSQL**, para que la versión del cliente coincida con la del servidor.
- **Roles y permisos:** `pg_dumpall --globals-only --no-role-passwords`, porque `pg_dump` no los incluye. Las contraseñas no se copian: se sacan del gestor de secretos.
- **No se copian en caliente los ficheros del volumen Docker.** Una copia así puede salir inconsistente.
- **Lo que no es la BD** (`compose`, migraciones Alembic, scripts) ya está en el repositorio. Los secretos de la aplicación van en el gestor de secretos, nunca en el repositorio ni en la copia.

### 3.2 Cuándo
| Copia | Hora (Europe/Madrid) | Motivo |
|---|---|---|
| Diaria principal | 21:30 | Recoge todo el trabajo del día. Con ella se cumplen las 24 h. |
| Opcional de mediodía | 14:30 | Reduce la pérdida típica a medio día. Para 2 GB el coste es bajo (hipótesis: hay que medir la carga). |

Con una sola copia diaria se cumplen las 24 h. Queda un caso límite: si la copia de una noche falla y nadie lo ve, la pérdida pasa de 24 h. Por eso la alerta de la sección 5 es obligatoria.

### 3.3 Dónde
- **Copia local:** solo las 2 últimas, en el disco del host, para restaurar rápido si la máquina sigue viva.
- **Copia externa:** almacenamiento de objetos **en la UE**, a ser posible de **otro proveedor o al menos otra región** distinta de la máquina. Ahí está el valor de verdad.
  - La credencial que vive en la máquina **solo puede escribir, no borrar**. Además conviene activar el bloqueo de objetos o el versionado. Así protegemos las copias de un borrado por error y de un ransomware.
- **Snapshots de disco del proveedor:** son un complemento barato y no sustituyen a lo anterior, porque dependen del mismo proveedor que la máquina.

### 3.4 Cifrado y clave
- Cada copia se cifra **antes de salir de la máquina** con clave asimétrica. Propongo `age`, que es tecnología nueva y requiere decisión registrada.
- **La máquina solo tiene la clave pública.** Si alguien entra en la máquina, puede generar copias nuevas, pero no puede leer las antiguas.
- **La clave privada nunca está en la máquina ni en el repositorio.** Se guarda en dos sitios bajo control de los socios (por ejemplo, el gestor de contraseñas de cada uno: **[POR CONFIRMAR]** cuál).
- Si perdemos la clave privada, perdemos todas las copias. Por eso cada ensayo mensual comprueba también que la clave funciona.

### 3.5 Retención (propuesta)
- 7 diarias, 4 semanales y 3 mensuales.
- Mientras solo haya datos inventados no hay problema. Antes de que entren datos reales (L2), `cump` tiene que validar que la retención encaja con la política de borrado y con el RGPD: la ubicación en la UE y el art. 32.1.c, que exige poder restaurar la disponibilidad de los datos.

### 3.6 Opción B (no recomendada todavía)
Archivado continuo de WAL con recuperación a un momento concreto (pgBackRest o WAL-G):
- **A favor:** baja la pérdida a minutos y permite volver a "justo antes del error".
- **En contra:** es tecnología nueva y da más trabajo de operación.

**Propuesta:** la aplazamos hasta que un cliente necesite perder menos de un día. Si Álvaro ve que la Correduría lo va a pedir, hay que adelantarla.

---

## 4. Scripts (borrador, **sin probar**)

Son un esqueleto para el ensayo 0. Los nombres de servicio, base y rutas son **[POR CONFIRMAR]**.

```bash
#!/usr/bin/env bash
# backup.sh: copia diaria. Credenciales por entorno/secretos de Compose, nunca en el script.
set -euo pipefail
COMPOSE="docker compose -f /opt/varios/compose.yaml"
DIR=/var/backups/varios; STAMP=$(date -u +%Y%m%dT%H%M%SZ)
OUT="$DIR/piloto_$STAMP.dump"

$COMPOSE exec -T db pg_dump -U backup -d piloto -Fc -Z 6 > "$OUT.partial"
$COMPOSE exec -T db pg_dumpall -U backup --globals-only --no-role-passwords > "$DIR/globals_$STAMP.sql"

# Verificación mínima: el fichero se puede leer como copia de PostgreSQL
$COMPOSE exec -T db pg_restore --list < "$OUT.partial" > /dev/null
mv "$OUT.partial" "$OUT"
sha256sum "$OUT" "$DIR/globals_$STAMP.sql" > "$DIR/SHA256_$STAMP"

# Cifrado con clave pública (la privada no está en la máquina)
tar -C "$DIR" -cf - "$(basename "$OUT")" "globals_$STAMP.sql" "SHA256_$STAMP" \
  | age -r "$AGE_RECIPIENT" -o "$DIR/piloto_$STAMP.tar.age"

# Subida externa: herramienta [POR CONFIRMAR] según el proveedor elegido
# upload "$DIR/piloto_$STAMP.tar.age"

# Latido para la alerta (sección 5) y limpieza local (deja las 2 últimas)
# heartbeat_ok
ls -1t "$DIR"/piloto_*.dump | tail -n +3 | xargs -r rm --
```

**Prueba semanal automática (`restore-test.sh`).** Comprueba que la copia se puede restaurar. No comprueba el descifrado: eso queda para el ensayo mensual, porque la máquina no tiene la clave privada.
1. Levanta un contenedor de PostgreSQL desechable **de la misma versión exacta**.
2. Ejecuta `pg_restore --exit-on-error` con la última copia local. Antes carga `globals`.
3. Comprueba cuatro cosas:
   - que `alembic_version` coincide con la *head* del repositorio;
   - que las tablas clave existen y tienen filas;
   - que el número de filas de las tablas clave no ha bajado respecto a la prueba anterior;
   - que el *healthcheck* de la aplicación responde contra la BD restaurada.
4. Guarda el tiempo de cada paso y destruye el contenedor.

---

## 5. Vigilancia

| Alerta | Condición | Quién la recibe | Runbook |
|---|---|---|---|
| Sin copia | no hay ninguna copia externa correcta en las últimas 26 h | Juan y Álvaro **[POR CONFIRMAR canal]** | §6, paso "Fallo de copia" |
| Restauración semanal fallida | `restore-test.sh` sale con error | Juan | §6 |
| Tamaño raro | la copia varía más de ±30 % respecto a la anterior (umbral hipotético, hay que ajustarlo) | Juan | §6 |
| Servicio caído | comprobación externa de disponibilidad | **[POR CONFIRMAR]** | runbook del servicio (pendiente) |

Una alerta sin runbook es ruido. Ninguna de estas se activa hasta que su paso del runbook esté escrito y ensayado.

---

## 6. Runbook de restauración (borrador)

**Antes de tocar nada:** apuntar la hora de inicio, avisar al otro socio y **no borrar el volumen dañado** (puede hacer falta para analizar qué pasó).

**Escenario 1. Datos borrados o estropeados por error; la máquina funciona.**
1. Restaurar la última copia buena en una **base aparte** (contenedor desechable). La base de producción no se toca.
2. Localizar los datos afectados y preparar el arreglo.
3. **Un socio aprueba** el arreglo antes de aplicarlo en producción.

**Escenario 2. BD corrupta; la máquina funciona.**
1. Parar la aplicación.
2. Crear un volumen nuevo y restaurar en él la última copia (`pg_restore --exit-on-error`, con `globals` primero).
3. Ejecutar las comprobaciones del §4 y arrancar la aplicación.

**Escenario 3. Máquina perdida.**
1. Crear una máquina nueva en la UE. Un socio aprueba, porque genera coste.
2. Instalar Docker, clonar el repositorio y cargar los secretos desde el gestor.
3. Descargar la última copia externa, comprobar el `sha256` y descifrarla con la clave privada que tiene el socio.
4. Restaurar, ejecutar las comprobaciones, cambiar el DNS y arrancar.

**Fallo de copia** (la alerta "Sin copia"):
1. Lanzar la copia a mano.
2. Si falla, revisar disco, credenciales y logs. Los secretos no se pegan en los registros.
3. Registrar el incidente.

**Después de cada restauración real:** postmortem.

### Reparto de las 4 h (**hipótesis sin medir**; los ensayos lo sustituyen por tiempos reales)

| Paso | Presupuesto supuesto |
|---|---|
| Detectar y decidir restaurar | 30 min |
| Máquina nueva + Docker + secretos (solo escenario 3) | 60 min |
| Descargar, verificar y descifrar | 15 min |
| `pg_restore` de unos 2 GB | 30 min |
| Comprobaciones + DNS + arranque | 30 min |
| **Margen** | 75 min |

El mayor riesgo para las 4 h no es el tamaño de la base. Está en la detección (si el fallo ocurre de noche y nadie mira) y en montar una máquina nueva a mano. Si el ensayo 1 supera las 2 h, propondré automatizar el aprovisionamiento.

---

## 7. Ensayos

| Ensayo | Dónde | Qué demuestra | Criterio de éxito |
|---|---|---|---|
| **0 · local** | Portátil, con Docker Compose y unos 2 GB de **datos inventados generados por script** | Que los scripts funcionan y cuánto tarda cada paso | Restaurada sin errores, comprobaciones del §4 correctas y tiempos anotados |
| **1 · desde cero** | Máquina nueva en la nube UE, desechable | El escenario 3 completo, con la clave del socio | Servicio de vuelta en **menos de 4 h** medidas, con una pérdida de datos igual al intervalo desde la última copia |
| **Semanal** | Host, automático | Que la copia de esa semana se puede restaurar | `restore-test.sh` en verde |
| **Mensual** | Máquina desechable, la hace un socio distinto cada vez | Restauración completa, clave y runbook | Igual que el ensayo 1. Además, el runbook se corrige con lo aprendido |
| **Incidente simulado** (trimestral) | Un socio "rompe" algo sin avisar | Detección + escenario 1 o 2 | La alerta salta y se restaura dentro de plazo |

**Informe de restauración** (plantilla para cada ensayo): fecha · quién · escenario · copia usada (marca de tiempo y `sha256`) · hora de cada paso · tiempo total · pérdida de datos real · comprobaciones · fallos encontrados · cambios en el runbook.

---

## 8. Plan de trabajo hasta el primer caso

1. Vosotros decidís lo de la sección 9 y se registra en `DECISIONS.md`.
2. Fijar la versión exacta de PostgreSQL en el `compose` y crear un usuario `backup` de solo lectura.
3. Script generador de unos 2 GB de datos inventados.
4. `backup.sh` + `restore-test.sh` + ensayo 0, con su informe.
5. Almacenamiento externo, cifrado y alerta "Sin copia".
6. Ensayo 1, con su informe y el tiempo medido.
7. **Puerta:** con el ensayo 1 en verde, se puede meter el primer caso de Correduría Ejemplo (inventado).

No doy plazos en días hasta haber hecho el ensayo 0.

---

## 9. Decisiones que necesito de los socios

1. **Almacenamiento externo:** proveedor y región UE. ¿Otro proveedor distinto del de la máquina, o el mismo en otra región? Recomiendo otro proveedor. El coste lo estima `fin`: **[POR CONFIRMAR]**.
2. **Herramienta de cifrado** (propongo `age`) y **herramienta de subida**. Las dos son tecnología nueva y van a `DECISIONS.md` con su justificación.
3. **Custodia de la clave privada:** en qué dos sitios se guarda y quién la tiene.
4. **Detección y horario:** ¿las 4 h cuentan desde el fallo o desde que lo vemos? ¿Hay alguien que atienda fuera de horario? Sin respuesta a esto, el RTO no se puede garantizar de noche ni en fin de semana.

También dejo planteadas dos preguntas, que no bloquean el ensayo 0:
- ¿Acepta la Correduría perder un día de datos? Pregunta para Álvaro con `cump`.
- ¿Mantenemos la copia de mediodía?

---

## 10. Riesgos que quedan abiertos

- **Máquina única:** durante la restauración el servicio está caído. Es aceptable con un RTO de 4 h, pero queda dicho.
- **Errores lógicos detectados tarde:** un bug que estropea datos y se descubre a los 10 días solo se recupera si la retención llega hasta ahí. Por eso propongo copias semanales y mensuales.
- **Pérdida de la clave privada:** equivale a perder todas las copias. Se mitiga con dos custodios y con la prueba mensual.
- **Ninguna de estas cifras está medida todavía.** Este plan será una hipótesis hasta que exista el informe del ensayo 1.

*Revisión pendiente:* `sec` (cifrado, credenciales y modelo de amenazas de las copias), `cump` (retención y evidencias de continuidad) y `fin` (coste del almacenamiento).
