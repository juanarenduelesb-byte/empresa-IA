# Claves del sector · Apertura de siniestros de hogar · Correduría Ejemplo (inventada)

**Para:** Álvaro · **De:** Coordinación sectorial · Seguros (`seg`) · **Fecha:** 09/12/2026 · **Estado:** borrador, sin revisar por Legal (`leg`)

> Ejemplo con datos inventados. «Correduría Ejemplo» es ficticia; no hay ningún dato real de cliente.

## Lo primero que tiene que saber el equipo

1. Una correduría no decide nada de un siniestro: ni si está cubierto, ni el rehúse, ni la vía del Consorcio, ni el importe. Eso lo decide la aseguradora, y dentro de la correduría lo prepara un tramitador. Ni nosotros ni la IA decidimos sobre esto.
2. En hogar, lo difícil no es el parte normal. Lo difícil son las excepciones: avisos tardíos, pólizas no vigentes, inundaciones que pueden ir al Consorcio, quejas que llegan mezcladas con el parte y datos que faltan. La entrevista tiene que empezar por ellas.
3. Hay tres fechas distintas y no se pueden mezclar: **ocurrencia**, **conocimiento** y **declaración**.
4. Que el aviso llegue tarde **no** quita la cobertura por sí solo. El parte se abre igual (LCS art. 16; EX-01).
5. Hay dos datos que pueden cambiar la solución y todavía no los tenemos: **qué programa de gestión usa** y **cómo trabaja con cada una de sus 4 aseguradoras**. Hay que preguntarlos en la primera entrevista.

**Aviso sobre las fuentes:** para preparar esto solo he tenido el encargo. No he podido abrir `knowledge/sectores/seguros/` ni el BOE. Cito las normas como aparecen en el paquete del sector y en mi mandato, pero no he vuelto a comprobar que sigan vigentes hoy: **[POR CONFIRMAR] vigencia y fecha de lectura** de cada artículo con `knowledge/sectores/seguros/normas.md` antes de usar nada con el cliente.

## 1. Tipo de entidad y ramo

| Qué | Contenido | Base |
|---|---|---|
| Entidad | Correduría de seguros: mediador independiente de las aseguradoras | RDL 3/2020, art. 155 (con fuente) |
| Ramo | Hogar: daños por agua, robo, incendio y fenómenos atmosféricos | Encargo (inventado) |
| Aseguradoras | 4 | Encargo (inventado) |
| Canales de entrada | Teléfono, correo y WhatsApp | Encargo (inventado) |
| Programa de gestión | Desconocido | **[POR CONFIRMAR]** en la entrevista |
| Límite | Asesorar al tomador o al asegurado es trabajo del corredor, no de Varios ni de la IA | RDL 3/2020, art. 155.3 (con fuente) |

## 2. Términos imprescindibles

| Término | Definición llana | Fuente | Se confunde con |
|---|---|---|---|
| Siniestro | Hecho cuyas consecuencias cubre la póliza | LCS (concepto) | Parte |
| Parte | Comunicación del siniestro | Uso del sector | Siniestro, queja |
| Tramitador | Persona de la correduría que lleva el expediente | Uso del sector | Perito |
| Perito | Persona que valora los daños; normalmente la designa la aseguradora | Uso del sector **[POR CONFIRMAR]** cómo funciona en esta correduría | Tramitador |
| Fecha de ocurrencia | Día en que pasa el hecho | RD 287/2021, art. 15 c | Fecha de conocimiento |
| Fecha de conocimiento | Día en que el asegurado se entera; desde ese día cuentan los 7 días | LCS art. 16 | Fecha de ocurrencia |
| Fecha de declaración | Día en que el siniestro se comunica | RD 287/2021, art. 15 c | Fecha de conocimiento |
| Libro de siniestros | Registro obligatorio del corredor | RD 287/2021, art. 15 c | Expediente del programa de gestión |
| Riesgo extraordinario | Daño por causas como una inundación extraordinaria, que paga el Consorcio si la póliza lleva el recargo | RD 300/2004, art. 1.1 | Daño por agua |
| Queja | Disconformidad del cliente. Va por un flujo propio, separado del parte | Ley 44/2002, art. 29 | Parte, reclamación de daños |

Ejemplo inventado sobre las fechas: la fuga ocurre el 02/03 mientras el asegurado ficticio está de viaje. La descubre el 09/03. Los 7 días cuentan desde el 09/03, no desde el 02/03.

## 3. Normas con artículo

| Obligación | Norma | Quién está obligado | Qué implica para la apertura |
|---|---|---|---|
| Comunicar el siniestro en 7 días desde que se conoce | LCS art. 16 | Tomador o asegurado | Se guarda la fecha de conocimiento y se avisa si el plazo se ha pasado. Nunca se rechaza por esto: la aseguradora puede reclamar los perjuicios del retraso, pero la cobertura no se pierde solo por avisar tarde |
| Anotar el libro de siniestros | RD 287/2021, art. 14 y 15 c | Corredor | Abrir el expediente equivale a anotar el libro, con 3 meses de retraso como máximo. Hay que guardar la fecha de ocurrencia y la de declaración |
| Pagar el importe mínimo en 40 días | LCS art. 18 | **Aseguradora** | La correduría solo hace seguimiento. Esta obligación no es suya |
| Prescripción: 2 años (daños) y 5 años (personas) | LCS art. 23 | — | Un plazo vencido nunca cierra un parte de forma automática. Se avisa y decide una persona |
| Resolver las quejas en un mes, sin teléfono | Ley 44/2002, art. 29.5 b y 29 ter (redacción de la Ley 10/2025) | Corredor y aseguradora | Las quejas salen del flujo de apertura (EX-07). **Hay periodo de adaptación hasta el 28/12/2026, que cae a 19 días de hoy.** Antes y después de esa fecha cambia el plazo aplicable **[POR CONFIRMAR] con Legal** cómo tratar las quejas que estén en curso ese día. Los dos meses de la Orden ECO/734/2004 están derogados |
| Atender con una persona cuando el cliente lo pida | Ley 10/2025, art. 8 | Corredor | Cualquier canal automático, incluido WhatsApp, ofrece pasar con una persona en todo momento (EX-08) |
| Riesgos extraordinarios a cargo del Consorcio | RD 300/2004, art. 1.1 | Consorcio, si la póliza lleva el recargo | Inundación extraordinaria y algunos fenómenos atmosféricos: la IA solo marca «posible Consorcio» y decide una persona (EX-03) |
| Contratos con proveedores TIC (DORA) | Reglamento (UE) 2022/2554, art. 28 a 30 | Aseguradora. Una correduría pequeña quizá no esté obligada (**[POR CONFIRMAR]** la exclusión del art. 2.3) | Cada una de las 4 aseguradoras puede pedir cláusulas a Varios |

**Estado:** sin revisar por Legal. No se usa con el cliente hasta que Legal lo revise.

## 4. Excepciones que afectan al encargo

Empiezo por estas porque son las que hay que preguntar primero en la entrevista.

| Código | Qué la dispara en hogar | Qué hace la IA | Quién decide | Base |
|---|---|---|---|---|
| EX-01 · Fuera de plazo | Más de 7 días entre la fecha de conocimiento y la de declaración | Calcula los días y avisa. Nunca rechaza | Aseguradora | Con fuente: LCS art. 16 |
| EX-02 · Póliza no vigente | La fecha de ocurrencia cae fuera de la vigencia | Detecta el desfase y lo señala | Una persona: tramitador y aseguradora | Con fuente (catálogo REF-SIN) |
| EX-03 · Posible Consorcio | Inundación o fenómeno atmosférico que puede ser extraordinario | Marca «posible Consorcio» | Una persona | Con fuente: RD 300/2004, art. 1.1. **[POR CONFIRMAR]** qué umbrales concretos usa el Consorcio; no los cito sin haberlos leído |
| EX-04 · Daños personales | Hay una persona herida, por ejemplo en un incendio | Solo lo marca. No guarda diagnósticos ni partes médicos | Una persona. Aviso a Legal | Catálogo (EX-04 y EX-15, por datos de salud y de menores) |
| EX-07 · Queja dentro del mensaje | El parte trae una protesta | La separa y la manda al flujo de quejas | Una persona | Con fuente: Ley 44/2002, art. 29 |
| EX-08 · El cliente pide una persona | Lo pide por teléfono, correo o **WhatsApp** | Pasa con una persona sin poner trabas | Tramitador | Con fuente: Ley 10/2025, art. 8 |
| EX-09 · Incoherencias | Los datos no cuadran entre sí | Las señala. **Nunca** marca «fraude» ni cierra el parte | Una persona | Catálogo REF-SIN |
| EX-13 · Faltan datos | Falta la póliza, la fecha o la descripción | Pide lo que falta | Tramitador | Catálogo REF-SIN |
| EX-15 · Menores o fallecidos | Aparecen en el relato | Solo los marca | Una persona. Aviso a Legal | Catálogo REF-SIN |

**[POR CONFIRMAR]:** del resto del catálogo (EX-05, EX-06, EX-10 a EX-12 y EX-14) no tengo aquí ni el nombre ni el disparador. Hay que revisarlos contra `knowledge/sectores/seguros/excepciones` y `dominio.json` antes de cerrar la lista. No los doy por descartados. EX-05 (colisión de vehículos) parece que no aplica a hogar.

## 5. Práctica habitual: hipótesis que hay que validar

Nada de esto es norma. Son hipótesis que pasan a las preguntas de la entrevista.

| Hipótesis | Origen | Cómo se valida |
|---|---|---|
| La correduría pide fotos antes de comunicar el siniestro a la aseguradora | Lo contó un tramitador; es una sola fuente | Preguntar en esta y en las siguientes entrevistas |
| Cada una de las 4 aseguradoras tiene su propio canal y sus propios requisitos para recibir el parte | Supuesto de `seg`, sin fuente | Preguntar, aseguradora por aseguradora, cómo se comunica el siniestro |
| En robo se pide la denuncia antes de tramitar | Supuesto de `seg`, sin fuente. Puede depender de cada póliza | Preguntar si la piden, quién la pide y en qué momento |
| Por WhatsApp llegan fotos, audios y partes incompletos | Supuesto de `seg`, sin fuente | Pedir una muestra **inventada o anonimizada** del tipo de mensajes. Nunca mensajes reales antes de L2 |
| El libro de siniestros se lleva dentro del programa de gestión | Supuesto, sin fuente | Preguntar qué programa usan y si ese programa es el libro |

## 6. Lo que la IA no decide nunca

- Si un siniestro está cubierto, el rehúse, la vía del Consorcio, el importe y si hay posible fraude. Decide la aseguradora, o el tramitador según la excepción.
- Cerrar un parte porque haya vencido un plazo.
- Asesorar al asegurado. Eso es trabajo del corredor (RDL 3/2020, art. 155.3).
- Guardar datos de salud, de menores o de fallecidos mientras el abogado no fije la base legal.

## 7. Preguntas para la primera entrevista (por orden)

1. ¿Qué programa de gestión usáis? ¿Ese programa hace de libro de siniestros?
2. Con cada una de las 4 aseguradoras: ¿cómo les comunicáis el siniestro (web, correo, teléfono) y qué os piden?
3. ¿Qué hacéis cuando un aviso llega más de 7 días después de que el cliente se entere? (EX-01)
4. ¿Cómo comprobáis que la póliza estaba vigente en la fecha de ocurrencia? (EX-02)
5. En inundaciones y temporales, ¿quién decide si va al Consorcio y cómo se hace? (EX-03)
6. ¿Qué parte de los avisos llega por WhatsApp y cómo se pasa al expediente? ¿Hay siempre una persona disponible? (EX-08)
7. Cuando una queja llega dentro de un parte, ¿quién la separa? ¿Ya contáis el plazo de un mes? (EX-07)
8. ¿Pedís fotos antes de comunicar el siniestro? ¿Y la denuncia en los robos? (hipótesis del §5)

## Escalados

- **A Legal (`leg`):** el mapa del §3, sobre todo el cambio de plazo de quejas del 28/12/2026, la exclusión DORA del art. 2.3 y el tratamiento de los datos de salud en EX-04 y EX-15. Nada de esto se usa con el cliente antes de que Legal lo revise.
- **Al Jefe comercial (`comj`):** las preguntas del §7 y las hipótesis del §5, para el acta de la entrevista.

**Veredicto:** listo para preparar la entrevista. **No** está listo para enseñárselo al cliente hasta que Legal revise el §3 y se cierren los **[POR CONFIRMAR]**.
