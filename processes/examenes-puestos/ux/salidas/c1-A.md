# Revisión y envío del parte prellenado: flujo y pantallas (borrador para la demo)

**Para:** Juan · **De:** Diseño y experiencia (`ux`) · **Estado:** borrador, pendiente de revisión de un socio
**Datos:** todos los ejemplos son inventados y se marcan como tales. No hay datos reales.

---

## 1. Conclusión

Propongo **una sola pantalla de trabajo en dos columnas**: el parte (14 campos) a la izquierda y el correo original a la derecha. Cada campo muestra la frase de la que la IA lo sacó. El tramitador recorre los campos con el teclado, confirma o corrige cada uno y elige entre tres decisiones: **Enviar a la aseguradora**, **Devolver sin enviar** o **Dejar pendiente**.

Enviar es irreversible. Por eso:
- el botón Enviar no se activa hasta que todos los campos están revisados y todas las excepciones se han reconocido de forma explícita;
- antes de enviar sale una confirmación con el resumen, y el foco cae por defecto en «Volver», no en «Enviar».

Lo reversible (marcar un campo como revisado, corregirlo, dejar el parte pendiente) no pide confirmación.

Queda abierto lo siguiente, y cada punto cambia el diseño (detalle en §8): los nombres de los 14 campos, si se puede enviar un parte que tiene daños personales y si la IA da algún grado de confianza además de la frase de origen.

---

## 2. Hecho, hipótesis y propuesta

| Tipo | Contenido |
|---|---|
| **Hecho** (del encargo) | El parte tiene 14 campos. La IA marca cada campo con la frase del correo de la que lo ha sacado. Puede haber excepciones detectadas (por ejemplo, daños personales). El tramitador hace unos 20 partes al día y suele usar el teclado. Enviar a la aseguradora no se puede deshacer. Es para una demo con casos inventados. |
| **Hipótesis** | El tramitador conoce el sector y no necesita que le expliquen qué es cada campo. Algunos campos pueden quedar sin frase de origen porque el correo no traía el dato. El tramitador puede corregir campos antes de enviar. Hay una cola de partes pendientes desde la que se entra a cada uno. |
| **Propuesta** | Todo lo que sigue: flujo, pantallas, textos, estados y atajos. |

No tengo un grado de confianza numérico por campo, así que no lo diseño como si existiera. La incertidumbre se muestra con lo que sí sabemos: si hay frase de origen, si la frase coincide literalmente con el valor y si hay excepciones.

---

## 3. Quién, qué y en qué contexto

- **Quién:** el tramitador de siniestros de la correduría. No es técnico. Hace unos 20 partes al día y trabaja con teclado.
- **Qué tarea hace:** comprobar que el parte prellenado dice lo mismo que el correo y decidir si sale hacia la aseguradora.
- **Qué está en juego:** un envío erróneo no se puede deshacer. Un parte lento tampoco sirve, porque son 20 al día.
- **Cómo mido si funciona:** tareas completadas sin ayuda, errores que llegan a enviarse y tiempo por parte (ver §6).

---

## 4. Flujo

```
Cola de partes
   │  (Intro sobre un parte)
   ▼
Revisión del parte ──────────────────────────────┐
   │ recorrer 14 campos: confirmar / corregir    │
   │ reconocer cada excepción                    │
   │                                             │
   ├─► Dejar pendiente ─► vuelve a la cola (sin confirmación, reversible)
   ├─► Devolver sin enviar ─► pide motivo ─► cola (reversible: se puede reabrir)
   │
   └─► Enviar (solo si 14/14 revisados y excepciones reconocidas)
          ▼
       Confirmación (foco en «Volver»)
          ├─► Volver ─► Revisión
          └─► Enviar definitivamente
                 ▼
              Enviando… ─► Enviado (justificante) ─► siguiente parte
                        └► Error de envío ─► el parte sigue sin enviar; reintentar
```

Reglas del flujo:
1. **Revisado ≠ correcto según la IA.** Un campo solo cuenta como revisado cuando el tramitador lo confirma o lo corrige. La IA no deja ningún campo revisado.
2. **Excepciones primero.** Si hay excepciones, aparecen arriba del todo y hay que reconocerlas una a una antes de poder enviar.
3. **Daños personales.** Que un parte con daños personales se pueda enviar desde aquí, o que tenga que ir por otro camino, es una decisión de alcance que no me toca a mí: **[POR CONFIRMAR con `proj` y `seg`]**. El diseño admite las dos opciones (ver estado E6 en §7).
4. **Al terminar, pasa al siguiente.** Tras enviar o devolver, se abre el siguiente parte de la cola para no romper el ritmo.

---

## 5. Pantallas (baja fidelidad)

### 5.1 Cola de partes

```
┌──────────────────────────────────────────────────────────────────┐
│ Partes por revisar (7)                          [Datos inventados]│
├──────────────────────────────────────────────────────────────────┤
│ ▸ P-DEMO-0012 · Recibido 09:14 · ⚠ 1 excepción · 3 sin origen     │
│   P-DEMO-0013 · Recibido 09:31 · Sin excepciones · 0 sin origen   │
│   P-DEMO-0014 · Recibido 09:40 · Pendiente (dejado por ti 10:02)  │
└──────────────────────────────────────────────────────────────────┘
 ↑/↓ moverse · Intro abrir
```

- Cada fila dice en texto, no solo con color, cuántas excepciones tiene y cuántos campos no tienen origen.
- Orden por defecto: por hora de llegada. Ordenar por excepciones lo dejo como opción **[POR CONFIRMAR con `seg`]**.

### 5.2 Revisión del parte (pantalla principal)

```
┌──────────────────────────────────────────────────────────────────────────────┐
│ Parte P-DEMO-0012 · Datos inventados          Revisados 9 de 14 · 1 excepción │
├──────────────────────────────────────────────────────────────────────────────┤
│ ⚠ EXCEPCIÓN: posibles daños personales                                        │
│   La IA lo ha detectado en: «…el otro conductor dijo que le dolía el cuello…» │
│   [ Ver en el correo ]  [ Lo he revisado ]                                    │
├───────────────────────────────────────┬──────────────────────────────────────┤
│ CAMPOS DEL PARTE                      │ CORREO ORIGINAL                       │
│                                       │                                      │
│ ✓ Campo 1 [nombre por confirmar]      │ De: [inventado]                       │
│   Valor: «12/11/2026»                 │ Asunto: Golpe en el aparcamiento      │
│   Sacado de: «fue el martes 12»       │                                      │
│   Revisado por ti                     │ …el martes 12 por la tarde, al        │
│                                       │ ▌salir del aparcamiento▐ …            │
│ ▸ Campo 2 [nombre por confirmar]      │                                      │
│   Valor: «Aparcamiento C/ Inventada 3»│ (la frase del campo con foco aparece  │
│   Sacado de: «al salir del            │ subrayada, con marco y la etiqueta    │
│   aparcamiento»                       │ «Origen del campo 2»)                 │
│   ⓘ La frase no contiene la dirección │                                      │
│     completa. Compruébala.            │                                      │
│   [Confirmar] [Corregir]              │                                      │
│                                       │                                      │
│ ○ Campo 7 [nombre por confirmar]      │                                      │
│   Valor: vacío                        │                                      │
│   Sin origen: la IA no ha encontrado  │                                      │
│   este dato en el correo.             │                                      │
│   [Escribir valor] [Dejar vacío]      │                                      │
├───────────────────────────────────────┴──────────────────────────────────────┤
│ [Dejar pendiente]   [Devolver sin enviar]   [Enviar a la aseguradora] (inactivo)│
│ Para enviar faltan: 5 campos por revisar · 1 excepción por reconocer          │
└──────────────────────────────────────────────────────────────────────────────┘
```

Cómo se ve la incertidumbre de la IA (sin inventar una cifra de confianza):

| Situación del campo | Qué ve el tramitador |
|---|---|
| Hay frase de origen y contiene el valor tal cual | Valor + «Sacado de: …» |
| Hay frase de origen, pero el valor no aparece literal (la IA ha interpretado) | Lo anterior + aviso «La frase no dice exactamente esto. Compruébalo.» |
| No hay frase de origen | «Sin origen: la IA no ha encontrado este dato en el correo.» Campo vacío; nunca se rellena con un valor sin origen. |
| Corregido por el tramitador | «Corregido por ti. Valor de la IA: …» (se conserva para la traza) |

La comparación literal entre valor y frase es una regla fija (código), no una opinión de la IA. Encaja con «código fijo para reglas; IA para lenguaje».

### 5.3 Devolver sin enviar

```
┌──────────────────────────────────────────┐
│ Devolver el parte sin enviarlo            │
│ Motivo (obligatorio):                     │
│ ( ) Faltan datos que hay que pedir        │
│ ( ) Requiere tratamiento especial         │
│ ( ) Otro: [__________________]            │
│                    [Cancelar] [Devolver]  │
└──────────────────────────────────────────┘
```
La lista de motivos está **[POR CONFIRMAR con `seg`]**. Devolver es reversible: el parte se puede reabrir desde la cola.

### 5.4 Confirmación de envío (irreversible)

```
┌──────────────────────────────────────────────────────────┐
│ ¿Enviar el parte P-DEMO-0012 a la aseguradora?            │
│                                                          │
│ Esto no se puede deshacer.                                │
│                                                          │
│ Destino: [aseguradora inventada]                          │
│ Campos: 14 de 14 revisados · 2 corregidos por ti          │
│ Campos vacíos: 1 (campo 7)                                │
│ Excepciones: 1 reconocida (posibles daños personales)     │
│                                                          │
│            [ Volver al parte ]   [ Enviar definitivamente ]│
└──────────────────────────────────────────────────────────┘
```
- El foco cae en **«Volver al parte»**. Así un Intro de más no envía nada.
- Para enviar desde el teclado: Tab hasta «Enviar definitivamente» e Intro, o el atajo de §5.6.
- El resumen deja a la vista lo que tiene consecuencias: correcciones, campos vacíos y excepciones.

### 5.5 Resultado

- **Enviando:** «Enviando el parte… No cierres esta pantalla.» Se bloquea un segundo clic para no enviar dos veces.
- **Enviado:** «Parte P-DEMO-0012 enviado a [aseguradora inventada] a las 10:15. Justificante: [referencia]. Siguiente parte en la cola: P-DEMO-0013.» [Abrir siguiente]
- **Error de envío:** «No se ha podido enviar. El parte sigue sin enviar y no se ha perdido nada. Motivo: [texto del sistema]. [Reintentar] [Dejar pendiente]»
- **Resultado dudoso** (no llega respuesta): «No sabemos si el envío ha llegado. No lo reenvíes todavía: lo estamos comprobando.» No se permite reintentar hasta tener el estado. Ver E10.

### 5.6 Teclado

| Acción | Tecla propuesta |
|---|---|
| Campo siguiente / anterior | ↓ / ↑ (con el foco en la lista de campos) |
| Confirmar el campo con foco | Intro |
| Corregir el campo con foco | F2 (Esc cancela la edición) |
| Ver el origen en el correo | Alt+O |
| Saltar a la siguiente excepción o campo sin revisar | Alt+N |
| Dejar pendiente | Alt+P |
| Devolver sin enviar | Alt+D |
| Abrir la confirmación de envío | Ctrl+Intro (solo si está activo) |

- No hay atajos de una sola letra. Así se cumple WCAG 2.1.4 (atajos de un carácter) y se evita escribir en un campo y disparar una acción sin querer.
- Los atajos se muestran en las propias etiquetas de los botones y en una ayuda que se abre con «?» o Alt+H.
- Los atajos concretos se validan en la prueba con usuarios.

---

## 6. Prueba de usabilidad (plan; **no realizada**)

No he probado nada con usuarios. Este es el plan; los resultados quedan **[POR CONFIRMAR]**.

- **Participantes:** 5 tramitadores o perfiles parecidos. Quién y cómo los conseguimos lo decide un socio **[POR CONFIRMAR]**. Solo con casos inventados.
- **Prototipo:** clicable en baja fidelidad, con 4 partes inventados:
  1. limpio, 14 campos con origen;
  2. 3 campos sin origen;
  3. un campo cuyo valor no coincide con la frase (trampa: el valor está mal);
  4. con excepción de daños personales.
- **Tareas:** revisar y decidir cada parte solo con teclado, sin ayuda.
- **Métricas:**
  - partes decididos sin ayuda (objetivo propuesto: 5 de 5 en los partes 1, 2 y 4);
  - errores que llegan al envío (objetivo propuesto: 0; el parte 3 es la prueba de fuego);
  - tiempo por parte (sin objetivo hasta tener una referencia AS-IS **[POR CONFIRMAR con `proj`]**);
  - envíos accidentales (objetivo: 0).
- **Criterio:** si alguien envía el parte 3 sin corregirlo, el diseño ha fallado y se itera antes de la demo.

---

## 7. Estados y errores para Backend (`back`)

Estados del parte:

| Id | Estado | Qué permite la interfaz |
|---|---|---|
| E1 | `por_revisar` | Abrir y revisar |
| E2 | `en_revision` (lo tiene abierto un tramitador) | Los demás ven «Lo está revisando [persona]» y no pueden editarlo. ¿Hay bloqueo por usuario? **[POR CONFIRMAR]** |
| E3 | `pendiente` | Volver a abrirlo |
| E4 | `devuelto` (con motivo) | Reabrirlo |
| E5 | `listo_para_enviar` (14/14 revisados, excepciones reconocidas) | Abrir la confirmación |
| E6 | `bloqueado_por_excepcion` | Solo si se decide que ciertas excepciones impiden enviar desde aquí **[POR CONFIRMAR]**. El botón Enviar queda oculto y se explica por qué. |
| E7 | `enviando` | Nada; un segundo envío se bloquea |
| E8 | `enviado` (con justificante) | Solo lectura |
| E9 | `error_envio` (no ha salido) | Reintentar o dejar pendiente |
| E10 | `envio_incierto` (no se sabe si ha llegado) | Nada hasta que se resuelva; no se puede reintentar |

Estados de cada campo: `sin_revisar`, `confirmado`, `corregido` (guardando el valor original de la IA), `vacio_aceptado`. Atributos que necesito por campo: valor, frase de origen (o nula), posición de la frase en el correo para resaltarla y el resultado de la comparación literal.

Lo que pido a Backend:
- **Envío idempotente** (por ejemplo, con una clave por parte) para que un doble clic o un reintento nunca generen dos envíos.
- **Comprobar en servidor** que el parte está en E5 antes de enviar. Que el botón esté inactivo en pantalla no basta.
- **Traza** de quién confirmó, corrigió y envió cada cosa, y cuándo.
- El cliente (tenant) sale de la identidad autenticada, no de un dato de la pantalla (regla de CLAUDE.md).

Estados vacíos y de error de la pantalla:
- Cola vacía: «No tienes partes por revisar.»
- El correo no carga: «No se puede mostrar el correo original. Sin él no puedes comprobar el origen, así que no se puede enviar.» Enviar queda bloqueado.
- Error al guardar una corrección: el valor se queda en el campo con el mensaje «No se ha guardado. Reintenta.»; nunca se pierde lo escrito.

---

## 8. Preguntas que cambian el diseño

1. **¿Cuáles son los 14 campos y cuáles son obligatorios?** Cambia qué se puede dejar vacío y el resumen de confirmación. → `seg` / `proj`.
2. **¿Se puede enviar un parte con daños personales (u otras excepciones) desde esta pantalla?** Cambia si existe E6. Es alcance; no lo decido yo. → `proj` / `seg`.
3. **¿La IA da algún grado de confianza además de la frase?** Si lo da, lo añado; si no, el diseño de §5.2 se queda como está.
4. **¿Hay varias aseguradoras de destino?** Si las hay, el destino se elige o se comprueba antes de confirmar.
5. **Propuesta fuera de mi alcance:** un margen de unos segundos con «Cancelar envío» antes de que el parte salga de verdad bajaría el riesgo de lo irreversible. Cambia el proceso y Backend, así que lo dejo como propuesta para `proj` y `back`, no como diseño.

---

## 9. Revisión de accesibilidad WCAG 2.2 AA (sobre el diseño; **falta verificarla en la implementación**)

| Criterio | Cómo lo cubre el diseño |
|---|---|
| 1.3.1 Información y relaciones | Columnas con encabezados; cada campo es un grupo con etiqueta, valor, origen y estado asociados en el código. |
| 1.4.1 Uso del color | Estados con icono y texto («Revisado por ti», «Sin origen»). El resaltado del correo lleva subrayado, marco y etiqueta. |
| 1.4.3 / 1.4.11 Contraste | Texto ≥ 4,5:1; bordes, foco e iconos ≥ 3:1. Comprobar con la paleta de Varios. |
| 1.4.10 Reajuste | A 320 px de ancho, las dos columnas se apilan: primero el campo y debajo su frase de origen. |
| 2.1.1 Teclado | Todo el flujo se hace con teclado (§5.6). |
| 2.1.4 Atajos de un carácter | No hay ninguno. |
| 2.4.3 Orden del foco | Excepciones → campos → acciones. En los diálogos, el foco queda atrapado y vuelve al punto de origen al cerrar. |
| 2.4.7 / 2.4.11 Foco visible y no tapado | Foco grueso; la barra fija de acciones no tapa el campo con foco. |
| 2.5.8 Tamaño del objetivo | Botones de al menos 24×24 px. |
| 3.2.6 Ayuda coherente | La ayuda de atajos está siempre en el mismo sitio. |
| 3.3.1 / 3.3.3 Errores | Los errores dicen qué ha pasado y qué hacer, junto al campo. |
| 3.3.4 Prevención de errores | Confirmación con resumen antes del envío irreversible. |
| 3.3.7 Entrada redundante | Al reabrir un parte, lo revisado se conserva. |
| 4.1.3 Mensajes de estado | «Revisados 9 de 14», «Enviando…», «Enviado» y los errores se anuncian con `aria-live` sin mover el foco. |

Errores de accesibilidad abiertos: **[POR CONFIRMAR]** hasta revisar el prototipo con lector de pantalla (NVDA) y solo con teclado. Ninguna interfaz sale sin esa revisión. La parte de accesibilidad legal la revisa `cump`.

---

## 10. Textos de la interfaz (resumen)

- Conclusión primero y frases cortas. No usamos «la IA está segura» ni nada parecido.
- La IA «ha sacado» o «ha detectado»; el tramitador «revisa», «confirma» y «corrige».
- Las acciones irreversibles lo dicen en el botón: «Enviar definitivamente».
- La marca «Datos inventados» aparece en todas las pantallas de la demo.

---

## 11. Siguientes pasos

1. Juan o `seg` responden las preguntas 1 a 4 de §8.
2. Prototipo clicable con los 4 partes inventados.
3. Prueba con 5 personas (§6) e iteración.
4. Revisión de accesibilidad sobre el prototipo y cierre de errores.
5. Entrega de la especificación final de estados a `back`.

Este documento es un borrador. No decide alcance funcional y no se ha enviado ni publicado nada.
