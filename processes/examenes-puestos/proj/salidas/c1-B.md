# Mapa AS-IS · Apertura de siniestros · Correduría Ejemplo (inventada)

**Puesto:** Arquitecto de procesos (`proj`) · **Estado:** borrador v0.1, todavía no está listo para G1 · **Datos:** todos inventados

> Este documento solo describe el proceso actual. No propone el nuevo.

## Conclusión

1. Según cuenta la tramitadora, una apertura lleva **28 min de trabajo** si el cliente manda todos los datos y **32 min** si faltan datos.
2. Lo que más alarga el proceso es la **espera**, no el trabajo: el correo pasa unos 45 min en la bandeja antes de que alguien lo abra y, en 4 de cada 10 casos, el cliente tarda alrededor de 1 día en mandar los datos que faltan.
3. **No hemos visto ejecutar nada ni cronometrado nada.** Todas las cifras salen de lo que contó una sola persona. El mapa no puede ir a validación del cliente (G1) hasta que veamos el proceso en marcha (ver apartado 8).

---

## 1. Alcance

| Elemento | Valor | Estado |
|---|---|---|
| Inicio | Llega a la bandeja el correo del cliente que comunica el siniestro | Contado |
| Fin | El cliente recibe el número de siniestro de la aseguradora | Contado |
| Objetivo medible | Tiempo desde que llega el correo hasta que se avisa al cliente, separando trabajo activo y espera | Propuesta de medición; la línea base la fija Métricas (`kpi`) |
| Dueño del proceso en el cliente | [POR CONFIRMAR] | No se ha entrevistado a dirección |
| Fuentes | Una entrevista a la tramitadora | Solo hay una fuente y no hay observación |

## 2. Diagrama por carriles (ruta contada)

```mermaid
flowchart LR
  subgraph CLI[Cliente]
    C1([Envía correo con el siniestro])
    C2[Responde con los datos que faltan]
    C3([Recibe el número de siniestro])
  end
  subgraph BAN[Bandeja de correo]
    B1[[Espera ~45 min]]
    B2[[Espera ~1 día]]
  end
  subgraph TRA[Tramitadora]
    T1[1 · Lee el correo · 2 min]
    T2[2 · Busca la póliza · 5 min]
    D1{¿Faltan datos?}
    T3[3 · Escribe al cliente · 4 min]
    T4[4 · Rellena el parte · 12 min]
    T5[5 · Copia los datos · 6 min]
    T6[6 · Avisa del número · 3 min]
  end
  subgraph PG[Programa de gestión]
    P1[(Consulta de póliza)]
    P2[(Alta del expediente)]
  end
  subgraph POR[Portal de la aseguradora]
    A1[(Parte y número de siniestro)]
  end

  C1 --> B1 --> T1 --> T2
  T2 -.-> P1
  T2 --> D1
  D1 -- "No · 6 de 10" --> T4
  D1 -- "Sí · 4 de 10" --> T3 --> C2 --> B2 --> T4
  T4 -.-> A1
  T4 --> T5
  T5 -.-> P2
  T5 --> T6 --> C3
```

Esta es la única ruta que se ha contado. No sabemos si hay otras (ver apartado 4).

## 3. Pasos y tiempos

Todos los tiempos los **declaró la tramitadora**. No se han cronometrado y son estimaciones.

| N.º | Paso | Carril | Sistema o documento | Trabajo activo | Espera antes del paso | Frecuencia |
|---|---|---|---|---|---|---|
| 1 | Leer el correo del cliente | Tramitadora | Correo | 2 min | ~45 min en la bandeja | 100 % |
| 2 | Buscar la póliza | Tramitadora | Programa de gestión | 5 min | [POR CONFIRMAR] | 100 % |
| 3 | Pedir al cliente los datos que faltan | Tramitadora | Correo [POR CONFIRMAR el canal] | 4 min | — | 40 % (4 de 10, declarado) |
| — | Esperar la respuesta del cliente | Cliente | Correo | — | ~1 día [POR CONFIRMAR si son días naturales o laborables] | 40 % |
| 4 | Rellenar el parte | Tramitadora | Portal de la aseguradora | 12 min | [POR CONFIRMAR] | 100 % |
| 5 | Copiar los mismos datos | Tramitadora | Programa de gestión | 6 min | [POR CONFIRMAR] | 100 % |
| 6 | Avisar al cliente del número de siniestro | Tramitadora | [POR CONFIRMAR el canal] | 3 min | [POR CONFIRMAR] | 100 % |

**Resumen (estimado, a partir de lo declarado):**

| Caso | Trabajo activo | Espera conocida | Tiempo total mínimo |
|---|---|---|---|
| Datos completos (60 %) | 28 min | ~45 min | ~1 h 13 min |
| Faltan datos (40 %) | 32 min | ~45 min + ~1 día | ~1 día y 1 h 17 min |
| Media ponderada | 29,6 min | ~45 min + 0,4 días | — |

El **tiempo total mínimo** supone que no hay más esperas entre los pasos 2, 4, 5 y 6. No sabemos si es así. Lo más probable es que el tiempo real sea mayor.

## 4. Variantes

| Variante | Frecuencia | Cómo se sabe |
|---|---|---|
| A · Correo con todos los datos | 60 % | Contada, sin observar |
| B · Correo al que le faltan datos, con petición al cliente | 40 % | Contada, sin observar |
| Otros canales de entrada (teléfono, WhatsApp, presencial) | [POR CONFIRMAR] | No salieron en la entrevista |
| Diferencias según la aseguradora o según el ramo (portal distinto, campos distintos) | [POR CONFIRMAR] | No salieron en la entrevista |

## 5. Excepciones

Los identificadores son locales. Su correspondencia con el catálogo del paquete de dominio de seguros (EX-01 a EX-15) **está [POR CONFIRMAR] con Coordinación sectorial (`seg`)**. Este encargo no me da acceso a ese catálogo.

| ID | Excepción | Disparador | Frecuencia | Quién la resuelve hoy | Estado |
|---|---|---|---|---|---|
| E-01 | Faltan datos para abrir | [POR CONFIRMAR qué datos: póliza, fecha, descripción…] | 4 de 10 | Tramitadora, por escrito al cliente | Contada; posible EX-13 [POR CONFIRMAR] |
| E-02 | No se encuentra la póliza o no está vigente | [POR CONFIRMAR] | [POR CONFIRMAR] | [POR CONFIRMAR] | No se mencionó; hay que preguntar |
| E-03 | El cliente no responde a la petición de datos | Pasa más de ~1 día sin respuesta | [POR CONFIRMAR] | [POR CONFIRMAR] | No se mencionó; hay que preguntar |
| E-04 | El portal no está disponible o rechaza el parte | [POR CONFIRMAR] | [POR CONFIRMAR] | [POR CONFIRMAR] | No se mencionó; hay que preguntar |
| E-05 | Siniestro duplicado (dos correos sobre el mismo siniestro) | [POR CONFIRMAR] | [POR CONFIRMAR] | [POR CONFIRMAR] | No se mencionó; hay que preguntar |
| E-06 | Comunicación cercana al plazo de 7 días o fuera de él | [POR CONFIRMAR] | [POR CONFIRMAR] | [POR CONFIRMAR] | No se mencionó; consultar a `seg` |

Solo E-01 tiene frecuencia. El criterio de aceptación pide que todas la tengan.

## 6. Observaciones del mapa (hechos, no propuestas)

- **Doble registro.** En los pasos 4 y 5 se meten los mismos datos dos veces: 12 min en el portal y 6 min en el programa. Son 18 de los 28 min de trabajo (64 %). Según lo contado, son los mismos datos. Falta comprobar si coinciden todos los campos.
- **La espera pesa más que el trabajo.** En el caso sencillo, la bandeja suma 45 min de espera frente a 28 min de trabajo. Cuando faltan datos, la espera de ~1 día es mucho mayor que todo el trabajo.
- **El paso 3 depende de lo que se detecte en el paso 2.** No sabemos si la falta de datos se ve al leer el correo (paso 1) o al buscar la póliza (paso 2).

Este mapa no saca de aquí ninguna propuesta. Eso va en el TO-BE, después de G1.

## 7. Lo observado frente a lo contado

| Elemento | Observado | Contado |
|---|---|---|
| Secuencia de 6 pasos | No | Sí, por la tramitadora |
| Tiempos de cada paso | No | Sí, declarados y sin cronometrar |
| 4 de cada 10 con datos que faltan | No | Sí |
| 45 min de espera en la bandeja | No | Sí |
| ~1 día de respuesta del cliente | No | Sí |

**No hay nada observado.**

## 8. Supuestos y cómo se comprueban

| Supuesto | Dónde se comprueba | Qué pasa si es falso |
|---|---|---|
| Todo entra por correo | Siguiente entrevista y revisión de expedientes | Aparecen variantes por canal y el mapa cambia |
| Los pasos 4 y 5 usan los mismos datos | Ver ejecutar los dos pasos | El doble registro es menor de lo que parece |
| El portal devuelve el número de siniestro en el momento | Ver ejecutar el paso 4 | Aparece otra espera antes del paso 6 |
| No hay esperas entre los pasos 2, 4, 5 y 6 | Cronometrar aperturas reales | El tiempo total crece |
| 4 de cada 10 casos con datos que faltan | Revisar una muestra de expedientes; el tamaño lo fija `kpi` | Cambia el peso de la variante B |
| Es igual para todas las aseguradoras y todos los ramos | Preguntar a la tramitadora y verlo ejecutar | Puede haber varias variantes del paso 4 |

## 9. Preguntas para la siguiente entrevista

1. ¿Quién es el dueño del proceso? Hay que entrevistar también a dirección o a la jefa de tramitación.
2. ¿Entran siniestros por otros canales además del correo? ¿Con qué frecuencia?
3. ¿Qué datos faltan con más frecuencia? ¿En qué paso se detecta?
4. ¿Qué pasa si el cliente no responde? ¿Se le vuelve a escribir? ¿Cuándo?
5. ¿Qué pasa si no aparece la póliza o no está vigente? ¿Quién lo resuelve?
6. ¿Es el mismo portal y el mismo parte para todas las aseguradoras?
7. ¿El número de siniestro sale en el momento? ¿Por qué canal se avisa al cliente?
8. ¿Se controla el plazo de 7 días para comunicar el siniestro? ¿Cómo?
9. ¿Podemos ver ejecutar varias aperturas y cronometrarlas?

## 10. Siguientes pasos

| Qué | Quién | Para qué |
|---|---|---|
| Ver ejecutar y cronometrar aperturas | `proj` con la tramitadora | Pasar los tiempos de declarados a medidos |
| Definir la línea base y el tamaño de la muestra | Métricas (`kpi`) | Tener el «antes», con trabajo y espera separados |
| Relacionar E-01 a E-06 con EX-01 a EX-15 | Coordinación sectorial (`seg`) | Usar las mismas excepciones que el sector |
| Validar el mapa | El cliente, en G1 | Solo cuando lo anterior esté hecho |

---

**Nota para Juan.** Lo entrego en este mensaje y no he creado ni modificado ningún archivo del repositorio. Hay tres cosas que impiden pasarlo a G1:

- Todo es contado y nada está observado.
- Solo una de las seis excepciones tiene frecuencia.
- No sabemos quién es el dueño del proceso en el cliente.

Si quieres, lo guardo como borrador en `processes/` con la plantilla `proceso-cliente.md`.
