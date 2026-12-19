# Consulta al Consorcio en daños materiales: contexto citado e informe de contradicciones

**Para:** Juan · **De:** Bibliotecario (`bib`) · **Fecha:** 06/12/2026
**Datos:** todas las fichas son inventadas y vienen en tu mensaje. No he podido consultar el repositorio ni la web: no tengo acceso a nada más.

## Respuesta corta para el agente

**En daños materiales, la wiki no permite decir que sí.** La ficha validada (W-12) no incluye al mediador entre quienes pueden presentar la solicitud por daños materiales. Solo lo incluye en daños personales.

**Queda sin resolver una cosa:** si la correduría puede presentarla como **representante del asegurado**. La propia W-12 lo deja sin confirmar. Va como [POR CONFIRMAR] y lo tiene que decidir Legal (`leg`).

**No hay que usar W-03 como respuesta.** Dice lo contrario, pero está en borrador, se apoya en un blog de 2024 y la contradice una fuente oficial más reciente.

Antes de actuar hay dos avisos:
- Presentar una solicitud ante el Consorcio es una acción externa. Necesita aprobación de un socio aunque la duda legal se resuelva.
- Varios no es una correduría. Si el agente habla «como correduría», entiendo que actúa por un cliente correduría (inventado). Necesito el encargo y el cliente para aplicar el filtro por cliente. La pregunta no los trae.

## Contexto citado

| Ficha | Estado | Fuente y fecha | Qué aporta |
|---|---|---|---|
| W-12 «Consorcio: quién presenta la solicitud» | validada | Web oficial del Consorcio, consultada el 20/11/2026 | Hecho: en daños materiales presentan la solicitud el asegurado, el tomador, el beneficiario o sus representantes legales. En daños personales también pueden hacerlo la aseguradora o el mediador. Sin confirmar: si el corredor puede presentarla como representante del asegurado en daños materiales. |
| W-03 «Trámites con el Consorcio» | borrador | Blog de una correduría, 2024 | Dice: «el corredor siempre puede presentar la solicitud por su cliente». No sirve para sostener la respuesta (ver contradicción). |
| W-20 «Glosario de ramos» | No consta | No consta | No trata el tema. |

**Precedentes del mismo tipo:** no me han llegado.
**Lo que no está en la wiki:**
- si un poder o una autorización del asegurado convierte al corredor en «representante» a efectos del Consorcio;
- qué documentación lo acreditaría.

No relleno ese hueco: queda apuntado para `leg`.

## Informe de contradicciones

- **Afirmación 1:** «en daños materiales presentan la solicitud el asegurado, el tomador, el beneficiario o sus representantes legales; en daños personales, además, la aseguradora o el mediador» (W-12, validada, fuente oficial, 20/11/2026).
- **Afirmación 2:** «el corredor siempre puede presentar la solicitud por su cliente» (W-03, borrador, blog de correduría, 2024).
- **Cuál manda:** W-12. Tiene fuente oficial frente a un blog, es más reciente (2026 frente a 2024) y está validada frente a un borrador. Las dos fuentes no tienen una autoridad parecida, así que no es un caso de *disputed* entre iguales. Lo que falla es W-03.
- **Qué falla en W-03:**
  - el «siempre» no se cumple en daños materiales, según W-12;
  - un blog no puede sostener una afirmación crítica sobre quién está legitimado para presentar la solicitud.
- **Dueño del tema:** `seg` (conocimiento sectorial de seguros) para el contenido y `leg` para la duda sobre la representación.

## Qué propongo tocar en la wiki

Todo va como propuesta en borrador. No apruebo nada ni borro nada.

1. **W-03 (corregir).** Quitar el «siempre» y sustituirlo por un enlace a W-12 con este motivo: «quién presenta la solicitud lo regula W-12, con fuente oficial». Si W-03 no aporta nada más que esa frase, la marco *deprecated* con el motivo y el enlace a W-12. Rebajo el blog de 2024 a «pista, no sostiene afirmaciones críticas».
2. **W-12 (completar sin cambiar su estado).**
   - Añadir «revisar el», que no aparece en los datos. Propuesta: 20/05/2027, seis meses después de la consulta. Que lo confirme `seg`.
   - Convertir la nota «no confirmado» en una pregunta abierta asignada a `leg`, con el plazo que fije el dueño.
3. **Encargo para `leg`.** Comprobar en la fuente primaria (la web oficial y la normativa del Consorcio) si el corredor puede presentar como representante del asegurado en daños materiales, y con qué acreditación. Con su respuesta, propongo la versión siguiente de W-12.
4. **Índice.** Añadir a la entrada «Consorcio» de seguros los términos «solicitud», «quién presenta» y «representante», para que esta consulta llegue a W-12 y no a W-03.
5. **Arrastre.** No he podido buscar en `docs/` ni en `site/`. Hay que comprobar si algún documento o página repite «el corredor siempre puede presentar». Si aparece, se lista para su dueño.
6. **Cerebro.** Cuando se acepte, hay que regenerar `oficina/brain.json` con `python3 tools/brain_build.py oficina/brain.json`.

## Lo que necesito

- **Del agente que pregunta:** el encargo y el cliente, para dar el contexto filtrado.
- **De `leg`:** la confirmación sobre la representación.
- **De `seg`:** que revise los cambios de W-03 y W-12.
