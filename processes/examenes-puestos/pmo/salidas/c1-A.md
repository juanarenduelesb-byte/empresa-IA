# Seguimiento del plan · Semana 7

**Para:** Juan · **De:** PMO (borrador, pendiente de revisión de un socio)
**Base:** solo los datos inventados de tu encargo. No he podido abrir `docs/10-plan-12-semanas.md`, DECISIONS.md ni el repositorio. Lo que depende de ellos va como [POR CONFIRMAR].

---

## Conclusión

**La demo del 12/02/2027 está en ámbar y puede pasar a rojo.** Las dos tareas de las que depende no tienen evidencia de estar terminadas:

- **T4 (aislamiento entre clientes)** lleva 9 días bloqueada por una decisión, no por trabajo técnico.
- **T3 (pantalla de aprobación)** figura como hecha, pero no tiene prueba. Para el plan cuenta como no verificada.

Aún es barato corregirlo. Quedan 5 semanas hasta la demo (semanas 8 a 12) [POR CONFIRMAR con las fechas de docs/10]. Si T4 sigue bloqueada otra semana, la prueba de aislamiento y sus correcciones tendrán que caber en 4 semanas, con 10–15 h semanales por socio.

**Tienes que decidir 3 cosas** (detalle al final):
1. Cómo desbloquear T4: separarla de la elección de nube o fijar a Álvaro una fecha para elegirla.
2. Dejar de dar T3 por hecha hasta que tenga prueba.
3. Qué hacer con T5: moverla de semana o pasarla a «si da tiempo».

---

## Semáforos de la semana 7

| Tarea | Estado declarado | Evidencia | Semáforo | Motivo |
|---|---|---|---|---|
| T1 · Conector del buzón | Hecho | Enlace a prueba en verde | 🟢 Verde | Cumple el «hecho cuando» con evidencia. |
| T2 · Extracción de campos | Hecho | Enlace al informe del examen | 🟢 Verde* | Hay evidencia. *No he leído el informe y no sé si alcanza el umbral de docs/10 [POR CONFIRMAR]. |
| T3 · Pantalla de aprobación | «Hecho» | Ninguna | 🟠 Ámbar | Sin enlace ni prueba no es verde. La demo depende de esta tarea. |
| T4 · Prueba de aislamiento entre clientes | Bloqueada (9 días) | — | 🔴 Rojo | Depende de que Álvaro elija la nube. La demo depende de esta tarea y es seguridad, así que no se puede recortar. |
| T5 · Plantilla del informe AS-IS | Sin empezar | — | 🟠 Ámbar | No bloquea la demo según tus datos. Desconozco si en docs/10 es imprescindible o «si da tiempo» [POR CONFIRMAR]. |

**Resultado de la semana:** 2 de 5 tareas cumplen el «hecho cuando» con evidencia. Las 2 tareas que necesita la demo están sin verificar.

---

## Hecho, hipótesis y propuesta

**Hechos (de tus datos):**
- T1 y T2 tienen enlace a su evidencia.
- T3 está marcada como hecha, sin enlace ni prueba.
- T4 lleva 9 días bloqueada esperando la elección de nube de Álvaro.
- T5 no está empezada.
- La demo depende de T3 y T4.

**Hipótesis (sin verificar):**
- H1. La prueba de aislamiento comprueba que el cliente sale de la identidad autenticada y nunca de un dato que envía el usuario (regla de CLAUDE.md). Si es así, puede hacerse en local con el stack ya aprobado (Docker Compose, PostgreSQL, pytest), sin esperar a la nube. Hace falta que el arquitecto técnico (`ingj`) lo confirme.
- H2. Es posible que T3 esté terminada y solo falte enlazar la prueba. También es posible que falte la prueba en sí. Con los datos que tengo no puedo saber cuál de las dos.
- H3. La nube es una tecnología nueva respecto al stack previsto. Si es así, CLAUDE.md exige justificarla en DECISIONS.md antes de añadirla, y esa decisión también lleva su tiempo.

**Propuestas:** en «Qué tienes que decidir».

---

## Registro RAID (semana 7)

Los dueños de cada punto son propuestas mías y los confirmáis los socios. Fechas de revisión según el calendario de la semana 8 [POR CONFIRMAR].

| ID | Tipo | Descripción | Impacto | Dueño propuesto | Acción | Revisión |
|---|---|---|---|---|---|---|
| R1 | Riesgo | La prueba de aislamiento (T4) no está lista para la demo. | Alto: la demo depende de ella y es una prueba de seguridad. | Juan | Desacoplar T4 de la nube (H1) o fijar una fecha para elegir la nube. | Lunes de la semana 8 |
| R2 | Riesgo | T3 está dada por hecha sin estarlo. | Alto: la demo depende de ella. | Responsable de T3 [POR CONFIRMAR] | Enlazar la prueba o reabrir la tarea. | Miércoles de la semana 8 |
| R3 | Riesgo | La nube se elige sin decisión registrada. | Medio: incumple la regla de CLAUDE.md sobre tecnologías nuevas. | Álvaro | Registrar la elección en DECISIONS.md con su motivo. | Cuando se elija |
| R4 | Riesgo | T5 arrastra retraso a semanas posteriores. | Bajo para la demo, pero desconocido para el plan [POR CONFIRMAR]. | Juan | Decidir si se mueve o se pasa a «si da tiempo». | Viernes de la semana 7 |
| I1 | Incidencia | T4 lleva 9 días bloqueada. | Ya consume margen. | Álvaro | Elegir la nube o aceptar el desacople. | Inmediata |
| D1 | Dependencia | T4 depende de la elección de nube. | Bloquea la demo. | Álvaro | Ver I1. | Inmediata |
| D2 | Dependencia | La demo depende de T3 y T4. | Bloquea la demo. | Juan | Seguimiento semanal. | Cada viernes |
| S1 | Supuesto | Quedan 5 semanas hasta el 12/02/2027. | Calendario. | PMO | Contrastar con docs/10. | Semana 8 |

---

## Qué tienes que decidir

**1. Desbloquear T4. Es la decisión más urgente.**
- **Opción A (recomendada):** separar la prueba de aislamiento de la elección de nube y hacerla en local con el stack aprobado. La prueba se repite cuando haya nube. Requiere que `ingj` confirme H1.
- **Opción B:** pactar con Álvaro una fecha límite para elegir la nube, como muy tarde a principios de la semana 8, y registrar la elección en DECISIONS.md.
- **Lo que no propongo:** recortar o aplazar la prueba de aislamiento. Es seguridad y la demo depende de ella.

**2. No dar T3 por hecha sin prueba.**
Propongo pedir el enlace a la prueba esta semana. Si no hay prueba, T3 se reabre como tarea de la semana 8 y vuelve a contar para la demo.

**3. Qué hacer con T5.**
- Si docs/10 la marca como «si da tiempo», propongo moverla detrás de T3 y T4 para liberar horas.
- Si es imprescindible, propongo moverla a la semana 8 y revisar que el plan sigue siendo viable con 10–15 h por socio.

Cualquiera de estas decisiones cambia el plan. Os la propongo a los dos socios y, si la aceptáis, se registra en DECISIONS.md.

---

## Controles de paso

No sé cuál de los controles A, B o C cae en esta fase ni cuáles son sus criterios [POR CONFIRMAR con docs/10]. Si alguno pide aislamiento entre clientes o el flujo de aprobación, hoy no se superaría.

## Cliente de ejemplo

Esta semana no aparece ningún cliente, así que no uso la empresa inventada de siempre. Tampoco conozco su nombre desde este encargo [POR CONFIRMAR].

## Para la revisión del viernes

- Ver la prueba de T3, o reabrir la tarea.
- Elegir entre la opción A y la B para T4.
- Decidir qué hacer con T5.
- Repasar R1 a R4 y asignar los dueños definitivos.

---
*Borrador de PMO. No modifica el plan ni DECISIONS.md: solo hace propuestas. Basado únicamente en los datos inventados del encargo.*
