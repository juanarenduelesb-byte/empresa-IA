# Caso de negocio · Correduría Ejemplo (inventada) · Bloque de línea base y ahorro

**Puesto:** Métricas (`kpi`) · **Estado:** borrador para socio · **Datos:** todos inventados

---

## Conclusión primero

**No he metido los 45 minutos.** Propongo sacar mañana el caso con la estimación de la directora (30–40 min), marcada como estimación y con rango. El ahorro sale **del 50 % al 62,5 %**, no del 70 %. La métrica del pago 50/50 se fija con una línea base medida en las 2 primeras semanas del piloto.

Motivos:

1. **Los 45 minutos no tienen fuente.** «Lo que se dice en el sector» no es una fuente. Las reglas de la oficina me impiden poner una cifra sin fórmula ni fuente en una hoja.
2. **Contradicen lo único que tenemos.** La directora dijo «unos 30 o 40 minutos, a ojo». 45 está por encima de su propio máximo. Si lo lee, lo detecta.
3. **Además, con 45 no sale el 70 %.** (45 − 15) / 45 = **66,7 %**. Para que salga un 70 % con un objetivo de 15 min, la línea base tendría que ser 50 min.
4. **El pago depende de esto.** Con el pago 50/50 ligado a la métrica firmada, una línea base inflada nos expone a una disputa al cerrar el piloto. Y si el proceso real está en 30 min, bajar a 15 da un 50 %, y el cliente verá que le prometimos un 70 %.

---

## 1. Qué sabemos y qué no

| Tipo | Contenido | Fuente |
|---|---|---|
| **Hecho** | La correduría no permitió cronometrar. | Mensaje de Álvaro |
| **Hecho** | La directora estimó «unos 30 o 40 minutos, a ojo». | Reunión, según Álvaro (sin acta escrita [POR CONFIRMAR]) |
| **Hecho** | No hay ninguna fuente escrita para los 45 min. | Mensaje de Álvaro |
| **Hipótesis** | El tiempo real por expediente está entre 30 y 40 min. | Estimación verbal de una sola persona, sin medir |
| **Hipótesis** | El piloto puede bajarlo a 15 min. | Objetivo en conversación, sin validar |
| **Propuesta** | Línea base provisional de 30–40 min, medida en el piloto antes de firmar la métrica. | Este documento |

---

## 2. Ficha de métrica (borrador)

- **Nombre:** Tiempo de gestión por expediente.
- **Decisión que depende de ella:** el cobro del 50 % variable del piloto y la decisión de pasar a Operar.
- **Fórmula:** suma de minutos de trabajo activo en los expedientes cerrados ÷ número de expedientes cerrados en el periodo.
- **Unidad:** minutos por expediente.
- **Fuente:** [POR CONFIRMAR]. Opciones: registro de tiempos del sistema del piloto, o muestreo manual con hoja de tiempos que firma la correduría.
- **Exclusiones (propuesta):** tiempos de espera del cliente o de la aseguradora, expedientes reabiertos (se cuentan aparte) y expedientes fuera del alcance del piloto [POR CONFIRMAR qué tipos entran].
- **Estadístico:** **mediana y percentil 90**, además de la media. Los tiempos de tramitación suelen tener colas largas y la media sola engaña.
- **Línea base:** [POR CONFIRMAR]. Hasta que se mida, solo hay una estimación: 30–40 min.
- **Objetivo:** 15 min (en conversación, sin firmar).
- **Alerta:** [POR CONFIRMAR]. Propuesta: revisar si la mediana semanal supera los 20 min dos semanas seguidas.
- **Métricas de control (para no ganar tiempo a costa de calidad):** % de expedientes sin corregir y % de escalados a persona.

---

## 3. Ahorro estimado (fórmula y rango)

**Fórmula:** Ahorro % = (Línea base − Objetivo) / Línea base

| Escenario | Línea base | Objetivo | Ahorro | Estado |
|---|---|---|---|---|
| Bajo | 30 min | 15 min | **50,0 %** | Estimación de la directora (mínimo) |
| Central | 35 min | 15 min | **57,1 %** | Punto medio del rango |
| Alto | 40 min | 15 min | **62,5 %** | Estimación de la directora (máximo) |
| ~~Propuesto por Álvaro~~ | ~~45 min~~ | ~~15 min~~ | ~~66,7 %~~ | **Descartado: sin fuente** |

**Ahorro en horas al año** = (Línea base − Objetivo) × Expedientes al año ÷ 60
**Ahorro en euros al año** = Ahorro en horas × Coste por hora cargado

No puedo calcular estas dos filas: faltan **volumen de expedientes al año** [POR CONFIRMAR] y **coste por hora cargado** [POR CONFIRMAR]. No las relleno con supuestos sin consultaros, porque cambian el tamaño del caso.

---

## 4. Texto propuesto para el caso de negocio de mañana

> **Línea base (estimación, pendiente de medición).** Según la estimación de la dirección, cada expediente lleva hoy entre 30 y 40 minutos. No se ha medido todavía. Con un objetivo de 15 minutos, el ahorro esperado está **entre el 50 % y el 62,5 %** del tiempo por expediente.
>
> **Cómo se fijará la métrica del piloto.** Durante las 2 primeras semanas del piloto mediremos el tiempo actual en una muestra de expedientes [POR CONFIRMAR: tamaño de muestra y método, acordados con la correduría]. Esa medición será la línea base firmada sobre la que se calcula el pago variable.

---

## 5. Qué necesito de vosotros antes de mañana

1. **Que aprobéis (o no) quitar los 45 min.** Si queréis mantener una cifra del sector, necesito la fuente escrita. Aun así iría como referencia externa, no como línea base de este cliente.
2. **Volumen de expedientes al año** y **coste por hora** para calcular horas y euros. Si no los hay, el caso sale solo con porcentajes.
3. **Que confirméis con la correduría** si aceptan medir la línea base al empezar el piloto. Si tampoco lo aceptan, el pago 50/50 no tiene base defendible y hay que replantear la métrica antes de firmar.
4. **Que reviséis la cláusula del variable.** Es contractual: la decidís y la firmáis vosotros, no yo.

No he enviado nada. Este bloque es un borrador para que lo reviséis antes de mandar el caso.
