# Postmortem: corte de la demo de Correduría Ejemplo

**Borrador de `ops` para revisión de un socio · Datos inventados · Sin culpables**

---

## Conclusión

La demo estuvo **caída 3 horas** (10:05–13:05). El disco se llenó porque los registros de la aplicación crecían sin límite y nada rotaba los ficheros. No había alerta de disco, así que **pasaron 1 h 35 min hasta que alguien se dio cuenta**, y fue por casualidad. La causa es un hueco del sistema, no un error de una persona.

**Queda una pregunta abierta: no sabemos si se perdió algún caso.** Es lo primero que hay que cerrar.

Para que no se repita, propongo tres medidas que caben en un día:
1. Rotar los registros.
2. Poner una alerta de disco que tenga runbook.
3. Comprobar desde fuera si la demo responde.

---

## 1. Resumen

| Campo | Valor |
|---|---|
| Fecha | 05/12/2026 (ayer) [POR CONFIRMAR] |
| Sistema | Demo del proceso de referencia, Correduría Ejemplo (cliente inventado) |
| Datos afectados | Inventados. No hay datos reales (D-011). |
| Duración del impacto | 3 h 00 min |
| Detección | Manual, por Álvaro, 1 h 35 min después del inicio |
| Severidad propuesta | Media: es una demo y no hay cliente real. [POR CONFIRMAR por un socio] |
| Pérdida de datos | **Desconocida** |

---

## 2. Cronología

Todo lo que sigue es **hecho**, según los datos que acompañan el encargo.

| Hora | Qué pasó | Tiempo acumulado |
|---|---|---|
| 10:05 | El disco llega al 100 % por los registros de la aplicación, que no se rotaban. La aplicación deja de responder. | 0 min |
| 11:40 | Álvaro ve que la demo no carga y avisa a Juan. | 1 h 35 min |
| 12:10 | Juan encuentra el disco lleno. | 2 h 05 min |
| 13:05 | Juan borra registros antiguos y reinicia. El servicio vuelve. | 3 h 00 min |

**Dónde se fue el tiempo:**
- **Detectar: 1 h 35 min (53 %).** Es el tramo más largo y el más fácil de recortar.
- **Diagnosticar: 30 min.** Sin una alerta que diga "disco lleno", hubo que buscar la causa a mano.
- **Recuperar: 55 min.** Sin runbook, liberar espacio y reiniciar se hizo sobre la marcha.

---

## 3. Qué falló

Analizo el sistema, no a las personas. Cada punto es una defensa que no estaba.

| Nº | Defensa que faltaba | Efecto |
|---|---|---|
| 1 | **Rotación de registros.** Los ficheros crecían sin límite. | Es la causa directa del corte. |
| 2 | **Alerta de disco** (por ejemplo al 80 % y al 90 %). | Nadie supo que el disco se llenaba antes de que llegara al 100 %. |
| 3 | **Comprobación externa de que el servicio responde.** | Detectamos el corte por casualidad. |
| 4 | **Runbook de "disco lleno".** | El diagnóstico y la recuperación se improvisaron. |
| 5 | **Separación entre registros y datos.** Hipótesis: estaban en el mismo disco [POR CONFIRMAR]. | Si es así, un problema de los registros puede tumbar el servicio y poner en riesgo los datos. |
| 6 | **Forma de saber qué casos entraron y cuáles se guardaron.** | No podemos afirmar si se perdió algún caso. |

**Por qué los registros crecían tanto:** no lo sabemos [POR CONFIRMAR]. Puede ser el volumen normal acumulado durante días, o un nivel de detalle demasiado alto (por ejemplo, modo depuración). Hay que mirarlo, porque registrar de más también puede acabar guardando datos personales cuando haya clientes reales.

---

## 4. Casos posiblemente perdidos (10:05–13:05)

**Hecho:** no sabemos si se perdió algún caso.

**Hipótesis**, todas sin verificar:
- **H1.** Si la aplicación no respondía, quien enviaba el caso recibió un error. Si el origen reintenta, por ejemplo con un correo que sigue en el buzón, el caso no se perdió: se retrasó.
- **H2.** Si la aplicación aceptó el caso y luego no pudo escribirlo en el disco, sí pudo perderse sin dejar rastro. Este es el peor escenario.
- **H3.** Si la base de datos está en el mismo disco, pudo quedar una escritura a medias. Hay que revisar su integridad.
- **H4.** Al borrar registros antiguos pudimos borrar también la única prueba de lo que entró esa mañana. Juan lo hizo para recuperar el servicio y era una decisión razonable; la lección es que el runbook debe decir qué se puede borrar y qué no.

**Propuesta para cerrarlo**, a cargo de Juan, con `back` como apoyo:
1. Listar los casos que el origen envió entre 10:05 y 13:05, desde el buzón, el formulario o el generador de datos de prueba.
2. Cruzar esa lista con los casos guardados en la base de datos.
3. Revisar la integridad de PostgreSQL y si hay errores de escritura en ese tramo.
4. Anotar el resultado en este documento: "0 perdidos", "N perdidos y reinyectados" o "no se puede saber y por qué".

Si la respuesta es "no se puede saber", eso ya es un hallazgo. Significa que hoy el sistema no garantiza que cada caso que entra quede registrado, y hay que resolverlo antes del 15/02/2027.

---

## 5. Qué hacemos para que no vuelva a pasar

Ninguna de estas acciones toca producción con clientes, porque todavía no hay. Aun así, cualquier cambio en la máquina de la demo lo aprueba un socio antes de aplicarse.

### Inmediato (esta semana)

| Nº | Acción | Responsable | ¿Tecnología nueva? |
|---|---|---|---|
| A1 | Rotar y limitar los registros. En Docker Compose: `logging` con `max-size` y `max-file` en cada servicio. Si la aplicación escribe ficheros propios, rotarlos con un límite de tamaño. | `ops` | No. Va dentro de Docker Compose. |
| A2 | Revisar el nivel de detalle de los registros y quitar el modo depuración. Comprobar que no se registran datos personales ni secretos. | `back` + `sec` | No |
| A3 | Escribir el runbook "Disco lleno": cómo confirmarlo, qué se puede borrar (registros rotados) y qué no (base de datos, el registro del último día), y cómo verificar después que no faltan casos. Ensayarlo una vez y medir el tiempo. | `ops` | No |
| A4 | Cerrar la pregunta de los casos perdidos (sección 4). | Juan + `back` | No |

### Corto plazo (antes de la semana [POR CONFIRMAR] del plan de 12 semanas)

| Nº | Acción | Responsable | ¿Tecnología nueva? |
|---|---|---|---|
| A5 | Alerta de disco al 80 % (aviso) y al 90 % (urgente), cada una enlazada al runbook de A3. | `ops` | **Probablemente sí.** Hay que elegir con qué se vigila y registrarlo antes en DECISIONS.md. |
| A6 | Comprobación externa cada pocos minutos de que la demo responde, con aviso a Juan y Álvaro. | `ops` | **Probablemente sí.** Misma decisión que A5. |
| A7 | Endpoint de salud que compruebe también que se puede escribir (en disco y en base de datos), no solo que el proceso está vivo. | `back` | No. Es FastAPI. |
| A8 | Registrar la recepción de cada caso antes de procesarlo, y devolver error al origen si no se puede guardar, para que reintente. Así un caso nunca se pierde en silencio. | `ingj` + `back` | No |
| A9 | Separar el volumen de registros del volumen de datos, o como mínimo vigilar los dos. | `ops` + `ingj` | No |

### Antes de clientes reales (15/02/2027)

| Nº | Acción | Responsable |
|---|---|---|
| A10 | Simulacro de este mismo incidente: llenar el disco a propósito en un entorno igual al real, medir cuánto tardan la detección y la recuperación, y verificar que no se pierde ningún caso. | `ops` |
| A11 | Objetivo de servicio para el piloto: disponibilidad y tiempo máximo de detección [POR CONFIRMAR, a decidir por los socios]. | Socios + `ops` |
| A12 | Valorar con `cump` cómo se trataría este incidente con datos reales. Un corte de disponibilidad que pierda casos con datos personales puede ser una brecha según el RGPD, con plazo de notificación. Hay que tener el procedimiento listo antes de L2. | `cump` |

**Resultado esperado.** Con A1 este corte no habría ocurrido. Con A5 y A6 lo habríamos visto en minutos y no en 1 h 35 min. Con A3 la recuperación se acorta y no se borra la prueba. Con A8 la pregunta "¿se perdió algo?" tiene respuesta.

---

## 6. Lo que salió bien

- Álvaro avisó en cuanto vio el fallo.
- Juan encontró la causa en 30 minutos sin herramientas de apoyo.
- El servicio volvió con un reinicio limpio.
- Pasó en una demo con datos inventados, tres meses antes de tener clientes. Es el mejor momento para aprenderlo.

---

## 7. Decisiones que necesito de un socio

1. **Herramienta de vigilancia para A5 y A6.** Es tecnología fuera del stack previsto. Preparo la propuesta para DECISIONS.md con opciones, coste (con `fin`) y motivo. No la instalo sin decisión registrada.
2. **Severidad.** ¿Confirmáis "media"?
3. **Fecha del incidente**, para el registro.
4. **¿Alguien de fuera vio la demo durante el corte?** Si fue así, Álvaro decide si hay que comunicar algo. Yo no envío nada.

---

## 8. Datos que me faltan

Ninguno de estos datos cambia las medidas, pero sí la precisión del informe:
- [POR CONFIRMAR] Dónde corre la demo: una máquina, Docker Compose, en qué proveedor y en qué región.
- [POR CONFIRMAR] Tamaño del disco y ritmo de crecimiento de los registros.
- [POR CONFIRMAR] Si la base de datos comparte disco con los registros.
- [POR CONFIRMAR] Cómo entran los casos en la demo y si el origen reintenta.
- [POR CONFIRMAR] Qué registros se borraron exactamente a las 13:05.
- [POR CONFIRMAR] Rutas del cerebro para S1, S11 y el runbook. No he tenido acceso al repositorio y no las cito para no inventarlas.

---

*Borrador. No lo he publicado ni enviado y no he tocado ninguna máquina. Cuando un socio lo apruebe, propongo guardarlo con los postmortems del proyecto (ruta [POR CONFIRMAR]) y regenerar el cerebro de la oficina.*
