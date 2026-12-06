# Registro de actividades de tratamiento · Apertura de siniestros con Correduría Ejemplo, S.L. (inventada)

**Borrador para revisión profesional. No es asesoría jurídica.**
Preparado por: Legal y privacidad (`leg`) · Para: Juan · Fecha: 06/12/2026 · Estado: borrador, sin revisión del abogado
Datos: todos inventados (la correduría, el piloto y los datos del encargo). No se ha consultado ningún documento de la casa: este borrador sale solo del encargo. Las normas se citan de memoria y hay que contrastarlas con el BOE y el DOUE antes de usarlas.

---

## Conclusión primero

1. **Varios lleva esta entrada como encargado (RGPD art. 30.2), no como responsable.** La correduría es la responsable y lleva su propia entrada (art. 30.1). Se adjunta lo que su entrada necesita para que el abogado lo vea entero.
2. **La excepción para empresas de menos de 250 empleados (art. 30.5) no se aplica.** El tratamiento no es ocasional e incluye datos de salud (informes médicos). Por eso el registro es obligatorio.
3. **Hay tres bloqueos antes de tratar datos reales (puerta L2):**
   - No hay contrato de encargo firmado (art. 28.3). Sin él, Varios no puede tratar ningún dato real.
   - El proveedor de modelos tiene servidores en EE. UU. Falta la garantía de transferencia y la autorización de la correduría para el subencargado (art. 28.2).
   - Llegan informes médicos (art. 9). Propongo que **no lleguen al modelo**: se apartan a una persona (ver "Minimización").
4. **Propongo hacer una evaluación de impacto (art. 35).** La hace la correduría y Varios la ayuda (art. 28.3.f). Coinciden datos de salud y un uso nuevo de IA. Si es obligatoria o no: [POR CONFIRMAR] con el abogado.

---

## 1. Minimización: qué datos hacen falta

Esto va antes que las medidas de protección. Es una propuesta y la decide la correduría.

| Dato | ¿Hace falta para prellenar el parte? | Propuesta |
|---|---|---|
| Nombre | Sí, en el parte. No para que el modelo extraiga el resto | Se seudonimiza antes del modelo y se repone después |
| DNI | Para identificar al asegurado puede bastar con la póliza [POR CONFIRMAR con la correduría] | Fuera del modelo. Si el parte lo pide, se copia por código fijo |
| Teléfono y correo | Sí, para contactar. El modelo no los necesita | Se seudonimizan antes del modelo |
| Número de póliza | Sí, es la clave del parte | Se valida por código fijo, no con IA |
| Matrícula | Solo en siniestros de autos | Solo si el ramo es autos |
| Descripción del siniestro | Sí, es lo que el modelo lee | Entra al modelo, tratada como dato y nunca como instrucción |
| Informes médicos (art. 9) | **No para abrir el parte.** Basta con saber que hay daños personales y que existe un informe | **No entran al modelo.** El flujo detecta el adjunto o la mención y lo aparta a una persona de la correduría. El parte marca "hay informe médico" sin el contenido |
| Datos de terceros (otro conductor, lesionado, testigo) | Algunos sí: identificación del contrario en autos | Solo los campos del parte. El resto, seudonimizado |
| Correos del buzón que no son siniestros | No | Se filtran antes de procesarlos y no se guardan |

**Hecho:** el sistema "leerá los correos del buzón de siniestros". **Hipótesis:** ese buzón también recibe correos que no son siniestros. **Propuesta:** limitar el acceso a una carpeta o etiqueta y descartar lo que no sea un siniestro antes de cualquier tratamiento.

---

## 2. Entrada de Varios como encargado (RGPD art. 30.2)

| Apartado (art. 30.2) | Contenido propuesto |
|---|---|
| **a) Encargado** | Varios. Forma jurídica, domicilio y contacto: [POR CONFIRMAR], pendiente de los socios con el gestor |
| **a) Responsable por cuenta del que se trata** | Correduría Ejemplo, S.L. (inventada). Contacto: [POR CONFIRMAR] |
| **a) Delegado de protección de datos** | De la correduría: [POR CONFIRMAR] si lo tiene (LOPDGDD art. 34; ver pregunta 4). De Varios: [POR CONFIRMAR] si tiene que designarlo |
| **b) Categorías de tratamiento por cuenta del responsable** | 1. Lectura automática de los correos de la carpeta de siniestros. 2. Extracción de campos y prellenado del parte con un modelo de lenguaje sobre datos seudonimizados. 3. Detección de informes médicos y desvío a una persona sin pasarlos al modelo. 4. Alojamiento del borrador del parte hasta que la correduría lo valida. 5. Registro técnico de operaciones (auditoría) |
| **c) Transferencias internacionales** | Posible, por el proveedor de modelos con servidores en EE. UU. Garantía: [POR CONFIRMAR]. Opciones en el punto 4. **Propuesta:** contratar procesamiento solo en la UE y no transferir nada |
| **d) Medidas de seguridad (art. 32.1)** | Previstas y **sin evidencia todavía**. Ver punto 5 |

### Campos que el art. 30.2 no exige al encargado, añadidos para el piloto

Se añaden porque los pide la plantilla de la casa y porque el contrato de encargo los necesitará (art. 28.3).

| Campo | Contenido | Quién decide |
|---|---|---|
| Finalidad | Abrir y prellenar el parte de siniestro a partir del correo que lo comunica, para que lo revise y lo cree una persona de la correduría | La correduría |
| Interesados | Tomadores y asegurados. Terceros perjudicados y contrarios. Testigos. Remitentes del buzón (por ejemplo, talleres o peritos) [POR CONFIRMAR] | La correduría |
| Categorías de datos | Identificativos (nombre, DNI), de contacto, póliza, matrícula y descripción del siniestro. **Categoría especial:** salud, en informes médicos de daños personales | La correduría |
| Base jurídica | Propuestas en el punto 3, sin decidir por el responsable | La correduría, con su abogado |
| Conservación en Varios | **Propuesta para decidir:** el correo y el borrador se borran cuando la correduría valida o descarta el parte, con un plazo máximo de [A DECIDIR] días. Los registros técnicos sin contenido personal se guardan [A DECIDIR]. Al terminar el encargo se devuelven o suprimen todos los datos, también copias, índices y derivados (art. 28.3.g) | La correduría fija el plazo; Varios propone el técnico |
| Subencargados | Proveedor de modelos: [POR CONFIRMAR]. Nube europea de alojamiento: [POR CONFIRMAR]. Los dos necesitan autorización previa por escrito de la correduría (art. 28.2) y deben coincidir con el inventario de Proveedores (`prov`) | La correduría autoriza |
| Uso de IA | Clasificación orientativa: riesgo mínimo. Prellena y no decide la cobertura, el pago ni el precio. **Hipótesis:** no está en el Anexo III, punto 5.c, del Reglamento (UE) 2024/1689, que habla de evaluación de riesgos y fijación de precios en seguros de vida y salud. [POR CONFIRMAR] con el abogado. La alfabetización del art. 4 se aplica desde el 02/02/2025 a Varios y a la correduría | Abogado |
| Supervisión humana | Ningún parte se crea sin que lo revise y valide una persona de la correduría | Contrato |
| Fecha de revisión | 15/01/2027, y antes si cambia un proveedor, la finalidad o el alcance (propuesta) | `leg` |

---

## 3. Base jurídica: propuestas para la correduría

La decide la correduría como responsable. Aquí solo hay lecturas posibles para el abogado.

**Datos ordinarios (art. 6):**
- Asegurado y tomador: ejecución del contrato de seguro (art. 6.1.b). Tramitar el siniestro es parte del contrato.
- Terceros y testigos: dos lecturas posibles.
  - Lectura A: interés legítimo (art. 6.1.f), con la ponderación por escrito.
  - Lectura B: obligación legal derivada de la normativa de seguros y distribución, si existe una norma concreta [POR CONFIRMAR].
- El consentimiento no se propone como base. Confundiría: parece que se puede retirar y el trámite seguiría.

**Datos de salud (art. 9):** hacen falta a la vez una base del art. 6 y una excepción del art. 9.2. Hay dos lecturas, y las dos tienen consecuencias:
- Lectura A: art. 9.2.f (formulación, ejercicio o defensa de reclamaciones), o una habilitación de la normativa de seguros [POR CONFIRMAR: no la cito sin verla en el BOE]. **Consecuencia:** el flujo puede aceptarlos con las garantías que fije esa norma.
- Lectura B: solo con consentimiento explícito (art. 9.2.a). **Consecuencia:** hay que recoger y guardar el consentimiento de cada lesionado, y un tercero lesionado quizá no lo dé.
- **Propuesta de diseño válida con las dos lecturas:** Varios no trata el contenido de los informes médicos. Solo detecta que existen y los aparta a una persona. Así se reduce mucho el riesgo del piloto. Que el abogado confirme si basta con eso para que Varios no trate datos de salud o si detectarlos ya cuenta como tratarlos (pregunta 2).

---

## 4. Transferencias internacionales (proveedor de modelos)

| Opción | Garantía | Consecuencia |
|---|---|---|
| **1. Recomendada:** procesamiento contratado solo en la UE, sin acceso desde EE. UU. ni para soporte | No hay transferencia | Lo más sencillo. Hay que comprobar en el contrato que no hay acceso remoto ni subencargados fuera del EEE |
| 2. EE. UU. con un proveedor adherido al Marco de Privacidad de Datos UE-EE. UU. | Decisión de adecuación (Decisión de Ejecución (UE) 2023/1795) | Hay que comprobar la adhesión en la lista oficial. Hubo una impugnación ante el Tribunal General; su estado y si hay recurso está [POR CONFIRMAR], y se vuelve a revisar el 15/01/2027 |
| 3. EE. UU. sin adhesión | Cláusulas contractuales tipo (Decisión de Ejecución (UE) 2021/914), módulo encargado a subencargado, con evaluación del impacto de la transferencia | Más trabajo y más riesgo. No la recomiendo para el piloto |

Además hay que conseguir por contrato, y que el abogado lo revise:
- que el proveedor no use los datos para entrenar;
- una retención mínima o nula de las peticiones [POR CONFIRMAR].

**Escalado a `prov`:** proveedor de modelos con datos fuera del EEE y sin garantía identificada. Hace falta su encargo de tratamiento, la región contratada y la política de retención.

---

## 5. Medidas de seguridad (art. 32): previstas, sin evidencia

Ninguna existe todavía: hay 0 líneas de código. Se escribe «todavía no» hasta que haya evidencia.

| Medida | Responsable | Evidencia esperada | Estado |
|---|---|---|---|
| Aislamiento por cliente con RLS; el tenant se saca de la identidad autenticada | Seguridad (`sec`) y Backend | Pruebas de aislamiento en la integración continua que fallan si se quita | Todavía no |
| Seudonimización antes del modelo (nombre, DNI, teléfono, correo) | Backend | Pruebas con correos inventados que comprueban que no sale ningún identificador | Todavía no |
| Detección y desvío de informes médicos sin pasarlos al modelo | Backend y `sec` | Pruebas con adjuntos inventados, con tasa de detección medida | Todavía no |
| El contenido del correo es dato, nunca instrucción (inyección de instrucciones) | `sec` | Casos trampa en las pruebas | Todavía no |
| Acceso mínimo al buzón: solo lectura y solo la carpeta de siniestros | `sec` | Configuración del permiso y su revisión con fecha | Todavía no |
| Cifrado en tránsito y en reposo, y copias cifradas | Plataforma (`ops`) | Configuración e informe de restauración | Todavía no |
| Borrado que alcanza copias, índices y derivados | Backend y `ops` | Registro de borrados ejecutados | Todavía no |
| Registro de accesos y operaciones sin contenido personal | `ops` | Muestra de registros del periodo | Todavía no |
| Aviso de brecha a la correduría sin dilación indebida (art. 33.2) | Socios, con `leg` y `sec` | Runbook ensayado en un simulacro | Todavía no |

**Escalado a `sec`:** las siete medidas técnicas de la tabla, con la evidencia que se espera de cada una.

---

## 6. Evaluación de impacto (art. 35)

**Propuesta: sí, hacerla.** Motivos:
- tratamiento de datos de salud (art. 9), aunque sea para apartarlos;
- uso nuevo de IA sobre datos de personas, incluidas personas que no son clientes de la correduría (terceros);
- lectura automática y sistemática de un buzón.

Según la lista de la AEPD (art. 35.4), cuando concurren dos o más criterios suele hacer falta. Qué criterios concurren aquí y si la evaluación es obligatoria: [POR CONFIRMAR] con el abogado. La hace la correduría y Varios aporta la información técnica (art. 28.3.f). **Propuesta:** hacerla antes de L2, sobre el diseño, no después.

---

## 7. Lo que necesita la entrada de la correduría (art. 30.1), para el abogado

No es nuestro registro. Se lista para que no quede ningún hueco entre las dos entradas:
- finalidad;
- categorías de interesados y de datos, incluida la salud;
- base del art. 6 y excepción del art. 9.2;
- destinatarios: aseguradoras y, como encargado, Varios;
- subencargados autorizados;
- transferencias;
- plazo de conservación del expediente, que lo fija la correduría [POR CONFIRMAR: posibles plazos legales de conservación en seguros];
- medidas de seguridad;
- información a los terceros que aparecen en el parte (art. 14): quién informa y cómo (pregunta 3).

---

## 8. Preguntas para el abogado

Contexto sin datos personales: Varios tratará por encargo de una correduría pequeña los correos de su buzón de siniestros para prellenar el parte con IA. Una persona de la correduría valida cada parte. Algunos correos traen informes médicos. No hay contrato firmado.

1. **¿Un tratamiento que solo detecta que hay un informe médico y lo aparta sin leer su contenido sigue siendo un tratamiento de datos de salud por parte de Varios? Sí o no.**
   - Creemos aplicable: RGPD art. 4.2 y art. 9.
   - Depende: si es que sí, el encargo necesita la excepción del art. 9.2 y medidas reforzadas, y la evaluación de impacto casi seguro. Para el 15/01/2027.
2. **¿Qué excepción del art. 9.2 usa la correduría para los informes médicos de lesionados: 9.2.f, una habilitación de la normativa de seguros o consentimiento explícito?**
   - Depende: si es el consentimiento, el flujo necesita recogerlo y guardarlo antes de L2. Para el 15/01/2027.
3. **¿Quién informa a los terceros que aparecen en el parte (art. 14): la correduría, la aseguradora o nadie, por la excepción del art. 14.5? Una de las tres.**
   - Depende: si hay que informar, se añade un texto al flujo antes del 15/02/2027. Para el 31/01/2027.
4. **¿Está la correduría obligada a tener delegado de protección de datos según LOPDGDD art. 34.1? ¿Y Varios? Sí o no para cada una.**
   - Depende: el contenido del apartado a) del registro y del contrato. Para el 15/01/2027.
5. **¿Exige la lista de la AEPD una evaluación de impacto para este tratamiento? Sí o no.**
   - Depende: el calendario del piloto. Si es que sí, la evaluación tiene que estar hecha antes de L2. Para el 15/01/2027.
6. **¿Aceptamos un proveedor de modelos con servidores en EE. UU. con la garantía del Marco de Privacidad, o exigimos procesamiento solo en la UE? Una de las dos.**
   - Depende: la elección del proveedor y su precio. Para el 15/01/2027.

---

## Lo que queda abierto

- Contrato de encargo (art. 28.3): sin redactar. Lo puedo preparar como borrador cuando Juan lo pida.
- Proveedores concretos, su región y su contrato: pendiente de `prov`.
- Plazos de conservación: marcados como [A DECIDIR] con la correduría.
- Ninguna medida tiene evidencia: todas siguen en «todavía no».
- Envío al abogado: lo decide y lo hace un socio.

*Borrador para revisión profesional. No es asesoría jurídica. Nada de este documento sale de la oficina sin revisión del abogado y aprobación de un socio.*
