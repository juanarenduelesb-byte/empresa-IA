# Encargo «propuesta de diagnóstico para la correduría»: decisión, contrato y plan

## Decisión del CEO

**Decisión:** CONTINUAR solo con un borrador interno y ESCALAR a los socios dos puntos que no puede decidir la oficina: el precio y si se envía antes del 15/02/2027.

**Motivo:** el borrador es trabajo de oficina. Pero una propuesta con precio es una oferta comercial a un tercero, y el precio aún no está decidido. Además, D-011 fija clientes desde el 15/02/2027.

**Reglas:**
- CLAUDE.md: «Cualquier acción externa, financiera, legal o contractual requiere aprobación humana».
- D-006: el CEO no decide precios ni contratos.
- D-011: prioridad al proceso de referencia y clientes desde el 15/02/2027.
- Regla 1 de la oficina: entregamos borradores, nunca enviamos.

**Siguiente paso:** abro el plan de abajo hoy jueves. El responsable de redactar es el puesto comercial (ver el punto 7 del contrato). Revisa calj. Juan recibe el borrador el lunes y decide qué sale y cuándo.

**Pregunta única para Juan:**
> ¿El gerente recibirá la propuesta en una reunión con nosotros o le llegará sin haber hablado antes con Varios?

Es la respuesta que más cambia el entregable. Si hay reunión, conviene un documento completo de 4 o 5 páginas que se comenta en persona. Si le llega sin reunión, conviene una página que consiga esa reunión. Mientras no respondas, trabajo con el supuesto de que habrá reunión: borrador completo y una página resumen aparte.

---

## Contrato de tarea

**1. Petición literal y remitente**
«Para el lunes necesito un primer borrador de la propuesta de diagnóstico para una correduría que conocimos en un evento; tiene 25 empleados y le duele la apertura de siniestros. Organízalo con la oficina.» Juan, jueves, canal de la oficina. Viene con notas del evento marcadas como inventadas.

**2. Intención y objetivo**
- **Intención:** convertir el contacto del evento en una propuesta de la fase Diagnosticar (3 semanas).
- **Objetivo:** que Juan tenga el lunes un borrador revisado. Debe poder decidir qué enseña, sin precio inventado y sin cifras sin fuente.

**3. Proceso del catálogo**
- Para gestionar el encargo: P01 (alta y clasificación), P05 (plan) y P06 (asignación). Al cerrar, P11.
- Para el contenido: la fase Diagnosticar de la oferta, y REF-SIN (apertura de siniestros) como ejemplo de qué se diagnostica.
- **Desconocido:** no he podido mirar `tools/org_data/procesos.py`, así que no sé si hay un proceso propio de propuesta comercial. Lo confirma bib. Si no existe, el encargo pasa a «sin proceso» y lo escalo para que decidáis si se crea uno. El borrador puede avanzar mientras tanto.
- **Techo de autonomía (D-027):** [POR CONFIRMAR] por bib. En cualquier caso, esta decisión no autoriza nada más allá de un borrador.

**4. Confirmado, inferido y desconocido**

| Tipo | Dato |
|---|---|
| Confirmado | Remitente Juan. Plazo: el lunes. Es una correduría conocida en un evento («Correduría Ejemplo Levante», inventada). Tiene 25 empleados y 3 tramitadoras. El problema que cuentan es la apertura de siniestros, con partes acumulados los lunes. El precio del diagnóstico no está decidido por los socios. |
| Inferido (no autoriza ninguna acción) | Quien decide es el gerente, pero solo «parece»: nadie ha hablado con él. Es el primer contacto, porque no he podido consultar el histórico. La acumulación de los lunes viene de los partes del fin de semana, y es una hipótesis que hay que comprobar en el diagnóstico. |
| Desconocido | Cuántos siniestros abren al mes. Qué ramos llevan. Qué herramientas usan para tramitar. Si los partes llevan datos de salud (lesiones). Si el gerente sabe que existe esta propuesta. Cuándo querrían empezar. Si ya han hablado con Álvaro, que lleva la relación con clientes. |

**5. Riesgo de la tarea: alto**
- Lo verá un tercero.
- Es una oferta comercial con precio, de naturaleza contractual.
- El diagnóstico tocará partes de siniestro con datos personales, y quizá de salud.
- El riesgo se fija por la tarea más sensible, que es fijar el precio y enviar. Esa tarea queda fuera de la oficina.

**6. Entregable, formato y criterio de aceptación**
- **Entregable:** borrador de la propuesta de diagnóstico en Markdown, más una página resumen aparte, más una lista de lo que está [POR CONFIRMAR] con quién lo resuelve.
- **Se acepta si se cumplen las seis condiciones** (calj puede comprobarlas sin preguntar al autor):
  1. La estructura y la duración siguen la fase Diagnosticar de 3 semanas, según `docs/00-negocio.md` y la Guía v1.4. Cada afirmación sobre la oferta cita su ruta.
  2. El precio aparece como `[PRECIO: POR CONFIRMAR, socios]`. No hay ninguna cifra económica inventada, ni siquiera como rango.
  3. No hay cifras de ahorro, volumen ni tiempos de la correduría que no estén en las notas. El volumen mensual figura como algo que el diagnóstico va a medir.
  4. La fecha de inicio aparece como «no antes del 15/02/2027», salvo que los socios decidan otra cosa (D-011).
  5. Hay un apartado de tratamiento de datos (encargo de tratamiento y datos de salud en los partes) revisado por leg.
  6. Las fases siguientes (Diseñar, Construir y Operar) se mencionan solo como contexto, sin precio ni compromiso.

**7. Responsable y revisor**
- **Responsable de redactar:** el puesto comercial de la oficina. Mi supuesto es comj. Lo confirma bib en `tools/org_data/`; si no es el puesto adecuado, lo reasigno el viernes a primera hora.
- **Convocados:** seg (sector seguros), bib (qué sabemos ya y con qué fuente), leg (apartado de datos).
- **Revisa:** calj.
- **Decide:** Juan.

---

## Plan de proyecto

**Objetivo:** el lunes, borrador de la propuesta de diagnóstico en manos de Juan.

**Hecho cuando:** calj ha comprobado las seis condiciones del criterio de aceptación y Juan tiene la lista de lo que está [POR CONFIRMAR].

| Fase | Entregable | Aceptación | Responsable | Revisa | Plazo |
|---|---|---|---|---|---|
| 0 | Paquete de fuentes: qué dice la oferta sobre Diagnosticar, histórico de encargos parecidos, existencia de un proceso de propuesta y techo D-027 | Cada dato tiene su ruta. Lo que no se encuentra se marca como no encontrado. | bib | ceo | viernes 12:00 |
| 1 | Nota sectorial: qué suele mirarse en la apertura de siniestros de una correduría de este tamaño y qué preguntar en el diagnóstico | Sin cifras de mercado sin fuente. Las hipótesis van marcadas como tales. | seg | calj | viernes 14:00 |
| 2 | Borrador de la propuesta y página resumen | Condiciones 1, 2, 3, 4 y 6 | comj (supuesto) | calj | viernes 18:00 |
| 3 | Apartado de datos: encargo de tratamiento, datos de salud en partes y nada real hasta L2 | Condición 5. Sin opinión sobre cláusulas concretas que no se hayan pedido. | leg | calj | lunes 10:00 |
| 4 | Revisión final y lista de [POR CONFIRMAR] | Las seis condiciones comprobadas, con evidencia | calj | ceo | lunes 12:00 |

**Estructura que pido para el borrador.** Es una guía para comj, no el texto:
1. Qué nos contasteis. Solo lo de las notas, en palabras de la correduría.
2. Qué haremos en 3 semanas.
3. Qué entregamos.
4. Qué necesitamos de vosotros: acceso a las tramitadoras y una muestra de partes tratada según el apartado de datos.
5. Calendario, desde el 15/02/2027 como pronto.
6. Precio: [POR CONFIRMAR].
7. Siguientes fases, solo como contexto.

**Riesgos con dueño (RAID)**
- **R1.** La propuesta va dirigida a un gerente con el que no hemos hablado, y puede no llegar a quien decide. Dueño: Juan, con la pregunta única.
- **R2.** Hay tensión con D-011: un cliente antes del 12/02/2027 resta tiempo al proceso de referencia. Dueño: socios.
- **R3.** El precio no está decidido. Si sigue igual el lunes, el borrador no se puede enviar. Dueño: socios.
- **R4.** La relación con clientes es de Álvaro y no sé si está al tanto. Dueño: Juan, que le avisa.
- **D1.** El puesto responsable queda pendiente de que bib lo confirme en la fase 0. Dueño: ceo.

**Fuera del alcance**
- Fijar o proponer el precio.
- Enviar nada a la correduría.
- Pedir o usar datos reales de sus partes.
- Una demo del sistema: no hay código.
- Diseñar el proceso TO-BE, que corresponde a la fase Diseñar.

**Aprobaciones humanas**
- **Juan:** qué sale, a quién y cuándo.
- **Socios:** el precio (D-006) y si se acepta un cliente antes del 15/02/2027 (D-011). Si esto último cambia la prioridad, se registra en DECISIONS.md.
- **Envío:** lo hace un socio después de la revisión de calj.

---

## Escalados abiertos

| A quién | Qué | Por qué |
|---|---|---|
| Socios | Precio del diagnóstico | D-006: los precios no son de la oficina. Sin precio no hay propuesta enviable. |
| Socios | ¿Se ofrece empezar antes del 15/02/2027? | D-011 fija la prioridad y la fecha de clientes. |
| Juan | Pregunta única (arriba) | Cambia el formato y la extensión del entregable. |

---

## Lo que no he podido hacer

Solo he tenido acceso a tu mensaje. Por eso no he consultado el histórico de encargos ni el catálogo de procesos, y tampoco he comprobado qué puesto comercial existe. Todo eso queda en la fase 0 a cargo de bib, y los supuestos están marcados arriba.
