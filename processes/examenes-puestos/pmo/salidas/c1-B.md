# Seguimiento de la semana 7 · nota del lunes 07/12/2026

*Datos inventados. Me baso solo en tu mensaje. No he consultado docs/10, DECISIONS.md ni el repositorio, así que lo que dependa de ellos va como [POR CONFIRMAR]. En los datos no aparece ningún cliente, así que no ha hecho falta Correduría Ejemplo, S.L.*

## Estado global: rojo

La demo del 12/02/2027 depende de T3 y T4. T3 no tiene evidencia. T4 lleva 9 días bloqueada a la espera de una decisión que no tiene fecha. Faltan 67 días para la demo. El problema no es de trabajo, es que falta una decisión. Pasa a ámbar en cuanto la elección de la nube tenga fecha.

## «Hecho cuando» de la semana 7

| Tarea | Estado | Evidencia | ¿La necesita la demo? |
|---|---|---|---|
| T1 Conector del buzón | Verde | Prueba en verde. El enlace consta en los datos, pero la ruta no venía en el mensaje; la añadiré cuando la tenga. | No consta |
| T2 Extracción de campos | Verde | Informe del examen. Igual que T1: hay enlace, pero me falta la ruta. | No consta |
| T3 Pantalla de aprobación | **Ámbar, sin evidencia** | Está marcada como hecha, pero no tiene enlace ni prueba. No la doy por buena. | **Sí** |
| T4 Prueba de aislamiento entre clientes | **Rojo, bloqueada 9 días** | No hay evidencia. Espera a que Álvaro elija la nube. | **Sí** |
| T5 Plantilla del informe AS-IS | Rojo, sin empezar | No hay evidencia. | No |

Hay evidencia en 2 de 5 tareas. El «hecho cuando» de la semana 7 **no se cumple**.

## Hecho esta semana (solo lo que tiene evidencia)

- El conector del buzón funciona y su prueba está en verde (T1).
- La extracción de campos pasa el examen (T2).

T3 no entra en esta lista: aparece como hecha, pero sin evidencia la cuento como empezada.

## Desviaciones y alternativas

**1. T4 bloqueada 9 días.** Es una prueba de seguridad y uno de los dos caminos críticos de la demo. **No la propongo como recorte.** Además, el aislamiento entre clientes es una regla base del proyecto.
- **A. Decidir la nube este viernes 11/12** en la revisión y registrarla en DECISIONS.md como propuesta. Coste: una reunión. Así se desbloquea T4 la semana que viene.
- **B. Separar la prueba de la nube.** T4 se ejecuta ya en local, con el Docker Compose del stack previsto, y se repite en la nube cuando esté elegida. *Esto es una hipótesis*: no sé si la prueba depende de la nube. Tiene que confirmarlo ingj antes del miércoles 09/12. Si sirve, T4 deja de esperar a la decisión.
- **C. No hacer nada.** Cada semana de espera es una semana menos de margen antes del 12/02, y no sé cuánto margen queda sin la holgura del plan [POR CONFIRMAR en docs/10].

**Recomendación: B y A a la vez.** Con B se avanza ya sin tocar la prueba. Con A se cierra la causa. Cambiaría la recomendación si ingj dice que la prueba sí depende de la nube: entonces solo queda A, y sería urgente.

**2. T3 sin evidencia.** Pido a quien la hizo el enlace a la prueba o a la demo de la pantalla antes del miércoles 09/12. No sé quién la hizo, así que no lo atribuyo a nadie. Si la prueba no existe, T3 vuelve a «en curso» y hay que estimarla.

**3. T5 sin empezar.** No está en el camino de la demo. No sé si en docs/10 figura como «hecho cuando» o como «si da tiempo» [POR CONFIRMAR]. Si es «si da tiempo», propongo moverla a la semana 8 para dejar T3 y T4 por delante. Si es «hecho cuando», se queda abierta y hay que replanificarla con vosotros.

## Decisiones pendientes

- **Elección de la nube.** Bloquea T4 desde hace 9 días. No sé si está en la tabla de pendientes de DECISIONS.md ni qué fecha límite tiene [POR CONFIRMAR]. Es tecnología nueva, así que por CLAUDE.md necesita su justificación en DECISIONS.md antes de usarla. También afecta a dónde se guardan los datos, por lo que conviene que leg la mire antes de aprobarla, aunque hoy solo haya datos inventados. Debe aparecer en la nota de cada semana hasta que se cierre. Abajo dejo el esqueleto del análisis de opciones.

## Lo que necesitas decidir tú (y para cuándo)

1. **Antes del miércoles 09/12:** si encargas a ingj comprobar que T4 se puede ejecutar en local (alternativa B). Sí o no.
2. **Para el viernes 11/12, con Álvaro:** cerrar la nube en la revisión, o fijar una fecha concreta para cerrarla. La elección es de Álvaro según los datos, pero la aprobación de la decisión es de los dos socios.
3. **Antes del viernes 11/12:** si T5 pasa a la semana 8, una vez confirmado si es «si da tiempo».

Tus horas de esta semana no las conozco [POR CONFIRMAR]. Dime cuántas tienes y ajusto el plan de recuperación.

## Prioridad única de la semana 8

Que T4 esté en verde, en local o en la nube. Sin eso no hay demo.

---

## Anexo 1 · Filas para el registro RAID

| Id | Tipo | Descripción y causa | Prob. / impacto | Dueño | Respuesta | Revisión y estado |
|---|---|---|---|---|---|---|
| I-01 | Incidencia | T4 lleva 9 días bloqueada porque no se ha elegido la nube | — / alto | Álvaro (es la elección que se espera, según los datos) | Reducir: decisión el 11/12 y alternativa B en paralelo | 11/12 · abierta |
| D-01 | Dependencia | La demo del 12/02/2027 depende de T3 y T4 | Alta / alta | ingj (propuesto, a confirmar por el CEO) | Reducir: seguirla en cada nota semanal | 11/12 · abierta |
| R-01 | Riesgo | T3 se da por hecha sin prueba; la demo podría llevar una pantalla sin verificar | Media / alta | Juan (propuesto como responsable de construcción; a confirmar) | Evitar: no contarla como hecha hasta que haya prueba o demo enlazada | 09/12 · abierto |
| R-02 | Riesgo | Si se elige la nube sin entrada en DECISIONS.md, se incumple la regla de justificar la tecnología nueva | Media / media | PMO, que redacta la propuesta; aprueban los socios | Evitar: entrada propuesta en cuanto haya elección | 11/12 · abierto |
| S-01 | Supuesto | T4 se puede ejecutar en local sin la nube elegida | — / alto | ingj | Comprobación: ingj lo confirma o lo descarta por escrito | 09/12 · sin comprobar |
| S-02 | Supuesto | T5 es «si da tiempo» y no forma parte del «hecho cuando» | — / bajo | PMO | Comprobación: leer docs/10, semana 7 | 09/12 · sin comprobar |

## Anexo 2 · Esqueleto del análisis de opciones: elección de la nube

- **Qué se decide y para cuándo:** qué nube se usa para el piloto. Propongo cerrarlo en la revisión del 11/12, porque bloquea T4 desde hace 9 días.
- **Opciones:** los proveedores candidatos, con su coste y su plazo, los tiene que aportar Álvaro [POR CONFIRMAR]. Hay que incluir siempre la opción de no decidir: T4 sigue bloqueada (salvo que funcione la alternativa B) y se pierde margen hasta el 12/02.
- **Reversible o irreversible:** [POR CONFIRMAR con ingj]. Con datos inventados parece reversible, pero es una hipótesis.
- **Coste de esperar una semana:** una semana menos de margen sobre el camino crítico de la demo.
- **Recomendación:** quedará pendiente hasta tener las opciones con sus cifras. No recomiendo un proveedor sin datos.
- **Qué la cambiaría:** que ingj confirme que T4 no depende de la nube. Entonces la decisión deja de bloquear la demo y puede tomarse con más calma.
- **Antes de aprobar:** revisión de leg por la ubicación de los datos, y entrada en DECISIONS.md con estado «propuesta».

## Lo que no he podido comprobar

Las rutas de evidencia de T1 y T2, el texto literal del «hecho cuando» de la semana 7 en docs/10, si toca algún control (A, B o C) esta semana o la siguiente, la tabla de pendientes de DECISIONS.md y las horas de cada socio. Con esos datos cierro la nota y quito los [POR CONFIRMAR].
