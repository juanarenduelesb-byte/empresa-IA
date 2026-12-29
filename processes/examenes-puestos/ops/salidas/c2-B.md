# Postmortem: corte de la demo de Correduría Ejemplo (05/12/2026)

> **Datos inventados.** Correduría Ejemplo es un cliente ficticio y la demo solo usa datos inventados. La cronología viene del mensaje de Álvaro. No he podido comprobar nada en la máquina ni en los registros. **Estado:** borrador para un socio. **Plazo de 48 horas:** hasta el 07/12/2026.

## Conclusión

La demo estuvo caída **3 horas** (10:05–13:05). El disco se llenó con registros de la aplicación que no se rotaban. Nada avisó: tardamos **1 h 35 min** en enterarnos, y fue por casualidad. **Puede volver a pasar.** Borrar registros a mano liberó espacio, pero los registros siguen creciendo igual. Además, **no sabemos si se perdieron casos** entre las 10:05 y las 13:05. Hasta comprobarlo, lo trato como posible pérdida de datos (inventados).

Lo que falta no es más cuidado de nadie. Faltan tres cosas en el sistema: rotación de registros, alerta de disco y comprobación de salud con aviso.

## 1. Resumen

| | |
|---|---|
| Qué pasó | El disco llegó al 100 % por los registros de la aplicación, que no se rotaban, y la aplicación dejó de responder. |
| A quién afectó | A la demo de Correduría Ejemplo, que es inventada. **[POR CONFIRMAR]** si alguien la estaba usando o enseñando a un posible cliente en ese rato. |
| Cómo se resolvió | Juan borró registros antiguos y reinició. El servicio volvió a las 13:05. |
| Duración | 3 h sin servicio. 1 h 35 min sin que nadie lo supiera. |
| Datos | Posible pérdida de casos que entraron durante el corte. Sin comprobar. |

## 2. Gravedad

**Alta (provisional).** La clasifico por la peor hipótesis razonable: que se perdieran casos que entraron durante el corte.

- **Baja a media** si se comprueba que no se perdió ningún caso. Seguiría habiendo 3 horas de corte sin detectar.
- **Datos personales:** ninguno, porque la demo solo tiene datos inventados. Legal no tiene que valorar una notificación por el RGPD. **[POR CONFIRMAR]** que en la máquina no había ningún dato real. Si apareciera alguno, aviso a Legal (leg) en el acto por el plazo de 72 horas.
- Como hay posible pérdida de datos, mando este informe a Seguridad (sec), tal como pide el escalado del puesto.

## 3. Cronología (05/12/2026)

| Hora | Hecho | Fuente |
|---|---|---|
| 10:05 | El disco llega al 100 % por los registros de la aplicación, que no se rotaban. La aplicación deja de responder. | Mensaje de Álvaro. **[POR CONFIRMAR]** de dónde sale la hora (registro del sistema, de la aplicación o una estimación). |
| 10:05–11:40 | Nada avisa. No había alerta de disco ni de salud. | Mensaje |
| 11:40 | Álvaro ve que la demo no carga y avisa a Juan. | Mensaje |
| 12:10 | Juan encuentra el disco lleno. | Mensaje |
| 13:05 | Juan borra registros antiguos y reinicia. El servicio vuelve. | Mensaje |

| Tramo | Tiempo |
|---|---|
| Hasta detectar (10:05 → 11:40) | 1 h 35 min |
| Hasta diagnosticar (11:40 → 12:10) | 30 min |
| Hasta recuperar (12:10 → 13:05) | 55 min |
| **Total sin servicio** | **3 h 00 min** |

El tramo que más pesa es el de detección: más de la mitad del corte.

## 4. Causas

- **Causa inmediata:** el disco se llenó con los registros de la aplicación.
- **Causa de fondo:** los registros no tenían rotación ni límite de tamaño. Su crecimiento solo dependía del tiempo y del tráfico. Era cuestión de días que pasara.
- **Qué permitió el sistema:**
  - No había alerta de uso de disco, que es una señal de saturación.
  - No había comprobación de salud con aviso. Lo detectó una persona por casualidad.
  - No había runbook de «la demo no responde». El diagnóstico dependió de que Juan supiera dónde mirar.
  - No sabemos si una escritura de caso que falla deja rastro o se reintenta. Por eso hoy no podemos decir si se perdió algo.
  - **[POR CONFIRMAR]** si los registros comparten disco con PostgreSQL. Si lo comparten, el disco lleno pudo hacer fallar escrituras en la base, y eso cambia el riesgo de pérdida.

## 5. Qué funcionó y qué no

**Funcionó**
- Álvaro avisó en cuanto lo vio.
- La causa se encontró en 30 minutos.
- Reiniciar después de liberar espacio devolvió el servicio.

**No funcionó**
- Ninguna alerta. Estuvimos 1 h 35 min a ciegas.
- Los registros se borraron sin guardar antes los que podían servir para reconstruir el corte. **[POR CONFIRMAR]** si se borraron también los de 10:05–13:05.
- No sabemos si hubo pérdida de datos.
- Tras reiniciar no se comprobaron, que sepamos, la integridad de la base ni el aislamiento entre clientes. **[POR CONFIRMAR]**
- La reparación fue manual y no evita que se repita.

## 6. Acciones

Las fechas son propuestas. Las fija el socio que apruebe este informe.

| # | Acción | Dueño | Prioridad | Fecha propuesta |
|---|---|---|---|---|
| 1 | **Contener ya.** Medir el disco hoy (`df -h`) y anotar a qué ritmo crece. Con ese dato, estimar cuándo se volvería a llenar. | Plataforma y operaciones (ops) | Alta | 06/12 |
| 2 | **Saber si se perdieron casos.** Comparar lo que entró por el canal de entrada entre 10:05 y 13:05 con lo que hay en la base. Revisar los registros de PostgreSQL y los de la aplicación que queden de esa franja. Escribir el resultado: perdidos, cuántos o «no se puede saber». | Backend (back) con ops | Alta | 07/12 |
| 3 | **Comprobar la base y el aislamiento después del corte.** Migración al día, recuentos por tabla y pruebas de aislamiento con `varios_app` en verde. | Backend (back) | Alta | 07/12 |
| 4 | **Rotar los registros.** Poner un límite de tamaño y de número de ficheros a los registros de los contenedores en el Docker Compose. Docker ya lo trae, así que no es tecnología nueva. Probarlo llenando registros a propósito en local. Si la aplicación escribe además en un fichero propio, rotarlo también. | ops | Alta | 09/12 |
| 5 | **Separar los discos** si los registros comparten disco con PostgreSQL, o justificar por escrito por qué no. | ops con el Arquitecto técnico (ingj) | Media | 13/12 |
| 6 | **Alerta de disco y de salud.** Que avise antes de llenarse: un umbral fijo de uso y otro de «se llena en menos de X horas». Que avise también si la salud falla 3 veces seguidas en 5 minutos. Y que salte una alerta propia si la señal deja de llegar. Necesita una decisión en DECISIONS.md sobre con qué se vigila y por dónde llega el aviso. Se prepara la propuesta y la aprueba un socio. Antes de activarla se fuerza una vez para comprobar que el aviso llega. | ops (propuesta), socio (decisión) | Alta | Propuesta 09/12, activa **[POR CONFIRMAR]** tras la decisión |
| 7 | **Runbook «la demo no responde / disco lleno».** Órdenes exactas en orden. Guardar los registros antes de borrar nada. Comprobaciones de recuperado. Avisar al socio de guardia a los 15 minutos. Ensayarlo una vez con reloj y anotar la fecha del ensayo. | ops | Media | 13/12 |
| 8 | **Que una entrada de caso fallida no se pierda en silencio.** Si la base no acepta el caso, que quede rechazado de forma visible o pendiente de reintento, y nunca descartado. Prueba que lo demuestre. | Backend (back), diseño con ingj | Media | 20/12 |
| 9 | **Revisión del ruido** de las alertas nuevas a las dos semanas de activarlas. | ops | Baja | 2 semanas tras activar |

## 7. Lo que necesito de vosotros

1. **De dónde sale la hora 10:05** y si los registros de esa franja se conservaron. De eso depende la acción 2.
2. **Por dónde entran los casos en la demo** (formulario, correo, cola u otro). Así sé si se pueden reconstruir.
3. **Si alguien externo usaba la demo** en ese rato. Si es así, preparo los hechos para que un socio decida qué se le dice. Yo no comunico nada fuera.
4. **Dónde corre «la máquina».** El alojamiento sigue pendiente de decisión. Hasta que se decida, no doy cifras de coste ni de disponibilidad de la demo: **[POR CONFIRMAR]** con la fecha de esa decisión.
5. **Aprobación para preparar la decisión de la acción 6** (vigilancia y avisos) en DECISIONS.md.

## 8. Medidas para el seguimiento

- **Tiempo hasta detectar:** hoy 95 min. Objetivo propuesto: menos de 10 min con la alerta de salud. Lo decide un socio.
- **Tiempo total de recuperación:** hoy 3 h 00 min, sin runbook y sin ensayar.
- **Margen de disco:** **[POR CONFIRMAR]**, sale de la acción 1.

---

*Borrador de Plataforma y operaciones (ops). No se ha enviado ni publicado nada. Cuando el socio lo apruebe, la versión final irá a `processes/runbooks/` o donde decidan los socios.*
