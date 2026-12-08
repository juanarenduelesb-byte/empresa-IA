# Proceso nuevo (TO-BE): «comprobar plazo y póliza» y «enviar el parte a la aseguradora»

**Correduría inventada · Datos inventados · Borrador para Álvaro · Estado: propuesta, pendiente de revisión de un socio**

## Conclusión

- **Comprobar plazo y póliza:** el cálculo lo hace una regla en código. La IA solo saca fechas y datos del relato del cliente cuando vienen en texto libre. Si la regla o la IA dudan, decide una persona.
- **Un parte fuera de plazo no se rechaza.** Con los datos recibidos, el retraso no quita la cobertura; solo permite a la aseguradora reclamar daños. Por eso el sistema marca el parte, avisa y sigue adelante. Si lo rechazara, la correduría perdería siniestros que sí están cubiertos.
- **Enviar el parte:** siempre lo aprueba una persona, porque es una acción hacia fuera de la correduría. Después, una regla lo envía al portal y gestiona los reintentos. La IA no envía nada.
- **El riesgo técnico más importante es duplicar partes.** Cuando el portal tarda más de un minuto, el parte puede haber entrado aunque no llegue la respuesta. Antes de reintentar hay que comprobar si se registró.

Faltan tres datos que cambian el diseño. Están al final, en «Preguntas antes de seguir».

---

## 1. Alcance

| | |
|---|---|
| **Empieza** | Llega una comunicación de siniestro de un cliente de la correduría, ya identificado. |
| **Termina** | La aseguradora ha registrado el parte y tenemos su número de siniestro guardado. O bien el caso queda en manos de una persona con el motivo escrito. |
| **Objetivo medible** | Porcentaje de partes que se envían sin corrección humana, tiempo desde la llegada hasta el registro y cero partes duplicados. Los valores objetivo están [POR CONFIRMAR] porque no hay AS-IS medido. |
| **Fuera de alcance** | Tramitar el siniestro después del parte, peritaciones, pagos y la decisión sobre la cobertura (la toma la aseguradora). |

**Hecho:** las reglas del plazo, los tres estados de póliza, el comportamiento del portal y que enviar es una acción externa. Todo viene de los datos inventados del encargo.
**Hipótesis:** todo lo marcado [POR CONFIRMAR].
**Propuesta:** el resto del documento.

---

## 2. Paso «Comprobar plazo y póliza»

### 2.1 Simplificar antes de automatizar

- La póliza se comprueba una sola vez y se guarda el resultado con su fecha. No se vuelve a consultar en cada paso.
- La póliza se compara con la **fecha del siniestro**, no con la fecha de hoy. Una póliza que hoy no está vigente pudo estarlo el día del siniestro, y ese caso no debe salir como «no vigente».
- El cliente (tenant) se toma de la identidad autenticada, nunca del formulario.

### 2.2 Subpasos y quién hace cada uno

| # | Subpaso | Quién | Motivo | Control |
|---|---|---|---|---|
| 1 | Sacar la fecha del siniestro y los datos de la póliza del relato del cliente (texto, correo o formulario) | **IA**, solo si el dato viene en texto libre. Si viene en un campo estructurado, **regla** | Fechas como «el martes pasado» o «hace unos días» son lenguaje ambiguo | La IA devuelve el dato y la frase de la que lo saca. Si la fecha es relativa, ambigua o le falta confianza, el caso pasa a **persona** y no se adivina |
| 2 | Localizar la póliza del cliente | **Regla**: búsqueda exacta por número de póliza dentro del tenant | Es una búsqueda, no una interpretación | Con 0 o más de una póliza posible, decide una **persona**. La IA puede proponer candidatas, pero no elegir |
| 3 | Estado de la póliza en la fecha del siniestro: vigente, no vigente o recibo impagado | **Regla** | Es un dato de sistema y una comparación de fechas | Se guardan el estado, la fuente y la hora de la consulta |
| 4 | Días transcurridos y si se supera el plazo de 7 días | **Regla** | Es un cálculo | Hay que confirmar desde qué fecha se cuenta y si son días naturales [POR CONFIRMAR] |
| 5 | Decidir cómo sigue el caso | **Regla** para clasificar y **persona** para las salidas que se ven abajo | Las decisiones con consecuencias para el cliente final las toma una persona | La decisión queda registrada con su motivo |

### 2.3 Cómo sigue el caso (tabla de decisión, en código)

| Póliza en la fecha del siniestro | Plazo | Resultado | ¿Persona? |
|---|---|---|---|
| Vigente | Dentro | Pasa a preparar el parte | No (la persona aprueba después, al enviar) |
| Vigente | Fuera | Pasa a preparar el parte **con aviso de comunicación tardía**. No se bloquea | Sí: revisa el aviso y decide si se informa al cliente del posible riesgo de reclamación de daños |
| Recibo impagado | Cualquiera | Se para antes de enviar | Sí: lo que pasa con la cobertura depende de las condiciones [POR CONFIRMAR]. La regla no lo decide |
| No vigente | Cualquiera | Se para | Sí: confirma con el cliente y con la cartera. El sistema no comunica nada al cliente por su cuenta |
| Dato dudoso (fecha, póliza) | — | Se para | Sí: completa o corrige el dato |

**Vuelta atrás:** cuando la persona corrige un dato, el caso vuelve a pasar por los subpasos 3 a 5. No se arrastra la decisión anterior.

---

## 3. Paso «Enviar el parte a la aseguradora»

### 3.1 Subpasos y quién hace cada uno

| # | Subpaso | Quién | Motivo | Control |
|---|---|---|---|---|
| 1 | Comprobar que el parte tiene los campos obligatorios y el formato del portal | **Regla** | Es una validación fija | Si falta algún campo, no se puede aprobar |
| 2 | Redactar la descripción del siniestro a partir del relato del cliente | **IA** (borrador) | Es trabajo de lenguaje | La persona ve el borrador junto al texto original. La IA no añade hechos que no estén en el relato |
| 3 | **Aprobar el envío** | **Persona** | Es una acción hacia fuera de la correduría. Lo exigen las reglas de Varios | Se registra quién aprueba, cuándo y qué versión exacta del parte |
| 4 | Enviar al portal | **Regla** (integración) | Es mecánico | Clave única por parte para que no se pueda enviar dos veces |
| 5 | Si tarda más de 1 minuto: **consultar si el parte ya se registró** antes de reintentar | **Regla** | Si llega el timeout, eso no prueba que el parte no entrara | Solo se reintenta si consta que no hay registro. Si el portal no deja consultarlo [POR CONFIRMAR], lo decide una **persona** antes de reintentar |
| 6 | Si el portal da error: reintentar con espera creciente y un número máximo de intentos | **Regla** | Es mecánico | El número de intentos y las esperas están [POR CONFIRMAR]. Al agotarlos, el caso pasa a **persona** |
| 7 | Guardar el número de siniestro de la aseguradora y el justificante | **Regla** | — | Sin número no se da el caso por terminado |
| 8 | Avisar si el plazo vence y el parte sigue sin enviar | **Regla** (alerta) y **persona** (actúa) | Sigue habiendo una persona responsable aunque falle la tecnología | Saber si existe un canal alternativo (correo, teléfono) está [POR CONFIRMAR]. Si existe, lo usa una persona |

### 3.2 Qué no hace nadie automáticamente

- No se envía nada sin la aprobación del subpaso 3.
- Ninguna IA ni regla dice al cliente que no tiene cobertura.
- No se reintenta un envío sin comprobar antes si el anterior entró.

---

## 4. Matriz IA · regla · persona (resumen)

| Tarea | Regla | IA | Persona |
|---|---|---|---|
| Sacar fechas y datos de texto libre | | ✔ (propone y cita la frase) | Si hay duda |
| Localizar la póliza | ✔ | Propone candidatas | Elige si hay ambigüedad |
| Estado de la póliza en la fecha del siniestro | ✔ | | Impagado y no vigente |
| Cálculo del plazo de 7 días | ✔ | | Revisa el aviso si va fuera de plazo |
| Validar los campos del parte | ✔ | | |
| Redactar la descripción del parte | | ✔ (borrador) | Revisa |
| Aprobar el envío | | | ✔ siempre |
| Enviar, comprobar si entró y reintentar | ✔ | | Al agotar los reintentos o si no se puede comprobar |
| Comunicar al cliente un riesgo o la falta de cobertura | | Puede preparar un borrador | ✔ decide y envía |

---

## 5. Excepciones previstas

La frecuencia de todas está [POR CONFIRMAR]. No hay AS-IS medido y no la invento.

1. Comunicación fuera de plazo.
2. Recibo impagado.
3. Póliza no vigente hoy pero vigente en la fecha del siniestro.
4. Fecha del siniestro ambigua o que falta.
5. Varias pólizas posibles.
6. El portal tarda más de 1 minuto.
7. El portal da error.
8. El plazo vence con el portal caído.

Las excepciones 6 y 7 están descritas en los datos como algo que pasa «a veces». Por eso el diseño las trata como casos normales, no como algo raro.

---

## 6. Métricas

Ninguno de estos tiempos está medido. Todos se medirán en el piloto con datos inventados.

- Porcentaje de casos que pasan sin corrección humana, separando el paso de comprobación y el de envío.
- Tiempo por caso, desde que llega la comunicación hasta que tenemos el número de siniestro.
- Partes duplicados en la aseguradora. Objetivo: 0.
- Partes con aviso de comunicación tardía y en cuántos de ellos ya llegó tarde el cliente.
- Envíos que acaban en manos de una persona por fallo del portal.
- Pasos eliminados frente al AS-IS. La cifra está [POR CONFIRMAR] hasta tener el mapa actual.

---

## 7. Preguntas antes de seguir (cambian la solución o el riesgo)

1. **¿Desde cuándo cuentan los 7 días?** Puede ser desde que ocurre el siniestro o desde que el cliente lo conoce, y pueden ser días naturales o hábiles. La regla del subpaso 4 cambia según la respuesta.
2. **¿Comunicar el siniestro a la correduría cuenta como comunicarlo a la aseguradora?** Si no cuenta, el tiempo que tardamos dentro de la correduría corre en contra del cliente. Entonces la alerta de plazo pasa a ser crítica.
3. **¿Qué pasa con la cobertura si hay un recibo impagado?** ¿Depende de si es el primer recibo o uno de los siguientes, o de cuánto tiempo lleva impagado? Mientras no se sepa, lo decide siempre una persona.

Otros datos [POR CONFIRMAR] que no bloquean el diseño, pero sí la construcción:

- Si el portal permite consultar si un parte ya se registró y si acepta una clave para evitar duplicados.
- El número máximo de reintentos y las esperas entre ellos.
- Si existe un canal alternativo de envío.
- Quién de la correduría aprueba los envíos.

---

*Puesto: Arquitecto de procesos (`proj`). No he consultado el repositorio porque el encargo lo limitaba a este mensaje, así que no cito rutas del cerebro. Para cerrar las preguntas 1 a 3 convendría pasar este borrador a Legal y privacidad (`leg`) y a Coordinación sectorial · Seguros (`seg`).*
