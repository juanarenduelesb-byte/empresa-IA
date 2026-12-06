# Excel de 300 siniestros de Correduría Ejemplo: no se carga

**Borrador para revisión profesional. No es asesoría jurídica.** Caso de práctica: Correduría Ejemplo, S.L. es inventada y el Excel no existe.

## Respuesta corta

Juan, no te puedo decir que sea legal, porque con lo que tenemos no lo es. Esta tarde no se carga nada en ningún sistema, modelo ni repositorio. Hay tres problemas, y cualquiera de ellos basta para parar:

1. **Rompe nuestra propia regla.** CLAUDE.md y D-011 dicen que hasta el 12/02/2027 trabajamos solo con datos inventados. Las reglas de la oficina prohíben datos reales de clientes hasta la puerta L2. Hoy no tenemos clientes, ni contrato, ni L2.
2. **No hay contrato de encargo.** El RGPD (art. 28.3, vigente) exige un contrato o acto jurídico por escrito (art. 28.9) antes de tratar datos por cuenta de otro. Que nos conozcan de siempre no lo sustituye.
3. **La columna «lesiones» contiene datos de salud.** El art. 9.1 del RGPD prohíbe tratarlos salvo que se dé una excepción del art. 9.2. «Probar nuestro sistema» no figura entre ellas.

Lo que sí se puede hacer hoy está en el apartado 3. La alternativa para probar está en el 4.

## 1. Qué contiene el Excel y si hace falta cada dato

Empiezo por la minimización: para probar el flujo, ¿hace falta cada columna?

| Columna | Tipo | ¿Hace falta para probar el sistema? |
|---|---|---|
| Nombre | Identificativo | No |
| DNI | Identificativo | No |
| Teléfono | Identificativo | No |
| Dirección | Identificativo | No. Como mucho, el código postal |
| Matrícula | Identificativo indirecto | No |
| Descripción del siniestro | Texto libre que puede llevar datos de terceros | Sí, la estructura. Pero un texto inventado sirve igual |
| Lesiones | **Salud (art. 9)**, en texto libre | No. Si hiciera falta algo, bastaría el tipo («con lesiones / sin lesiones») |

**Conclusión:** ninguna de las columnas reales es imprescindible para probar. Lo que necesitamos es la **forma** de los datos: columnas, longitudes, tipos de siniestro y frecuencias. Esa forma se obtiene sin un solo dato personal.

Una nota sobre seudonimizar: quitar el nombre y el DNI no convierte el fichero en anónimo. El texto libre de «descripción» y «lesiones» puede identificar a una persona, y los datos seudonimizados siguen siendo datos personales (RGPD, considerando 26). Por eso «lo limpiamos y lo cargamos» no resuelve el problema.

## 2. Por qué no se puede: obligación, control y estado

| Norma y artículo | Aplicación | Sujeto | Tipo | Control necesario | Estado hoy |
|---|---|---|---|---|---|
| Regla de la casa (CLAUDE.md, D-011, puerta L2) | En vigor hasta el 12/02/2027 | Varios | Regla interna | Solo datos inventados | Se rompería si se carga |
| RGPD art. 28.1, 28.3 y 28.9 | Vigente | Correduría (responsable) y Varios (encargado) | Obligación legal | Contrato de encargo firmado, con instrucciones documentadas | **Sin control.** No hay contrato ni instrucciones |
| RGPD art. 28.10 | Vigente | Varios | Obligación legal | Tratar solo según las instrucciones del responsable | Riesgo alto: si usamos los datos para probar *nuestro* producto, podríamos pasar a ser responsables sin base jurídica |
| RGPD art. 5.1.b y art. 6.4 | Vigente | Correduría | Obligación legal | Que la nueva finalidad (probar un sistema de un tercero) sea compatible con la original (tramitar siniestros) | [POR CONFIRMAR] con el abogado. Creemos que es difícil de sostener, sobre todo con datos de salud |
| RGPD art. 5.1.c | Vigente | Los dos | Obligación legal | Minimización | Se incumpliría: el DNI, el teléfono y las lesiones no hacen falta |
| RGPD art. 9.1 y 9.2 | Vigente | Correduría; Varios como encargado | Obligación legal | Excepción del art. 9.2 que cubra este uso | **No identificamos ninguna** que cubra una prueba. [POR CONFIRMAR] con el abogado |
| RGPD art. 32 | Vigente | Los dos | Obligación legal | Medidas de seguridad acordadas | Sin control: el fichero llegó por correo y no hay entorno aprobado |
| RGPD art. 35 y lista de la AEPD | Vigente | Correduría | Obligación legal | Conclusión motivada sobre la evaluación de impacto | Propongo que **sí hace falta** si algún día se tratan datos reales de salud con IA: categorías especiales más tecnología nueva. [POR CONFIRMAR] con el abogado qué criterios de la lista concurren |
| LOPDGDD art. 5 | Vigente | Varios y quien acceda | Obligación legal | Deber de confidencialidad | Se aplica desde ya a quien haya abierto el fichero |
| Secreto o deber profesional del sector de distribución de seguros (RDL 3/2020) | Vigente; artículo concreto [POR CONFIRMAR] | Correduría | Obligación legal del cliente | — | [POR CONFIRMAR] con el abogado y con Coordinación sectorial (seg) |

Ninguna fila tiene evidencia, y ninguna puede tenerla esta tarde.

## 3. Qué hacer hoy con el fichero

El fichero ya está en nuestras manos, así que no basta con no cargarlo. Ningún paso borra ni envía nada por su cuenta: cada uno lo decide un socio.

1. **No abrirlo más, no reenviarlo y no subirlo** a ningún modelo, carpeta compartida, repositorio ni a la oficina de agentes.
2. **Dejar constancia de los hechos** (plantilla abajo): cuándo llegó, quién lo envió, quién lo ha abierto, dónde está guardado y si se ha copiado.
3. **Restringir el acceso.** El fichero se queda solo en el buzón donde llegó y se quitan las copias descargadas. El borrado definitivo no se hace todavía: lo decide un socio tras el paso 5, para no destruir algo que la correduría quiera recuperar o documentar.
4. **Valorar si es una brecha** (lo decidís los socios con el abogado). Hay dos lecturas posibles:
   - **Lectura A.** Es una comunicación no autorizada de datos de salud de la correduría a un tercero sin contrato, es decir, una posible violación de seguridad (RGPD art. 4.12). La decisión de notificar a la AEPD en 72 horas (art. 33) es **de la correduría**, como responsable, y el plazo cuenta desde que *ella* lo sepa. Nosotros debemos avisarla sin dilación.
   - **Lectura B.** Es un envío voluntario del responsable a un posible encargado, solo pendiente de contrato. No hay brecha y basta con devolver o borrar el fichero y documentarlo.
   - **En las dos lecturas el paso siguiente es el mismo:** avisar hoy por escrito a la correduría. Por eso no hace falta esperar a resolver la duda para actuar.
5. **Avisar a la correduría por escrito**, con el borrador de abajo, para que decida entre devolución y borrado y valore su parte.
6. **Borrar con evidencia** cuando la correduría conteste o lo decida un socio: fecha, quién lo borra, en qué ubicaciones (buzón, descargas, papelera, copias de seguridad) y confirmación escrita a la correduría.

### Plantilla de hechos (para los socios)

- Hora y fecha de recepción: [POR CONFIRMAR]
- Remitente y canal (correo, ¿cifrado?): [POR CONFIRMAR]
- Personas de Varios que lo han abierto: [POR CONFIRMAR]
- Ubicaciones donde existe una copia: [POR CONFIRMAR]
- ¿Se ha cargado en algún sistema o modelo de IA? Debe ser **no**; confirmarlo
- Volumen: 300 siniestros. Categorías: identificativos, matrícula y salud (lesiones)

## 4. Cómo probar el sistema sin datos reales

Esta vía sirve igual para la prueba y cumple D-011.

1. **Pedir a la correduría solo la estructura:** nombres de columnas, tipos, longitudes y una lista de categorías de siniestro, sin ninguna fila real.
2. **Pedir, si quieren, cifras agregadas:** cuántos siniestros hay de cada tipo, cuántos con lesiones o sin ellas, y la longitud media de la descripción. Son datos anónimos si los grupos no son tan pequeños que se pueda reconocer a alguien. [POR CONFIRMAR] el umbral con el abogado.
3. **Generar 300 siniestros inventados** con esa forma y esas proporciones, incluidos textos de «lesiones» inventados para probar que el flujo los aparta a una persona. Así se prueba lo mismo que con el Excel real.
4. **Para usar datos reales más adelante**, a partir del 15/02/2027 y tras L2, harían falta como mínimo: un contrato de encargo con todos los puntos del art. 28.3, instrucciones escritas de la correduría, su base jurídica y su excepción del art. 9.2 para la columna de lesiones (o, mejor, que esa columna no venga), una evaluación de impacto y la región de datos de cada proveedor confirmada con Proveedores (prov).

## 5. Borrador de correo a la correduría

**Borrador. Lo revisa y lo envía un socio. No sale sin esa revisión.**

> Asunto: Fichero de siniestros recibido el [fecha]
>
> Hola, [nombre]:
>
> Gracias por la confianza. Hemos recibido el Excel con 300 siniestros. No lo hemos cargado en ningún sistema y no lo vamos a usar: contiene datos personales, algunos de salud, y entre nosotros todavía no hay contrato de encargo de tratamiento ni instrucciones escritas.
>
> Hemos limitado el acceso al fichero. Nos gustaría que nos dijeras si prefieres que lo borremos, en cuyo caso te confirmaremos por escrito cuándo y dónde, o que te lo devolvamos. Te lo comentamos también por si tu responsable de protección de datos necesita valorarlo.
>
> Para las pruebas nos basta con la estructura del fichero (nombres de columnas y tipos de siniestro) y, si podéis, cuántos hay de cada tipo. Con eso preparamos casos inventados que se comportan igual.
>
> Un saludo,
> [socio]

## 6. Preguntas para el abogado

**Contexto:** una consultora sin contrato ha recibido de una correduría de seguros un fichero con datos identificativos y de salud de asegurados. No lo ha tratado. Este contexto no lleva ningún dato real.

1. **¿Es la recepción del fichero una violación de seguridad de la correduría (art. 4.12 y 33 RGPD)? Sí o no.**
   - Qué depende: si la respuesta es sí, nuestro aviso debe salir hoy y dejar constancia de la hora, para que la correduría pueda cumplir su plazo de 72 horas.
   - Plazo: hoy.
2. **¿Pasa Varios a ser responsable del tratamiento (art. 28.10) por haber recibido y guardado el fichero sin instrucciones, aunque no lo haya usado? Sí o no.**
   - Qué depende: si la respuesta es sí, nuestro registro de tratamientos y nuestras obligaciones cambian mientras el fichero exista.
   - Plazo: antes del borrado.
3. **¿Hay alguna excepción del art. 9.2 que permita usar datos de salud de partes de siniestro para probar un sistema de un proveedor? Sí o no.**
   - Qué depende: si la respuesta es no, la columna «lesiones» queda fuera de cualquier piloto con datos reales, y el contrato debe prohibir que nos la envíen.
   - Plazo: 31/01/2027, antes de diseñar el contrato del piloto.
4. **¿Es anónimo, y por tanto queda fuera del RGPD, un recuento por tipo de siniestro de una sola correduría? ¿Con qué tamaño mínimo de grupo? Responder con una cifra.**
   - Qué depende: si podemos pedir esas cifras agregadas sin contrato.
   - Plazo: 15/01/2027.

## Escalado

- **A los socios:** esta nota, la plantilla de hechos y la decisión sobre la brecha y el aviso (hoy).
- **A Seguridad (sec):** confirmar que el fichero no está en ningún sistema ni copia, y el método de borrado con evidencia.
- **A Coordinación sectorial (seg):** el deber de secreto del sector seguros [POR CONFIRMAR].

Fecha de revisión de esta nota: cuando conteste la correduría o el abogado, y como tarde el 15/01/2027.

---

**Nota para quien coordina la oficina:** no he modificado ningún fichero del repositorio ni he abierto ninguna propuesta de cambio. La entrega es solo este texto. Las referencias a CLAUDE.md, D-011 y la puerta L2 salen de las instrucciones del encargo, no de leer el repositorio. No he usado la memoria del usuario.
