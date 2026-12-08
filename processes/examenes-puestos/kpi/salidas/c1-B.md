# Ficha de métrica: tiempo de apertura de siniestro (versión 0, borrador)

**Piloto de Correduría Ejemplo (empresa inventada). Todos los datos son inventados.**
Preparado por Métricas para Álvaro, para la reunión del jueves. Es un borrador: no se envía ni se firma nada con el cliente.

---

## Conclusión

**Todavía no tenemos línea base para el pago.** La mediana de 22 min (n = 26) sirve como referencia interna, pero no sabemos qué mide. En la entrevista no quedó claro cuándo empieza el reloj (cuando llega el correo o cuando ella lo abre) ni cuándo acaba (cuando envía el parte o cuando lo registra en el programa). Según cómo se cronometró, la cifra puede incluir la espera en la bandeja o dejarla fuera, y esa es la parte que más cambia el resultado.

**Para el jueves propongo cerrar dos cosas:**
1. Fijar la definición: inicio, fin y calendario. Más abajo van las opciones y mi recomendación.
2. Volver a medir la línea base con esa definición y con marcas de hora del sistema antes de empezar el piloto. La cifra de 22 min se presenta como estimada, no como línea base del pago.

**Confianza en la cifra actual: baja.** El punto más débil es la medición, porque la definición no está fijada.

---

## 1. La ficha

| Apartado | Contenido |
|---|---|
| **Nombre** | Tiempo de apertura de siniestro |
| **Decisión que depende de ella** | El segundo pago del piloto 50/50. La métrica y el objetivo los firman los socios. |
| **Fórmula (propuesta, pendiente de decidir)** | Mediana, por siniestro, de los **minutos laborables** entre la **llegada del aviso al buzón** y el **registro del siniestro en el programa de gestión**. Se informa partida en dos tramos: **espera** (de la llegada a la apertura del correo) y **trabajo activo** (de la apertura al registro). |
| **Unidad** | Minutos laborables. |
| **Calendario** | [POR CONFIRMAR] Horario de la oficina (propuesta: de lunes a viernes, de 9:00 a 18:00) y festivos de la provincia de la oficina. Un aviso que llega a las 17:50 y se abre a las 9:10 del día siguiente cuenta 20 min, no 15 h. |
| **Denominador** | Avisos de siniestro recibidos por [POR CONFIRMAR: canal (¿solo correo o también teléfono?), ramo (¿todos o solo hogar?), oficina] en el periodo y registrados en el programa. |
| **Fuente** | Inicio: hora de recepción del correo en el servidor del cliente. Apertura: [POR CONFIRMAR si algún sistema la registra; ver el apartado 5]. Fin: hora de alta del expediente en el programa de gestión. Se exporta en agregado o seudonimizado, sin datos personales. |
| **Frecuencia** | Semanal durante el piloto. |
| **Línea base** | **Sin fijar.** Hay una referencia estimada (apartado 2) que no vale para el pago. La línea base buena es la que se mida otra vez con esta definición (apartado 4). |
| **Objetivo y alerta** | Los fijan los socios después de tener la línea base. Alerta propuesta: dos semanas seguidas por encima de la línea base. |
| **Exclusiones** | [POR CONFIRMAR con el cliente] Propuesta: avisos duplicados del mismo siniestro (se cuenta uno), avisos que no son siniestros (consultas, reclamaciones) y registros sin hora de llegada. Cada semana se publica cuántos se excluyen y por qué. |
| **Factores externos que hay que vigilar** | Temporada (por ejemplo, episodios de lluvia), altas o bajas en el equipo, vacaciones, cambios en el programa de gestión. |
| **Versión y dueño** | Versión 0 (borrador). Dueño: Métricas. Pasa a versión 1 cuando los socios fijen inicio, fin y calendario. A partir de ahí, cualquier cambio abre una versión nueva y se informan las dos cifras. |

---

## 2. Lo que dicen los datos de hoy (referencia, no línea base)

| | Valor |
|---|---|
| Método | Cronometrado por la propia tramitadora durante dos semanas [fechas POR CONFIRMAR] |
| Muestra | 30 siniestros cronometrados. Se excluyen 4 porque falta la hora de llegada del aviso, así que quedan **26 válidos**. |
| Mediana | **22 min** |
| Percentil 90 | 58 min |
| Media | 31 min |
| Rango (mínimo y máximo) | [POR CONFIRMAR: no viene en los datos] |
| Espera y trabajo activo por separado | **No disponible** |

**Cómo leer estas cifras:**
- **Hecho:** la media (31 min) supera bastante a la mediana (22 min). Unos pocos siniestros largos tiran de la media hacia arriba. Por eso la cifra de referencia es la mediana, nunca la media.
- **Hecho:** con 26 casos, el percentil 90 depende de los 2 o 3 siniestros más lentos. Es una cifra frágil y se presenta como orientativa.
- **Hipótesis:** si el reloj empezaba al abrir el correo, los 22 min se acercan al trabajo activo y dejan fuera la espera en la bandeja. Si empezaba con la llegada, incluyen esa espera. No podemos saber cuál de las dos fue, y quizá no se hizo igual en todos los casos.
- **Hipótesis:** que falte la hora de llegada en 4 casos apunta a que no siempre la tenía a mano. Si en otros casos usó la hora de apertura en su lugar, la muestra mezcla dos definiciones.
- **Límite:** cronometrarse a uno mismo durante dos semanas suele acelerar el trabajo y añade errores de registro. Las marcas de hora del sistema evitan las dos cosas.

**Frase para el jueves (uso interno):**
> «Mediana de 22 min y percentil 90 de 58 min en 26 aperturas cronometradas durante dos semanas. Está estimada, sin saber si incluye la espera en la bandeja. No sirve todavía para el pago.»

**Lo que no hay que decir:** «abren un siniestro en 31 minutos de media» ni ningún porcentaje de mejora. No hay línea base con definición fijada, y sin ella no hay ROI.

---

## 3. Decisión para los socios: dónde empieza y dónde acaba el reloj

| Opción | Qué mide | A favor | En contra |
|---|---|---|---|
| **A. De la llegada al registro (recomendada)** | Lo que espera el asegurado más el trabajo de la tramitadora | Las dos marcas de hora salen de sistemas, nadie tiene que cronometrar. Es lo que nota el cliente. Recoge la espera en la bandeja, que el sistema puede reducir si clasifica los avisos al momento. | Incluye esperas que el sistema no controla del todo, como la carga de trabajo o las ausencias. Hay que separarlas en el informe. |
| B. De la apertura al registro | Solo el trabajo activo | Es lo que más se le puede atribuir a la IA. | Hace falta registrar la hora de apertura, que quizá ningún sistema guarda. Deja fuera la espera. |
| C. De la llegada al envío del parte | Lo que espera el asegurado hasta tener el parte | Tiene sentido de cara al asegurado. | Hay que confirmar si el envío del parte queda registrado con su hora. Si el parte sale antes del registro, se pierde el paso final. |
| D. De la apertura al envío del parte | Trabajo activo parcial | Ninguna ventaja clara. | Las dos marcas son las más difíciles de obtener del sistema. |

**Recomendación (propuesta):** la opción A como métrica del pago, informada siempre en sus dos tramos (espera y trabajo activo). Así el informe de valor podrá distinguir lo que reduce el sistema, normalmente el trabajo activo, de lo que depende de otras cosas. **Lo deciden los socios.** Elijan la que elijan, queda fijada en la ficha antes de medir otra vez, y no se cambia a mitad del piloto.

---

## 4. Cómo medir la línea base de verdad (propuesta)

1. Fijar la definición (apartado 3) y el calendario laborable, y pasar la ficha a la versión 1.
2. Pedir al cliente una exportación agregada o seudonimizada con la hora de llegada de cada aviso y la hora de alta en el programa, de un periodo antes del piloto: propongo **un mes completo, con al menos 40 avisos válidos**. Es un criterio prudente, no un cálculo formal. Ese cálculo necesita conocer la variabilidad, y con 26 casos cronometrados todavía no la conocemos bien.
3. Revisar la calidad de los datos antes de calcular: registros sin hora, duplicados, festivos del periodo y valores imposibles (por ejemplo, un registro anterior a la llegada). Se publica lo que se excluye.
4. Informar mediana, percentil 90 y rango, cada tramo por separado, con método y muestra.
5. Si se elige la opción B o se quiere el desglose, cronometrar en paralelo una submuestra del trabajo activo hasta que el sistema registre la hora de apertura.

---

## 5. Lo que falta y a quién se le pide

| Pendiente | A quién | Por qué importa |
|---|---|---|
| Inicio, fin y calendario de la métrica | Socios | Sin ellos no hay definición, ni línea base, ni pago defendible |
| Objetivo del piloto | Socios, cuando haya línea base | No hay objetivo sin línea base |
| Si algún sistema registra la hora de apertura del correo y la de envío del parte | Arquitecto de procesos (proj) | Si no se registran, el desglose en espera y trabajo activo necesita un registro nuevo en el proceso |
| Canal, ramo y oficina incluidos, y exclusiones | Socios con el cliente | Fijan el denominador |
| Fechas de las dos semanas cronometradas, rango de los 26 casos y cómo cronometró en cada caso | Tramitadora del cliente, a través de Álvaro | Ayudan a interpretar la referencia de 22 min |

---

## 6. Recorrido de la cifra de 22 minutos

| Paso | Estado |
|---|---|
| Pregunta | Clara: el pago 50/50. Hará falta atribuir el efecto, no basta con describir. |
| **Medición** | **Débil: no se sabe dónde empieza ni dónde acaba el reloj, y la tramitadora se cronometró a sí misma.** |
| Muestra | 26 de 30. Pequeña: se dan mediana y percentil sin decimales y sin conclusiones fuertes. |
| Comparación | Todavía no hay comparación posible. |
| Cálculo | Recalculable si recibimos los 26 registros. |
| Inferencia | No aplica todavía. |
| **Punto más débil** | **La medición. Confianza baja.** |
| Uso | Solo interno. Ninguna cifra va a la propuesta, a la web ni al cliente sin aprobación de los socios y sin sus limitaciones escritas al lado. |

---

## Notas para el socio
- No he cambiado nada del repositorio. Este documento solo existe en este mensaje.
- Si queréis guardarlo como ficha de práctica, el sitio sería `processes/` o `knowledge/plantillas/ficha-kpi.md` como ejemplo. Habría que comprobar que sigue esa plantilla, porque no he podido leerla.
