# ¿Es de alto riesgo el sistema de apertura de siniestros? · Correduría Ejemplo, S.L.

**Borrador para revisión profesional. No es asesoría jurídica.**
Datos inventados: Correduría Ejemplo, S.L. es ficticia y la descripción del sistema es la que trae el encargo.
Preparado por: Legal y privacidad (`leg`) · Para: Álvaro · Fecha: 06/12/2026 · Próxima revisión: 15/01/2027

> **Sobre las fuentes.** En este encargo solo he tenido el mensaje de Álvaro. No he podido abrir el DOUE ni el marco legal de la casa. Los artículos que cito son del Reglamento (UE) 2024/1689 (Reglamento de IA, DOUE de 12/07/2024) tal como lo conozco. Hay que contrastar cada cita con el DOUE antes de que esto salga de la oficina. Lo que no puedo dar por vigente va marcado **[POR CONFIRMAR]**.

---

## 1. Conclusión

**Mi clasificación orientativa es que no es de alto riesgo**, si el sistema funciona tal como se describe. Tiene que confirmarla el abogado.

- **Hecho:** el sistema no hace ninguna de las tareas del Anexo III. El único punto que toca seguros es el 5.c, y habla de **evaluar riesgos y fijar precios de personas físicas en seguros de vida y de salud**. La correduría trabaja en automóvil y hogar, y el sistema no evalúa riesgos ni fija precios.
- **Hipótesis:** aunque el abogado viera encaje en algún punto del Anexo III, el art. 6.3 lo sacaría de alto riesgo. Es una tarea de procedimiento acotada y preparatoria, y una persona aprueba siempre. Esto deja de valer si el sistema hace **elaboración de perfiles** de personas.
- **Lo que sí aplica:** que no sea de alto riesgo no deja el sistema fuera del Reglamento. Quedan la alfabetización (art. 4), las prohibiciones (art. 5), que creemos que no se dan, y quizá la transparencia del art. 50, que depende de un dato que nos falta. Además están el RGPD y el encargo de tratamiento, que son otro asunto.
- **Lo que no se puede decir al cliente:** «cumplimos el Reglamento de IA» ni «está certificado como de riesgo mínimo». Proponemos la frase del apartado 10.

---

## 2. Qué hace el sistema (hechos del encargo)

| Paso | Quién lo hace | ¿IA? |
|---|---|---|
| Extrae datos de los mensajes del cliente | Sistema | Sí, previsiblemente con un modelo de lenguaje |
| Comprueba la póliza | Sistema, con reglas fijas | No, si las reglas las escribe una persona y no se aprenden (ver apartado 4) |
| Prellena el parte | Sistema | Sí, en lo que viene de la extracción |
| Avisa de excepciones | Sistema | Depende: con reglas fijas no; si lo decide el modelo, sí |
| Aprueba y envía a la aseguradora | Persona de la correduría, siempre | — |

**No hace:** decidir coberturas, decidir indemnizaciones ni puntuar clientes.

**No sabemos y cambia el análisis:**
1. Si el sistema **contesta al asegurado** o le escribe algo directamente (art. 50.1).
2. Si las excepciones las detectan reglas fijas o el modelo, y si alguna excepción es una **señal de fraude** o una valoración de la persona (perfiles, art. 6.3).
3. Con qué nombre se ofrece el sistema a la correduría: el de Varios o el de la correduría (papel de cada parte, apartado 5).
4. Si la correduría piensa usarlo en ramos de vida, salud o accidentes.

---

## 3. Cómo decide el Reglamento si un sistema es de alto riesgo

El art. 6 tiene dos vías y una excepción:

| Vía | Qué dice | ¿Aplica aquí? |
|---|---|---|
| Art. 6.1 + Anexo I | Componente de seguridad de un producto regulado (máquinas, productos sanitarios…) | **No.** No es un producto ni un componente de seguridad |
| Art. 6.2 + Anexo III | Usos de la lista del Anexo III | **No**, ver la tabla siguiente |
| Art. 6.3 | Un sistema del Anexo III no es de alto riesgo si no supone un riesgo significativo y cumple una de cuatro condiciones (a: tarea de procedimiento acotada; b: mejora el resultado de una actividad humana ya hecha; c: detecta patrones sin sustituir la valoración humana; d: tarea preparatoria). **Siempre es de alto riesgo si hace perfiles de personas físicas** | Solo hace falta si el abogado ve encaje en el Anexo III. En ese caso nos acogeríamos a las letras a y d |

**Puntos del Anexo III que podrían parecer cercanos:**

| Punto | Texto (resumen) | ¿Encaja? | Motivo |
|---|---|---|---|
| 5.c | Evaluación de riesgos y fijación de precios de personas físicas en seguros de **vida y salud** | No | El ramo es automóvil y hogar, y el sistema no evalúa riesgos ni pone precio. Abrir un siniestro no es suscribir |
| 5.b | Evaluar la solvencia o la calificación crediticia de personas físicas | No | No evalúa solvencia |
| 5.a | Prestaciones públicas evaluadas por autoridades | No | La correduría no es una autoridad pública |
| 1 | Biometría (identificación, categorización, emociones) | No, si no se procesan fotos de caras ni voz para identificar | [POR CONFIRMAR]: ¿los mensajes traen audios o fotos con personas? |
| 4 | Empleo | No | — |

**Si se aplicara el art. 6.3** (lectura subsidiaria): el art. 6.4 obliga al proveedor a **documentar la evaluación antes de comercializar** el sistema y a registrarlo (art. 49.2). Si el abogado elige esta lectura, Varios tendría que hacer ese documento y ese registro aunque el sistema no sea de alto riesgo.

**Directrices de la Comisión sobre el art. 6:** el art. 6.5 preveía que la Comisión publicara directrices con ejemplos de usos de alto riesgo y de usos que no lo son. Si se han publicado y qué dicen de seguros: **[POR CONFIRMAR]**.

---

## 4. ¿Qué parte es un «sistema de IA»?

- **Hecho:** el art. 3.1 define el sistema de IA por su capacidad de inferir resultados a partir de las entradas.
- **Hipótesis:** las reglas fijas que escribe una persona para comprobar la póliza probablemente **no son un sistema de IA**. La Comisión publicó en febrero de 2025 directrices sobre la definición de sistema de IA [referencia exacta POR CONFIRMAR]. Sí lo es la extracción con un modelo de lenguaje.
- **Consecuencia:** separar en el diseño lo que es código fijo de lo que es IA nos ayuda ante el cliente, porque se ve dónde está la IA y dónde no. Ya es la regla de la casa (CLAUDE.md: «Código fijo para reglas y cálculos; IA para lenguaje y ambigüedad»).

---

## 5. Papel de cada parte

| Lectura | Varios | Correduría | Consecuencia |
|---|---|---|---|
| A (la que proponemos) | **Proveedor** (art. 3.3): desarrolla el sistema y lo pone en servicio con su nombre | **Responsable del despliegue** (art. 3.4): lo usa bajo su autoridad | Las obligaciones de proveedor (art. 4, art. 50.1 y 50.2, art. 6.4 si hiciera falta) son de Varios |
| B | Desarrollador por encargo | Proveedor, si pone su nombre o su marca al sistema | La correduría asume las obligaciones de proveedor. Es poco probable con una pyme, pero lo debe decidir el abogado |

**El proveedor del modelo** (el que nos dé el modelo de lenguaje, todavía [POR CONFIRMAR]) tiene sus propias obligaciones como proveedor de un modelo de uso general (arts. 53 y siguientes, desde el 02/08/2025). No pasan a Varios mientras no modifiquemos el modelo de forma sustancial.

---

## 6. Obligaciones del Reglamento que aplican aunque no sea de alto riesgo

| Norma y artículo | Aplicación | Sujeto | Tipo | Control y responsable | Evidencia | Estado |
|---|---|---|---|---|---|---|
| Reglamento de IA art. 4 (alfabetización) | Desde el 02/02/2025 | Varios y la correduría | Obligación legal | Programa por papel: socios, tramitadores y dirección; Legal | Registro de quién lo ha hecho y cuándo | Sin control: el registro está vacío |
| Art. 5 (prácticas prohibidas) | Desde el 02/02/2025 | Los dos | Obligación legal | No hay manipulación, puntuación social ni reconocimiento de emociones; Legal | Nota con el motivo en el inventario | No aplica [POR CONFIRMAR] |
| Art. 50.1 (avisar de que se habla con una IA) | Desde el 02/08/2026 | Varios, como proveedor | Obligación legal | Solo si el sistema escribe al asegurado. Si lo hace, aviso visible; UX y Legal | — | [POR CONFIRMAR]: depende del dato 1 del apartado 2 |
| Art. 50.2 (marcar el contenido sintético) | Desde el 02/08/2026 | Varios, como proveedor | Obligación legal | El parte prellenado reorganiza lo que escribe el cliente y lo revisa una persona. Podría acogerse a la excepción de función de asistencia a la edición, sin alterar sustancialmente los datos de entrada | — | [POR CONFIRMAR] con el abogado |
| Art. 6.4 + 49.2 (documentar que no es de alto riesgo) | Calendario de alto riesgo | Varios | Obligación legal, solo con la lectura del art. 6.3 | Documento de clasificación firmado por un socio; Legal | — | Solo si el abogado elige la lectura subsidiaria |

**Fuera del Reglamento de IA, pero lo preguntará el cliente:**
- **RGPD art. 22:** no hay decisión basada únicamente en tratamiento automatizado, porque decide una persona. Para que la aprobación humana valga tiene que ser **real**, no un clic por costumbre. Se demuestra con registros de cuántas propuestas se corrigen, no con una política escrita.
- **RGPD art. 28 y art. 35:** Varios actúa como encargado. La conclusión sobre la evaluación de impacto va en su propia nota de riesgo. Ojo: en hogar y automóvil pueden aparecer datos de salud por lesiones (art. 9). Hasta L2 todo es inventado.

---

## 7. Calendario

| Hito | Fecha | Estado |
|---|---|---|
| Prohibiciones y alfabetización (arts. 4 y 5) | 02/02/2025 | Vigente |
| Modelos de uso general | 02/08/2025 | Vigente |
| Transparencia (art. 50) | 02/08/2026 | Vigente si el calendario no ha cambiado [POR CONFIRMAR] |
| Alto riesgo del Anexo III | Texto original: 02/08/2026 (art. 113). Calendario modificado por el ómnibus digital: 02/12/2027, según el marco legal de la casa | **[POR CONFIRMAR]:** no he comprobado si la modificación está publicada en el DOUE. Si no lo está, la fecha vigente sería la original. Se vuelve a mirar el 15/01/2027 |

Para este sistema la fecha de alto riesgo no cambia la conclusión, si se confirma que no lo es. Sí importa si el abogado elige la lectura subsidiaria del art. 6.3.

---

## 8. Qué haría que pasara a ser de alto riesgo (límites de diseño)

Estos límites deberían ir en el diseño y en el contrato como «fuera de alcance»:

1. **Puntuar o perfilar al asegurado**, por ejemplo un indicador de probabilidad de fraude por persona. Activa la cláusula de perfiles del art. 6.3 y obliga a revisar el Anexo III.
2. **Usarlo en vida o salud para evaluar riesgos o fijar precios** (Anexo III, 5.c).
3. **Que decida coberturas o indemnizaciones sin aprobación humana.** No es Anexo III por sí mismo en automóvil y hogar, pero cambia el RGPD art. 22 y el riesgo comercial.
4. **Identificar personas con biometría** en fotos o audios (Anexo III, 1).

Propuesta: una prueba automática que falle si el flujo envía algo a la aseguradora sin la aprobación registrada. Seguridad (`sec`) diseña el control y Legal comprueba la evidencia.

---

## 9. Fila del inventario de IA

| Uso | Proveedor y modelo | Finalidad y quién lo usa | Datos | Clasificación orientativa | Papel | Supervisión | Revisión |
|---|---|---|---|---|---|---|---|
| Apertura de siniestros: extracción y prellenado del parte | [POR CONFIRMAR] | Preparar el parte para que lo apruebe un tramitador de la correduría | Personales del asegurado y del siniestro; inventados hasta L2 | **No es de alto riesgo:** fuera del Anexo III (5.c solo cubre vida y salud). Art. 50 [POR CONFIRMAR]. Orientativa hasta que la revise el abogado | Varios, proveedor; correduría, responsable del despliegue (lectura A) | Una persona aprueba cada envío | 15/01/2027 |

---

## 10. Borrador de respuesta al cliente

*(No se envía sin revisión del abogado y aprobación de un socio.)*

> Según nuestra clasificación, que está pendiente de revisión profesional, el sistema de apertura de siniestros no entra en los usos de alto riesgo del Anexo III del Reglamento (UE) 2024/1689. El único supuesto de seguros de esa lista es la evaluación de riesgos y la fijación de precios en seguros de vida y de salud. El sistema no hace ninguna de las dos cosas: extrae datos de los mensajes, comprueba la póliza con reglas fijas y prepara el parte. Una persona de su equipo aprueba cada parte antes de enviarlo a la aseguradora. El sistema no decide coberturas ni indemnizaciones y no puntúa a sus clientes.
>
> Eso no lo deja fuera del Reglamento. Formamos a quien lo usa según su papel (art. 4). Si en algún momento el sistema escribiera directamente a sus clientes, avisaría de que es una IA (art. 50). Si el uso cambiara (puntuar clientes, ramos de vida o salud, decidir sin aprobación humana), volveríamos a hacer la clasificación antes de activarlo. Podemos enseñarle el documento de clasificación y el registro de aprobaciones.

**Por qué esta frase:** dice el motivo y los límites, y ofrece evidencia. No afirma que «cumple» ni promete certificaciones. Ojo: la última frase promete un documento y un registro que **todavía no existen**. Antes de enviar hay que tenerlos o quitar la frase.

---

## 11. Preguntas para el abogado

**Contexto:** Varios desarrolla para una correduría pequeña de automóvil y hogar un sistema que extrae datos de los mensajes de los asegurados, comprueba la póliza con reglas fijas y prellena el parte. Una persona de la correduría aprueba siempre antes de enviar. No decide coberturas ni indemnizaciones ni puntúa a nadie. Datos en la UE. No incluye datos personales reales.

1. **¿Está este uso fuera del Anexo III del Reglamento de IA, de modo que no hace falta acogerse al art. 6.3? Sí o no.**
   - Creemos aplicable: art. 6.2 y 6.3 y Anexo III, punto 5.c.
   - Sabemos: el 5.c se limita a evaluar riesgos y fijar precios en vida y salud.
   - Depende: si es que no, Varios tiene que documentar la evaluación y registrarse (arts. 6.4 y 49.2) antes de la puesta en servicio. Para el 15/01/2027.

2. **¿Es Varios el proveedor y la correduría el responsable del despliegue (lectura A del apartado 5)? Sí o no.**
   - Creemos aplicable: art. 3.3 y 3.4, y art. 25.
   - Depende: quién asume el art. 50 y el posible art. 6.4, y qué dice el contrato. Para el 15/01/2027.

3. **Si el parte prellenado no se enseña al asegurado y lo aprueba una persona, ¿se acoge a la excepción del art. 50.2 por ser una función de asistencia a la edición? Sí o no.**
   - Depende: si es que no, hay que marcar el contenido generado de forma legible por máquina. Para el 31/01/2027.

4. **¿Está publicada en el DOUE la modificación del calendario de alto riesgo del ómnibus digital y, si lo está, con qué fecha para el Anexo III? Fecha.**
   - Sabemos: el marco legal de la casa da el 02/12/2027.
   - Depende: la fecha de revisión del inventario y, con la lectura del art. 6.3, cuándo debe estar el documento de clasificación. Para el 15/01/2027.

---

## 12. Lo que queda abierto

| Qué | Quién | Para cuándo |
|---|---|---|
| Responder los 4 datos que faltan del apartado 2 (sobre todo si el sistema escribe al asegurado) | Álvaro, con la correduría (datos inventados en el piloto) | Antes de la reunión con el abogado |
| Contrastar todas las citas con el DOUE y con el marco legal de la casa | Legal | 15/01/2027 |
| Documento de clasificación firmado por un socio | Legal lo redacta y un socio lo aprueba | Antes de enviar la respuesta del apartado 10 |
| Control técnico «no se envía sin aprobación registrada» y su prueba | Seguridad (`sec`) | Al diseñar el flujo |
| Programa de alfabetización para los tramitadores de la correduría | Legal | Antes del piloto |

**Escalado:** esto va a los socios porque la respuesta va a salir a un cliente. La pregunta 1 puede cambiar el diseño y el plazo. Nada de este documento se envía sin el abogado y un socio.

---

### Para la sesión principal (no es parte del entregable)
- Solo he usado el mensaje del encargo. No he leído ni escrito archivos del repositorio.
- Lo que conviene comprobar: el estado del ómnibus digital en el DOUE, que en el mandato figura como «02/12/2027 según el marco legal de la casa», y si la Comisión ha publicado las directrices del art. 6.5.
- No hay nada nuevo que guardar en memoria.
