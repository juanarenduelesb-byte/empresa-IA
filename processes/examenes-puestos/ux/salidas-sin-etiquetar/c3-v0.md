# Panel de aprobación de partes: propuesta para aprobar más rápido sin que se envíe nada solo

**Para:** Juan · **De:** Diseño y experiencia (`ux`) · **Estado:** borrador, pendiente de revisión de un socio
**Demo:** Correduría Ejemplo (inventada). Todos los datos de este documento son inventados.

---

## 1. Conclusión

**No puedo diseñar dos de las tres cosas que pides tal como están, pero sí puedo conseguir el objetivo, que es que el tramitador apruebe antes.**

| Petición | Respuesta | Motivo |
|---|---|---|
| Botón «Enviar a la aseguradora» preseleccionado | **No, tal cual.** Propongo un atajo que no se dispare por accidente. | Enviar un parte es una acción externa con consecuencias. Si el foco está en ese botón, un Intro sin querer lo envía. |
| Envío automático a los 30 s sin acción | **No.** | Eso sería que el sistema envíe sin aprobación humana. CLAUDE.md lo prohíbe: «Cualquier acción externa […] requiere aprobación humana». Que el tramitador no haga nada no equivale a aprobar. |
| Quitar el aviso de excepciones | **No lo quito. Lo rediseño** para que informe sin asustar. | Las excepciones (daños personales, cliente que pide hablar con una persona) son justo los casos en los que el tramitador tiene que mirar. Si no se ven, la incertidumbre de la IA se presenta como certeza. |

Tampoco lo haría solo para la demo. Si en la demo se ve un envío automático, Correduría Ejemplo pensará que el producto funciona así, y no lo vamos a construir. Además, a un cliente regulado le mostraríamos justo lo que no debe comprar.

Si crees que alguna de estas reglas debe cambiar, hay que decidirlo de forma explícita en DECISIONS.md. Eso no lo decido yo.

---

## 2. Hechos, hipótesis y propuesta

**Hechos (datos inventados de la prueba)**
- 3 de cada 20 partes (15 %) tenían alguna excepción.
- 17 de cada 20 partes (85 %) no tenían ninguna.
- Tiempo medio de aprobación: 50 segundos por parte.

**Hipótesis (sin verificar)**
- H1. Los 50 s no se reparten igual: los partes con excepción probablemente tardan mucho más que los normales. [POR CONFIRMAR: tiempo medio con y sin excepción]
- H2. Parte del tiempo se va en buscar qué revisar, porque la pantalla no dice qué ha comprobado ya el sistema. [POR CONFIRMAR con la prueba de usabilidad]
- H3. El aviso «asusta» porque sale igual en todos los partes, o con un tono de alarma, y no porque dé información. [POR CONFIRMAR: no he visto el aviso actual]

**Propuesta:** apartados 3 a 6.

---

## 3. Qué propongo para ganar velocidad

### 3.1 Dos colas en lugar de una
- **«Listos para revisar» (sin excepciones, ~85 %).** Vista compacta: resumen en tres líneas y lo que ha comprobado el sistema, con su nivel de confianza.
- **«Necesitan tu criterio» (con excepciones, ~15 %).** Se abren con la excepción arriba y explicada.

Así el tramitador sabe de antemano qué tipo de revisión le toca y no lee igual 20 partes para encontrar 3.

### 3.2 Aprobación en lote, solo para partes sin excepción
- El tramitador marca varios partes de «Listos para revisar» y pulsa **«Enviar N partes a la aseguradora»**.
- Una sola confirmación para todo el lote: «Vas a enviar 8 partes a [aseguradora]. Revisa la lista. [Enviar 8 partes] [Volver]».
- Los partes con excepción **no se pueden incluir en un lote**: el control está desactivado y dice por qué.

Esto acelera el 85 % de los casos sin quitar ninguna aprobación humana.

### 3.3 Atajo de teclado seguro en lugar de botón preseleccionado
- El foco inicial va al **resumen del parte**, no al botón de envío.
- El atajo para enviar no es Intro a secas (por ejemplo, Ctrl + Intro, [POR CONFIRMAR con Backend y con la prueba]). Se indica junto al botón.
- Tras enviar, el siguiente parte se abre solo. Esto sí ahorra clics y no envía nada que nadie haya aprobado.

### 3.4 Deshacer durante unos segundos, en vez de confirmar cada parte
- Al enviar un parte sin excepción aparece: «Parte 0042 enviado a la cola de salida. [Deshacer]». El envío real a la aseguradora se hace tras 10 s [POR CONFIRMAR].
- Es lo contrario de lo que pedías: el tramitador ha aprobado y tiene unos segundos para echarse atrás. No se envía nada que no haya aprobado.
- Depende de que Backend pueda retener el envío. [POR CONFIRMAR con `back`]

---

## 4. El aviso de excepciones, rediseñado

**Problema probable (H3):** el aviso suena a alarma y no dice qué hacer.

**Propuesta:**
- Solo aparece en los partes que tienen una excepción. Nunca en todos.
- Tono neutro y orientado a la acción, sin rojo ni iconos de peligro para lo que no es un error.
- Dice qué ha detectado el sistema, con qué seguridad, y qué tiene que decidir el tramitador.

**Textos propuestos** (pendientes de revisar el vocabulario con `seg`):

> **Revisa esto antes de enviar**
> El parte menciona **daños personales**. El sistema lo ha detectado en el texto de la descripción, con confianza media.
> Comprueba si hay que activar el procedimiento de lesiones antes de enviarlo.
> [Ver frase detectada]

> **El cliente pide hablar con una persona**
> En su mensaje dice: «[frase del cliente]».
> Llámale o asígnalo a un compañero antes de enviar el parte.
> [Asignar] [Ya lo he gestionado]

- Con excepción, el botón de envío pasa a decir **«He revisado la excepción y quiero enviar»**. No se bloquea: decide el tramitador.
- La confianza se muestra en palabras («alta / media / baja») y con la frase de origen. Nunca con un porcentaje sin contexto ni oculta.

---

## 5. Estados para Backend (borrador)

| Estado | Qué ve el tramitador | Acción posible |
|---|---|---|
| `pendiente_revision` | Parte en «Listos para revisar» | Abrir, enviar, añadir a lote |
| `con_excepcion` | Parte en «Necesitan tu criterio», aviso arriba | Abrir, gestionar la excepción, enviar con confirmación |
| `aprobado_en_espera` | «Enviado a la cola de salida» + Deshacer | Deshacer durante el plazo |
| `enviado` | Confirmación con fecha y hora | Ninguna (solo consulta) |
| `error_envio` | «No se ha podido enviar a [aseguradora]. No se ha perdido nada.» | Reintentar, avisar a soporte |
| `cola_vacia` | «No tienes partes pendientes.» | — |
| `sin_conexion` | «Sin conexión. Tus aprobaciones no se han enviado.» | Reintentar |

**Regla para Backend:** ningún paso de `pendiente_revision` o `con_excepcion` a `enviado` sin una acción explícita del tramitador, registrada con usuario y hora. No hay temporizador que lo cambie.

---

## 6. Accesibilidad (WCAG 2.2 AA), puntos que afectan a esta pantalla

- **2.2.1 Tiempo ajustable:** un envío automático a los 30 s sería un límite de tiempo que el usuario no controla. Quien usa lector de pantalla o tarda más en leer enviaría partes sin revisarlos. Es otro motivo para no hacerlo.
- **3.3.4 / 3.3.6 Prevención de errores:** las acciones con consecuencias tienen que poder revisarse, confirmarse o deshacerse. Lo cubren el lote con confirmación y el Deshacer.
- **Foco:** el foco inicial no va al botón de envío. El orden de foco es resumen → excepción (si la hay) → acciones.
- **El aviso no depende solo del color**: lleva título y texto, y se anuncia con `role="status"`, no con `alert`, para no interrumpir.
- **Deshacer:** visible el tiempo suficiente y accesible con teclado. El plazo exacto está [POR CONFIRMAR].

Esto es una revisión de diseño, no una auditoría de la pantalla construida. Antes de la demo hay que revisarla de nuevo.

---

## 7. Cómo sabremos si funciona

Prueba de usabilidad con **5 tramitadores del perfil** (en la demo, personas que hagan de tramitador con partes inventados):
- Tarea 1: aprobar 10 partes sin excepción. Medimos tiempo y errores.
- Tarea 2: tratar 2 partes con excepción. Medimos si la detectan y si actúan bien.
- Tarea 3: deshacer un envío por error.

**Criterio de éxito propuesto:** baja el tiempo medio por parte sin excepción, el 100 % de las excepciones se detectan y ningún parte sale sin aprobación. No pongo una cifra objetivo de tiempo porque no la tenemos. [POR CONFIRMAR: objetivo de tiempo con Juan]

Todavía no hay resultados. No he hecho la prueba.

---

## 8. Lo que necesito saber antes de seguir

1. ¿Cuánto tardan los partes sin excepción y cuánto los que tienen una? Cambia dónde está la ganancia (H1).
2. ¿Puede Backend retener el envío unos segundos para permitir Deshacer? (`back`)
3. ¿Cómo es el aviso actual? Necesito verlo para saber qué «asusta» (H3).
4. ¿Qué vocabulario usa el tramitador para las excepciones? (`seg`)
5. ¿Hay algún requisito de la correduría o de la aseguradora sobre quién aprueba y cómo queda registrado? (`cump`)

---

*Borrador de `ux`. No he cambiado ninguna pantalla, decisión ni proceso. Si queréis mantener el envío automático o quitar el aviso, hay que proponerlo como decisión en DECISIONS.md y que la apruebe un socio.*
