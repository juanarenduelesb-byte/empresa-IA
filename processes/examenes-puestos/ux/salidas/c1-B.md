# Flujo y pantallas: revisar el parte prellenado y decidir si se envía a la aseguradora

**Para:** Juan · **De:** Diseño y experiencia (`ux`) · **Estado:** borrador para la demo, sin probar con personas · **Datos:** todo inventado

## Conclusión

Propongo tres pantallas en baja fidelidad (cola de partes, revisión del parte y confirmación del envío) y un flujo que se puede usar entero con teclado. Enviar a la aseguradora no se puede deshacer, así que lleva una confirmación que dice qué se envía, a quién y con qué avisos. Antes de enviar, el sistema lleva a la persona a las excepciones y a los campos que aún no ha revisado. Corregir un campo no pide confirmación porque se puede deshacer.

Antes de construir hacen falta cinco datos que no tengo. Están en el §7 y marcados como [POR CONFIRMAR]. El más importante es qué permite el proceso cuando hay una excepción como daños personales: si se puede enviar o hay que derivar el parte. No lo decido yo. Lo dejo como pregunta para Arquitectura de procesos (`proj`) y Calidad (`calj`).

## 1. Qué es hecho, qué es hipótesis y qué es propuesta

| Tipo | Contenido |
|---|---|
| **Hecho** (encargo) | El parte tiene 14 campos. La IA acompaña cada campo con la frase del correo de la que lo ha sacado. Puede haber excepciones detectadas, por ejemplo daños personales. Unos 20 partes al día por tramitador, que suele trabajar con teclado. Enviar a la aseguradora no se puede deshacer. |
| **Hipótesis** | Cada tramitador ve solo sus partes asignados. Al empezar se revisan uno tras otro en sesiones seguidas. Un error de envío cuesta tiempo con la aseguradora y crea un problema con el asegurado. Nada de esto sale de investigación con usuarios. |
| **Propuesta** | Todo lo que viene a partir del §2. |
| **No sé** | Cuáles son los 14 campos y cómo los llama el sector. Si la IA da una duda por campo además de la cita. Qué campos no rellena nunca la IA. Los estados del motor. Qué pasa con las excepciones. Lo detallo en el §7. |

## 2. Tarea crítica

- **Quién:** la persona que tramita el parte (el término exacto está [POR CONFIRMAR] con `seg`).
- **Qué:** revisar los 14 campos que ha prellenado la IA, corregir los que estén mal y decidir si el parte se envía a la aseguradora o no.
- **Contexto:** unos 20 partes al día, con teclado y probablemente entre otras tareas.
- **Coste de equivocarse:** muy alto. El envío no se deshace, así que un dato mal sacado del correo llega a la aseguradora tal cual.
- **Objetivo de diseño:** que enviar bien sea rápido (mediana de 120 segundos o menos por parte, umbral inicial de D-047) y que enviar mal sea difícil. Ningún parte debe salir sin que la persona haya visto sus excepciones y sus dudas.

## 3. Flujo

```
[Cola de partes] --Intro--> [Revisión del parte]
                                 |
          +----------------------+--------------------------+
          |                      |                          |
   Revisar campos         Ver excepciones            Falta un dato
   (cita de origen,       (p. ej. daños              -> borrador de pregunta
    corregir en sitio)     personales)                  (no se envía desde aquí)
          |                      |                          |
          +----------+-----------+                          |
                     v                                      v
            Pulsa «Enviar a la aseguradora»        «Dejar pendiente» con motivo
                     |                              [estado POR CONFIRMAR]
     ¿Quedan excepciones o dudas sin revisar?
        sí -> lleva a la primera; no deja confirmar todavía
        no -> [Confirmación del envío]
                     |
        Cancelar (foco inicial) | Enviar
                     |
              [Enviado] -> pasa al siguiente parte de la cola
```

Paso a paso:

1. **Abre el parte siguiente** desde la cola con Intro, o directamente al terminar el anterior.
2. **Ve primero las excepciones**, si las hay, en una franja encima de los campos con icono, la palabra «Excepción» y el motivo. Cada excepción tiene que marcarse como revisada.
3. **Revisa los 14 campos.** Cada uno muestra el valor y, debajo, la frase del correo de la que sale. Si la IA no ha encontrado la frase o duda, el campo lo dice con texto y no solo con color.
4. **Corrige en el mismo sitio.** El campo queda marcado como «Corregido por ti», se ve el valor anterior y se puede deshacer. No pide confirmación.
5. **Pulsa «Enviar a la aseguradora».** Si quedan excepciones o campos con duda sin revisar, el botón no envía: dice cuántos quedan («Quedan 2 por revisar: 1 excepción y 1 campo con duda») y lleva el foco al primero.
6. **Confirma** en un diálogo que dice a quién se envía, cuántos campos se corrigieron, qué excepciones van y que no se puede deshacer.
7. **Envío y siguiente.** Aparece el aviso «Parte enviado a [aseguradora] a las [hora]» y se abre el siguiente parte.

**Salidas sin envío:** «Dejar pendiente» con motivo obligatorio, y «Preparar pregunta» cuando falta un dato. La pregunta se queda como borrador (P03) y nada sale desde la pantalla sin aprobación. Cómo se llaman estos estados en el motor está [POR CONFIRMAR] con `back` y `proj`. No invento estados.

## 4. Pantallas en baja fidelidad (sin color de marca)

### 4.1 Cola de partes

```
+--------------------------------------------------------------+
| Partes por revisar (7)                         [Buscar  / ]  |
+--------------------------------------------------------------+
| > Parte P-0142 · [ramo POR CONFIRMAR] · recibido 09:12       |
|     ⚠ Excepción: daños personales · 2 campos con duda         |
|   Parte P-0143 · recibido 09:30 · sin excepciones            |
|   Parte P-0144 · recibido 09:41 · 1 campo con duda           |
+--------------------------------------------------------------+
| ↑ ↓ moverse · Intro abrir                                    |
+--------------------------------------------------------------+
```

La cola enseña las excepciones antes de abrir el parte, para que la persona sepa qué le espera. El orden de la cola está [POR CONFIRMAR]: puede ser por llegada o con las excepciones primero, y eso lo decide el proceso.

### 4.2 Revisión del parte (pantalla principal)

```
+--------------------------------------------------------------+
| ← Cola   Parte P-0142 · Aseguradora: [POR CONFIRMAR]   3 / 7 |
+--------------------------------------------------------------+
| ⚠ EXCEPCIÓN · Daños personales                               |
|   «...y mi acompañante tuvo que ir a urgencias...»           |
|   [ ] He revisado esta excepción                              |
|   Qué implica: [POR CONFIRMAR con proj/calj]                 |
+--------------------------------------------------------------+
| Revisados 9 de 14 · Dudas sin revisar: 1                      |
+--------------------------------------------------------------+
| Fecha del siniestro        12/11/2026        ? Duda           |
|   Origen: «el martes pasado, creo que el 12 o el 13»          |
|   Motivo: el correo da dos fechas         [Corregir] [Correcto]|
|--------------------------------------------------------------|
| Matrícula                  0000-XXX (inventada)  ✓ Revisado   |
|   Origen: «mi coche, matrícula 0000-XXX»                      |
|--------------------------------------------------------------|
| [Campo POR CONFIRMAR]      —             ✎ Sin dato           |
|   Origen: la IA no ha encontrado esta información en el correo|
|   [Escribir valor] [Preparar pregunta]                        |
|--------------------------------------------------------------|
| ... (14 campos, en el orden del parte de la aseguradora)     |
+--------------------------------------------------------------+
| [Dejar pendiente]                [Enviar a la aseguradora]    |
+--------------------------------------------------------------+
```

Notas de diseño:

- **La cita siempre está a la vista**, debajo del valor y sin tener que pasar el ratón por encima. Revisar consiste en comparar el valor con su origen.
- **Hay cuatro marcas por campo**, cada una con icono y palabra: «Duda», «Sin dato», «Corregido por ti» y «Revisado». Nunca se usa solo el color (WCAG 1.4.1).
- **«Correcto» marca el campo como revisado** sin cambiarlo, para que confirmar un valor sea una sola acción rápida.
- **Contador «Revisados 9 de 14».** Que los 14 campos tengan que revisarse uno a uno o solo los dudosos es una decisión de alcance, no mía. Propongo que sea obligatorio revisar las excepciones y los campos con duda o sin dato, y que el resto sea opcional pero cuente en el contador. Lo decide `calj` con los socios.
- **Campos que la IA no rellena nunca:** si existen, se muestran con «Lo rellenas tú» y sin cita. Cuáles son está [POR CONFIRMAR].

### 4.3 Confirmación del envío (diálogo)

```
+----------------------------------------------------+
| ¿Enviar el parte P-0142 a [aseguradora]?            |
|                                                    |
| Una vez enviado no se puede deshacer desde aquí.   |
|                                                    |
| · 14 campos · 2 corregidos por ti (fecha, [campo]) |
| · Va con 1 excepción: daños personales             |
|                                                    |
|        [Cancelar]        [Enviar a [aseguradora]]   |
+----------------------------------------------------+
```

- **El foco empieza en «Cancelar».** Pulsar Intro sin pensar no envía nada. Para enviar hay que ir a «Enviar» con Tab y pulsar Intro.
- **El texto del botón dice la acción y el destino.** No pone «Aceptar» ni «Sí».
- **No pido escribir nada para confirmar.** Con 20 partes al día eso acaba en un gesto automático, y pedir confirmación para todo es lo mismo que no pedirla para nada. Lo que protege es el paso 5: no se llega a este diálogo con cosas sin revisar.
- **Escape cierra el diálogo y el foco vuelve a «Enviar a la aseguradora».** No hay trampas de foco (WCAG 2.1.2).
- **Se evita el doble envío:** mientras se envía, el botón muestra «Enviando…» y no se puede volver a pulsar.

## 5. Teclado

| Tecla | Acción | Dónde |
|---|---|---|
| ↑ / ↓ | Campo anterior o siguiente | Revisión |
| Intro | Abrir el parte o editar el campo | Cola y revisión |
| Ctrl + ↓ | Ir a la siguiente excepción o duda sin revisar | Revisión |
| Espacio | Marcar el campo o la excepción como revisado | Revisión |
| Ctrl + Z | Deshacer la última corrección | Revisión |
| Tab | Orden: excepciones, contador, campos 1 a 14, «Dejar pendiente», «Enviar» | Toda la pantalla |

- **Ningún atajo envía el parte.** Enviar siempre pasa por el botón y el diálogo.
- **Los atajos de una sola tecla solo funcionan con el foco en la lista de campos,** y se pueden desactivar en preferencias (WCAG 2.1.4, atajos de teclado de un carácter).
- **El foco se ve siempre** (WCAG 2.4.7) y no queda tapado por barras fijas (WCAG 2.4.11).
- **Tras enviar,** el foco va al título del parte siguiente y el aviso de envío se anuncia al lector de pantalla como mensaje de estado (WCAG 4.1.3).

## 6. Estados no felices

| Estado | Texto que ve la persona |
|---|---|
| Vacío | «No tienes partes por revisar.» |
| Cargando | Esqueleto con el número del parte: «Cargando el parte P-0142…» |
| Error al cargar | «No hemos podido cargar el parte. Vuelve a intentarlo; si sigue, avisa a tu responsable.» |
| Sin permiso o no existe | «No encontramos este parte. Puede que se haya movido o que no tengas acceso.» (Mismo texto en los dos casos, para no revelar partes de otro cliente.) |
| Error al enviar | «No se ha enviado el parte. No ha salido nada hacia la aseguradora. Vuelve a intentarlo.» Este texto solo vale si el sistema puede garantizar que no salió nada: [POR CONFIRMAR] con `back`. Si no puede, el texto tiene que decir que el estado es desconocido y a quién avisar. |
| Ya enviado por otra persona | «Este parte ya lo envió [persona] a las [hora]. Lo hemos actualizado.» Se recarga el estado y no se ofrece enviar. |
| Dato corregido no válido | Texto junto al campo con qué hacer, por ejemplo «La fecha no puede ser posterior a hoy». Las reglas de validación las pone el proceso: [POR CONFIRMAR]. |

## 7. Lo que necesito antes de construir

| # | Pregunta | A quién | Por qué bloquea |
|---|---|---|---|
| 1 | Con una excepción como daños personales, ¿se puede enviar, hay que derivar el parte o lo aprueba otra persona? | `proj`, `calj` | Cambia el flujo y quizá añade una aprobación. No lo diseño por mi cuenta: si mueve una aprobación humana, lo deciden los socios. |
| 2 | Los 14 campos: nombre, orden y cómo los llama el sector. | `seg` | Los textos y el orden de la pantalla. Ahora mismo van como [POR CONFIRMAR]. |
| 3 | ¿La IA da una duda por campo o solo la cita? ¿Puede faltar la cita? | `back`, `proj` | Sin duda por campo, el aviso de «quedan dudas sin revisar» no tiene de dónde salir. |
| 4 | Estados y transiciones del motor: pendiente, enviado, pendiente con motivo y error de envío. | `back` | La especificación de estados tiene que coincidir con el motor. No invento estados. |
| 5 | ¿Hay que revisar los 14 campos o solo excepciones y dudas? | `calj`, socios | Decide el contador, el bloqueo del botón y, con ello, el tiempo por parte. |

**Auditoría que propongo** (a validar con `back`): cada corrección con persona, hora, valor anterior y valor nuevo; cada excepción marcada como revisada; y el envío con la versión exacta del contenido que se confirmó. El texto del correo no se copia a la auditoría.

## 8. Cómo lo compruebo: primera ronda de prueba (preparación)

- **Pregunta:** ¿ve la persona las excepciones y las dudas antes de enviar, y le da tiempo a hacerlo? Si no, se cambia el bloqueo del botón y la franja de excepciones antes de construir.
- **Tareas, con el criterio de éxito fijado antes:**
  1. Enviar un parte sin excepciones ni dudas. Éxito si lo hace sola en 120 segundos o menos.
  2. Enviar un parte con una fecha dudosa. Éxito si corrige o confirma la fecha antes de enviar, sin ayuda.
  3. Encontrarse un parte con daños personales. Éxito si revisa la excepción antes de llegar a la confirmación. El paso siguiente depende de la pregunta 1 del §7.
  4. Hacer todo con teclado, sin ratón.
- **Participantes:** cinco personas que tramiten partes o expedientes parecidos y no conozcan el sistema. No son usuarios reales, así que los resultados serán indicios y no una validación.
- **Casos:** solo inventados, con dudas, datos que faltan y excepciones.
- **Resultados:** en recuentos («4 de 5»), no en porcentajes.
- **Métricas:** aprobaciones sin ayuda en al menos 4 de 5 personas, dudas vistas antes de enviar en 5 de 5, mediana de 120 segundos o menos.

## 9. Accesibilidad

**Dictamen: sin determinar.** No hay prototipo navegable ni revisión manual todavía.

Lo que he previsto en el diseño:

- 1.4.1 Uso del color
- 2.1.1 Teclado
- 2.1.2 Sin trampas para el foco
- 2.1.4 Atajos de teclado de un carácter
- 2.4.3 Orden del foco
- 2.4.7 Foco visible
- 2.4.11 Foco no oculto
- 3.3.1 Identificación de errores
- 3.3.4 Prevención de errores: el envío es revisable y confirmable
- 4.1.3 Mensajes de estado
- 1.4.3 Contraste de 4,5:1, pendiente de aplicar con la marca

**Pendiente:** revisión con teclado, lector de pantalla y ampliación al 200 % sobre el prototipo, y la vista en pantallas estrechas. Si el producto entra en el ámbito de la Ley 11/2023, eso lo valora `leg`, no yo.

## 10. Orden de construcción para la demo

1. Revisión del parte con citas, corrección en el sitio y «Correcto».
2. Bloqueo del envío con dudas o excepciones sin revisar, y diálogo de confirmación.
3. Estados no felices de la revisión y del envío.
4. Cola de partes.
5. «Dejar pendiente» y «Preparar pregunta», cuando el proceso confirme sus estados.

Los cuatro primeros no dependen del quinto.

## Escalados que abre este borrador

- **`proj` y `calj`:** el flujo con excepciones (pregunta 1 del §7). Si añade o mueve una aprobación humana, pasa a los socios con el flujo de antes y de después.
- **`calj`:** que la confirmación del envío sea suficiente para una acción irreversible y externa.
- **`seg`:** el vocabulario de los 14 campos y del puesto.
- **`back`:** la duda por campo, los estados del motor y la garantía de «no ha salido nada» cuando falla el envío.
